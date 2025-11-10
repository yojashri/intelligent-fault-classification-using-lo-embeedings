from sentence_transformers import SentenceTransformer
import requests, json, re, numpy as np
from datetime import datetime, timezone

# === Config ===
ES_URL = "http://localhost:9200/logs/_doc"
HEADERS = {"Content-Type": "application/json"}
TIMEOUT = 10  # seconds
UNCAT_THRESHOLD = 0.35  # lower to 0.30 if too many "Uncategorized"

# === Model ===
model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

# === Category prototypes (multiple examples → centroid) ===
LABEL_PROTOTYPES = {
    "UI Asset Load Failure": [
        "UI rendering failed due to missing assets",
        "button icons are not loading on homepage",
        "images not loading on the page",
        "css or js assets failed to load",
        "static assets returning 404",
        "ui failed to load resources from cdn",
        "page not loading or partially loaded"
    ],
    "Network Timeout": [
        "request timed out while calling external api",
        "gateway timeout while contacting external service",
        "network timeout error during api call",
        "slow response and timeout from upstream",
        "connection to external service timed out"
    ],
    "DB Connection Error": [
        "database connection refused on port 5432",
        "cannot connect to database",
        "db connection timed out",
        "postgres server not accepting connections",
        "database host unreachable"
    ],
    "Auth Failure": [
        "invalid token or authentication failed",
        "jwt signature invalid",
        "user not authorized to access resource",
        "login failed due to invalid credentials"
    ]
}

def embed_centroid(texts):
    vecs = [model.encode(t) for t in texts]
    return np.mean(vecs, axis=0)

proto_vecs = {label: embed_centroid(examples) for label, examples in LABEL_PROTOTYPES.items()}

# === Similarity helpers ===
def cos_sim(a, b):
    a = a / (np.linalg.norm(a) + 1e-9)
    b = b / (np.linalg.norm(b) + 1e-9)
    return float(np.dot(a, b))

def normalize_text(s: str) -> str:
    return s.strip().strip('"\' ').lower()

# === Category prediction ===
def predict_category(message_vec):
    best_label, best_score = max(
        ((label, cos_sim(message_vec, v)) for label, v in proto_vecs.items()),
        key=lambda x: x[1]
    )
    return (best_label, round(best_score, 3)) if best_score >= UNCAT_THRESHOLD else ("Uncategorized", round(best_score, 3))

# === Severity detection (rules + AI fallback) ===
SEVERITY_RULES = [
    (r"(fatal|panic|system\s*down|data\s*loss|unrecoverable|outage)", "CRITICAL"),
    (r"(timeout|connection\s*refused|exception|failed|error|crash|not\s*found|denied)", "ERROR"),
    (r"(not\s*loading|not\s*working|down|unavailable|broken|fails?\s*to\s*load|cannot\s*load)", "ERROR"),
    (r"(slow|degraded|retrying|fallback|backoff|lag|delay|high\s*latency)", "WARNING"),
    (r"(started|initialized|connected|healthy|success|ok|ready)", "INFO"),
]

SEVERITY_PROTOTYPES = {
    "CRITICAL": "service down causing outage and data loss",
    "ERROR":    "operation failed due to exception, connection refused, or not loading",
    "WARNING":  "operation succeeded but performance degraded and slow",
    "INFO":     "normal successful operation without issues",
}
sev_vecs = {k: model.encode(v) for k, v in SEVERITY_PROTOTYPES.items()}

def rule_severity(msg_lower: str):
    for pattern, sev in SEVERITY_RULES:
        if re.search(pattern, msg_lower):
            return sev
    return None

def ai_severity(message_vec):
    sev, score = max(((s, cos_sim(message_vec, v)) for s, v in sev_vecs.items()),
                     key=lambda x: x[1])
    return sev, round(score, 3)

def auto_detect_severity(message_norm: str, message_vec):
    sev = rule_severity(message_norm)
    if sev:
        return sev, 0.90  # strong rule hit
    return ai_severity(message_vec)

VALID_SEVERITIES = {"INFO", "WARNING", "ERROR", "CRITICAL"}

# === Index one log ===
def index_log(service: str, message: str):
    msg_norm = normalize_text(message)
    emb = model.encode(msg_norm)

    predicted_severity, severity_score = auto_detect_severity(msg_norm, emb)
    label, label_score = predict_category(emb)

    doc = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "service": service or "unknown",
        "level": predicted_severity,  # keep Kibana filters working
        "message": message,           # store original message (not normalized)
        "embedding_vector": emb.tolist(),
        "predicted_fault_category": label,
        "predicted_fault_score": label_score,
        "predicted_severity": predicted_severity,
        "predicted_severity_score": severity_score
    }

    res = requests.post(ES_URL, data=json.dumps(doc), headers=HEADERS, timeout=TIMEOUT)
    return res.json(), predicted_severity, severity_score, label, label_score

# === CLI loop ===
if __name__ == "__main__":
    while True:
        print("\n--- Log Entry Input ---")
        service = input("Service Name (e.g., frontend/payment/db/auth/cache): ").strip() or "unknown"
        message = input("Log Message: ").strip()
        if not message:
            print("⚠️  Empty message; try again."); continue

        try:
            res, sev, sev_score, label, label_score = index_log(service, message)
            print(f"\n✅ Indexed. Severity → {sev} (score={sev_score}) | Category → {label} (score={label_score})")
            print(f"   ES _id: {res.get('_id','?')} | index: {res.get('_index','logs')}\n")
        except Exception as e:
            print("❌ Failed to index log:", e)
            cont = input("Try another? (y/N): ").strip().lower()
            if cont != "y": break
            else: continue

        # Optional override
        try:
            override = input("Override severity? (y/N): ").strip().lower()
            if override == "y":
                new_sev = input("Enter severity (INFO/WARNING/ERROR/CRITICAL): ").strip().upper()
                if new_sev not in VALID_SEVERITIES:
                    print("⚠️  Invalid severity. Keeping predicted value.")
                else:
                    _id = res["_id"]
                    patch = {"doc": {"level": new_sev, "predicted_severity": new_sev, "predicted_severity_score": 1.0}}
                    update_url = f"http://localhost:9200/logs/_update/{_id}"
                    r = requests.post(update_url, data=json.dumps(patch), headers=HEADERS, timeout=TIMEOUT)
                    print(f"🔁 Overridden to {new_sev}. Update result: {r.json()}")
        except Exception as e:
            print("Override failed:", e)

        cont = input("Add another log? (y/N): ").strip().lower()
        if cont != "y":
            break

import requests
import pandas as pd
from sentence_transformers import SentenceTransformer
from sklearn.cluster import KMeans
from tqdm import tqdm

# ✅ Elasticsearch connection URL
ES_URL = "http://localhost:9200"
INDEX = "logs"

# ✅ Step 1: Fetch logs from Elasticsearch
print("Fetching sample logs from Elasticsearch...")

query = {
    "size": 1000,
    "query": {"match_all": {}}
}

res = requests.get(f"{ES_URL}/{INDEX}/_search", json=query)
data = res.json()

hits = data.get("hits", {}).get("hits", [])
if not hits:
    print("⚠️ No logs found in Elasticsearch index 'logs'. Check your index name or data.")
    exit()

print(f"✅ Retrieved {len(hits)} logs from Elasticsearch.")

# ✅ Step 2: Convert to DataFrame
logs = pd.DataFrame([h["_source"] for h in hits])

# ✅ Step 3: Load a fast embedding model
print("Loading model (fast variant)...")
model = SentenceTransformer('paraphrase-MiniLM-L3-v2')
print("Model loaded!")

# ✅ Step 4: Create embeddings
print("Creating embeddings (this may take 20–40 s)...")
embeddings = model.encode(logs["message"].tolist(), show_progress_bar=True)

# ✅ Step 5: Cluster embeddings
print("Clustering logs into categories...")
kmeans = KMeans(n_clusters=3, random_state=42, n_init=10)
logs["cluster"] = kmeans.fit_predict(embeddings)

# ✅ Step 6: Print cluster summaries
print("\nFault classification result:")
for cluster in range(3):
    print(f"\nCluster {cluster}:")
    sample = logs[logs["cluster"] == cluster].head(3)
    for _, row in sample.iterrows():
        print(f" - [{row.get('level', 'N/A')}] {row.get('message', '')}")

print("\n✅ Classification complete.")

# ✅ Step 7: Save cluster labels back to Elasticsearch
print("\nSaving cluster labels back to Elasticsearch...")

for i, hit in tqdm(enumerate(hits), total=len(hits)):
    doc_id = hit["_id"]
    cluster_id = int(logs.iloc[i]["cluster"])
    response = requests.post(
        f"{ES_URL}/{INDEX}/_update/{doc_id}",
        json={"doc": {"cluster": cluster_id}},
    )
    if response.status_code not in (200, 201):
        print(f"⚠️ Failed to update document {doc_id}: {response.text}")

print("✅ Cluster labels successfully updated in Elasticsearch!")

# server.py
import os
import uuid
import time
import joblib
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from embedder import Embedder
from es_client import ESClient

app = FastAPI()
es = ESClient()
embedder = Embedder()

MODEL_FILE = "model.joblib"
model = None
if os.path.exists(MODEL_FILE):
    model = joblib.load(MODEL_FILE)["clf"]
else:
    model = None

INDEX = os.index if False else os.environ.get("INDEX_NAME", "logs")  # not used directly here

class LogIn(BaseModel):
    timestamp: str | None = None
    service: str | None = None
    level: str | None = None
    message: str

@app.post("/ingest")
def ingest(log: LogIn):
    """
    Ingest a log, embed it, index into ES, and (optionally) classify it if model exists.
    """
    doc_id = str(uuid.uuid4())
    ts = log.timestamp or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    emb = embedder.embed(log.message)[0]
    body = {
        "timestamp": ts,
        "service": log.service or "unknown",
        "level": log.level or "INFO",
        "message": log.message,
        "embedding": emb.tolist()
    }
    # index in ES
    es.index_doc(doc_id, body)

    # classification
    prediction = None
    if model is not None:
        try:
            pred = model.predict([emb])[0]
            prediction = pred
        except Exception as e:
            prediction = f"error:{e}"

    # nearest neighbors for context
    nn = es.search_by_vector(emb, k=3)
    neighbors = []
    for hit in nn['hits']['hits']:
        neighbors.append({
            "id": hit["_id"],
            "score": hit["_score"],
            "message": hit["_source"].get("message"),
            "label": hit["_source"].get("label")
        })

    return {"id": doc_id, "prediction": prediction, "neighbors": neighbors}

@app.post("/reload_model")
def reload_model():
    global model
    if os.path.exists(MODEL_FILE):
        model = joblib.load(MODEL_FILE)["clf"]
        return {"status": "reloaded"}
    else:
        raise HTTPException(status_code=404, detail="model file not found")

@app.get("/")
def root():
    return {"status": "ok"}

# train.py
import os
import joblib
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report
from embedder import Embedder
from es_client import ESClient

MODEL_PATH = "model.joblib"
ES_INDEX = os.environ.get("INDEX_NAME", "logs")

def collect_labeled_from_es(es_client, limit=1000):
    # naive: fetch all docs, filter those with label != None
    # for simplicity: use search query to retrieve labeled docs
    q = {"query": {"exists": {"field": "label"}}, "size": limit}
    res = es_client.client.search(index=es_client.index, body=q)
    docs = []
    for hit in res['hits']['hits']:
        src = hit['_source']
        docs.append(src)
    return pd.DataFrame(docs)

def train():
    es = ESClient()
    df = collect_labeled_from_es(es)
    if df.empty:
        print("No labeled data in ES. Please index some labeled logs first.")
        return
    texts = df['message'].tolist()
    labels = df['label'].tolist()

    embedder = Embedder()
    X = embedder.embed(texts)
    y = labels

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)

    clf = RandomForestClassifier(n_estimators=200, random_state=42)
    clf.fit(X_train, y_train)

    preds = clf.predict(X_test)
    print(classification_report(y_test, preds))
    joblib.dump({"clf": clf}, MODEL_PATH)
    print(f"Saved model to {MODEL_PATH}")

if __name__ == "__main__":
    train()

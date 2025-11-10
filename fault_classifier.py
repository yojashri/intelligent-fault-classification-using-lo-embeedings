import pandas as pd
from sentence_transformers import SentenceTransformer
from sklearn.cluster import KMeans
import numpy as np
from elasticsearch import Elasticsearch
import time

# Connect to Elasticsearch
es = Elasticsearch("http://localhost:9200")

# Wait until ES is ready
while True:
    try:
        if es.ping():
            print("✅ Connected to Elasticsearch")
            break
    except Exception as e:
        print("Waiting for Elasticsearch to start...")
        time.sleep(3)

# Fetch logs from index
res = es.search(index="logs", size=500, query={"match_all": {}})

logs = []
for hit in res["hits"]["hits"]:
    source = hit["_source"]
    logs.append({
        "timestamp": source.get("timestamp"),
        "service": source.get("service"),
        "level": source.get("level"),
        "message": source.get("message")
    })

df = pd.DataFrame(logs)
print(f"Fetched {len(df)} logs")

# Generate embeddings for log messages
print("🔍 Generating embeddings...")
model = SentenceTransformer("all-MiniLM-L6-v2")
embeddings = model.encode(df["message"].tolist(), show_progress_bar=True)

# Cluster the embeddings
print("🧠 Clustering log messages...")
num_clusters = 5
kmeans = KMeans(n_clusters=num_clusters, random_state=42)
df["cluster"] = kmeans.fit_predict(embeddings)

# Assign cluster labels
for i in range(num_clusters):
    cluster_msgs = df[df["cluster"] == i]["message"].tolist()[:3]
    print(f"\nCluster {i}:")
    for msg in cluster_msgs:
        print(" -", msg)

# Save results
df.to_csv("classified_logs.csv", index=False)
print("\n Fault classification complete! Saved to classified_logs.csv")

# es_client.py
from elasticsearch import Elasticsearch, helpers
import os
import time
import json

ES_HOST = os.environ.get("ES_HOST", "http://localhost:9200")
INDEX = os.environ.get("INDEX_NAME", "logs")

class ESClient:
    def __init__(self, host=ES_HOST, index=INDEX):
        self.client = Elasticsearch(hosts=[host])
        self.index = index
        # wait for ES to be ready
        for _ in range(10):
            if self.client.ping():
                break
            time.sleep(1)
        self._ensure_index()

    def _ensure_index(self):
        if not self.client.indices.exists(index=self.index):
            body = {
                "mappings": {
                    "properties": {
                        "timestamp": {"type": "date"},
                        "service": {"type": "keyword"},
                        "level": {"type": "keyword"},
                        "message": {"type": "text"},
                        "embedding": {"type": "dense_vector", "dims": 384},
                        "label": {"type": "keyword"}  # optional ground-truth
                    }
                }
            }
            self.client.indices.create(index=self.index, body=body)

    def index_doc(self, doc_id, body):
        return self.client.index(index=self.index, id=doc_id, document=body)

    def search_by_vector(self, embedding, k=5):
        """
        Returns top k nearest neighbors (cosine)
        """
        # Elasticsearch 8 vector cosine: use script_score with cosineSimilarity
        script_query = {
            "script_score": {
                "query": {"match_all": {}},
                "script": {
                    "source": "cosineSimilarity(params.query_vector, 'embedding') + 1.0",
                    "params": {"query_vector": embedding.tolist()}
                }
            }
        }
        resp = self.client.search(index=self.index, body={"size": k, "query": script_query})
        return resp

    def bulk_index(self, docs):
        """
        docs: iterable of {"_id": id, "_source": {...}}
        """
        return helpers.bulk(self.client, docs, index=self.index)

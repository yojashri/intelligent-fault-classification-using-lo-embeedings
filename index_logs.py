from datetime import datetime
import random
from elasticsearch import Elasticsearch

# Connect to Elasticsearch
es = Elasticsearch("http://localhost:9200")

index_name = "logs"

# Create sample log messages
levels = ["INFO", "WARN", "ERROR"]
services = ["auth-service", "payment-service", "inventory-service", "user-service"]
messages = [
    "User login successful",
    "Payment processed successfully",
    "Database connection failed",
    "Inventory updated successfully",
    "Invalid password attempt",
    "Server timeout occurred",
    "Order created successfully",
    "Email sent to user",
    "Cache miss detected",
    "External API not responding"
]

print("Indexing logs into Elasticsearch...")

for i in range(200):
    doc = {
        "timestamp": datetime.now().isoformat(),
        "level": random.choice(levels),
        "service": random.choice(services),
        "message": random.choice(messages)
    }
    es.index(index=index_name, document=doc)

print("✅ Done! 200 logs indexed successfully.")

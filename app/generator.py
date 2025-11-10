import random, time, uuid
from datetime import datetime

SERVICES = ["auth", "payment", "db", "api", "frontend", "cache"]
LEVELS = ["INFO", "WARN", "ERROR", "DEBUG"]
LABELS = ["authentication_error", "payment_failure", "database_error", "timeout_error", "api_error", "cache_miss"]

MESSAGES = {
    "authentication_error": [
        "Invalid credentials for user login",
        "User session expired unexpectedly",
        "Failed to validate authentication token",
        "Unauthorized access attempt detected"
    ],
    "payment_failure": [
        "Payment gateway timeout",
        "Credit card declined by issuer",
        "Payment API returned invalid response",
        "Failed to capture transaction"
    ],
    "database_error": [
        "Database connection timeout",
        "Primary key constraint violated",
        "Deadlock detected in transaction",
        "Database read failed due to replica lag"
    ],
    "timeout_error": [
        "Request timed out after waiting 30s",
        "Service response exceeded timeout threshold",
        "Upstream dependency timeout",
        "Retry limit exceeded after multiple attempts"
    ],
    "api_error": [
        "Internal API returned 500 error",
        "External API call failed with status 503",
        "Malformed response from service endpoint",
        "Invalid JSON payload received"
    ],
    "cache_miss": [
        "Cache lookup failed for key",
        "Redis connection lost during operation",
        "Cache expired before access",
        "Failed to write value to cache"
    ]
}

def generate_line():
    label = random.choice(LABELS)
    return {
        "id": str(uuid.uuid4()),
        "timestamp": datetime.utcnow().isoformat(),
        "service": random.choice(SERVICES),
        "level": random.choice(LEVELS),
        "message": random.choice(MESSAGES[label]),
        "label": label
    }

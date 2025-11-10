# Log Embed Classifier (app)

API endpoints:
- POST /ingest  -> {message, service?, level?, timestamp?}
- POST /reload_model -> reloads model.joblib

To run training (inside the container):
python train.py

To serve: server.py runs by default (FastAPI)

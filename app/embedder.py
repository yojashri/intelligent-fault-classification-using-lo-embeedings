# embedder.py
from sentence_transformers import SentenceTransformer
import numpy as np

# choose the compact model for speed & good performance
MODEL_NAME = "all-MiniLM-L6-v2"

class Embedder:
    def __init__(self, model_name=MODEL_NAME):
        self.model = SentenceTransformer(model_name)

    def embed(self, texts):
        """
        texts: list[str] or str
        returns: numpy array (n, dim)
        """
        if isinstance(texts, str):
            texts = [texts]
        embeddings = self.model.encode(texts, convert_to_numpy=True, show_progress_bar=False)
        return embeddings

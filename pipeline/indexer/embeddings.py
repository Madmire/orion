"""
service de generation d'embeddings.
utilise sentence-transformers.
"""

from typing import List
import numpy as np


class EmbeddingService:
    """service pour generer des embeddings de texte."""
    
    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2"):
        self.model_name = model_name
        self.model = None
        # todo: charger le modele
    
    def embed(self, text: str) -> np.ndarray:
        """genere l'embedding d'un texte."""
        # todo: implementer
        return np.zeros(384)
    
    def embed_batch(self, texts: List[str]) -> np.ndarray:
        """genere les embeddings pour une liste de textes."""
        # todo: implementer
        return np.zeros((len(texts), 384))


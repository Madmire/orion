"""
Service de génération d'embeddings.
Utilise sentence-transformers avec le modèle all-MiniLM-L6-v2.
"""

from typing import List
import numpy as np
from sentence_transformers import SentenceTransformer


class EmbeddingService:
    """Service pour générer des embeddings de texte avec sentence-transformers."""

    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2", device: str = "cpu"):
        """
        Initialise le service d'embeddings.

        Args:
            model_name: Nom du modèle sentence-transformers
            device: Device pour l'inférence ('cpu' ou 'cuda')
        """
        self.model_name = model_name
        self.device = device
        self.model = None
        self._load_model()

    def _load_model(self):
        """Charge le modèle sentence-transformers."""
        try:
            self.model = SentenceTransformer(self.model_name, device=self.device)
            print(f"Modèle {self.model_name} chargé avec succès sur {self.device}")
        except Exception as e:
            print(f"Erreur lors du chargement du modèle: {e}")
            raise

    def embed(self, text: str) -> np.ndarray:
        """
        Génère l'embedding d'un texte.

        Args:
            text: Texte à encoder

        Returns:
            Vecteur d'embedding numpy de dimension 384
        """
        if not text or not text.strip():
            return np.zeros(384, dtype=np.float32)

        try:
            embedding = self.model.encode(
                text,
                convert_to_numpy=True,
                normalize_embeddings=True,
                show_progress_bar=False
            )
            return embedding.astype(np.float32)
        except Exception as e:
            print(f"Erreur lors de l'encodage: {e}")
            return np.zeros(384, dtype=np.float32)

    def embed_batch(self, texts: List[str]) -> np.ndarray:
        """
        Génère les embeddings pour une liste de textes.

        Args:
            texts: Liste de textes à encoder

        Returns:
            Matrice d'embeddings numpy (shape: [len(texts), 384])
        """
        if not texts:
            return np.zeros((0, 384), dtype=np.float32)

        # Filtrer les textes vides
        processed_texts = [text.strip() if text and text.strip() else " " for text in texts]

        try:
            embeddings = self.model.encode(
                processed_texts,
                convert_to_numpy=True,
                normalize_embeddings=True,
                show_progress_bar=False,
                batch_size=32
            )
            return embeddings.astype(np.float32)
        except Exception as e:
            print(f"Erreur lors de l'encodage batch: {e}")
            return np.zeros((len(texts), 384), dtype=np.float32)
        

embedder_service = EmbeddingService()
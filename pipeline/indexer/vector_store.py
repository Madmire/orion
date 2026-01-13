# vector_store_milvus.py
"""
- sentence-transformers (COSINE)
- Normalisation obligatoire
- Index HNSW
"""

import logging
from typing import List, Dict, Any, Optional
from .embeddings import embedder_service

import numpy as np
from pymilvus import (
    connections,
    Collection,
    CollectionSchema,
    FieldSchema,
    DataType,
    utility,
)

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)


# -----------------------------------------------------------------------------
# Utils
# -----------------------------------------------------------------------------

def normalize(vector: List[float]) -> List[float]:
    """Normalise un vecteur (obligatoire pour COSINE)."""
    v = np.array(vector, dtype=np.float32)
    norm = np.linalg.norm(v)
    if norm == 0:
        raise ValueError("Vecteur de norme nulle")
    v = v / norm

    # sécurité debug
    assert 0.99 <= np.linalg.norm(v) <= 1.01

    return v.tolist()


# -----------------------------------------------------------------------------
# VectorStore
# -----------------------------------------------------------------------------

class VectorStore:
    """wrapper pour la vector db."""

    def __init__(
        self,
        host: str = "localhost",
        port: int = 19530,
        collection_name: str = "questions",
        embedding_dim: int = 384,
    ):
        self.collection_name = collection_name
        self.embedding_dim = embedding_dim

        self.connected = False
        try:
            connections.connect(alias="default", host=host, port=port)
            logger.info(f"Connecté à Milvus {host}:{port}")
            self.connected = True
            self._ensure_collection()
        except Exception as e:
            logger.warning(f"Impossible de se connecter à Milvus ({host}:{port}) : {e}")
            logger.warning("Le VectorStore fonctionnera en mode dégradé (pas de RAG).")

    # ------------------------------------------------------------------
    # Collection & Index
    # ------------------------------------------------------------------

    def _ensure_collection(self):
        if utility.has_collection(self.collection_name):
            logger.info(f"Collection '{self.collection_name}' existante")
            return

        fields = [
            FieldSchema(
                name="pk",
                dtype=DataType.INT64,
                is_primary=True,
                auto_id=True,
            ),
            FieldSchema(
                name="embedding",
                dtype=DataType.FLOAT_VECTOR,
                dim=self.embedding_dim,
            ),
            FieldSchema(name="content", dtype=DataType.VARCHAR, max_length=5000),
            FieldSchema(name="subject", dtype=DataType.VARCHAR, max_length=100),
            FieldSchema(name="difficulty", dtype=DataType.VARCHAR, max_length=20),
            FieldSchema(name="metadata", dtype=DataType.JSON),
        ]

        schema = CollectionSchema(
            fields=fields,
            description="Questions de quiz avec embeddings normalisés",
        )

        collection = Collection(self.collection_name, schema)

        index_params = {
            "metric_type": "COSINE",
            "index_type": "HNSW",
            "params": {"M": 16, "efConstruction": 200},
        }

        collection.create_index("embedding", index_params)
        collection.load()

        logger.info(f"Collection '{self.collection_name}' créée + indexée")

    # ------------------------------------------------------------------
    # Insertion
    # ------------------------------------------------------------------

    def insert(
        self,
        texts: List[str],
        embeddings: List[List[float]],
        subjects: List[str],
        difficulties: List[str],
        metadatas: Optional[List[Dict[str, Any]]] = None,
    ):
        if not self.connected:
            logger.error("Insertion impossible : pas de connexion Milvus.")
            return
        n = len(texts)
        assert n == len(embeddings) == len(subjects) == len(difficulties)

        collection = Collection(self.collection_name)

        vectors = [normalize(v) for v in embeddings]

        data = [
            vectors,
            texts,
            subjects,
            difficulties,
            metadatas or [{} for _ in range(n)],
        ]

        collection.insert(data)
        collection.flush()

        logger.info(f"{n} documents insérés")
    

    def index_validated_quiz(self, validated_questions):
        texts = []
        embeddings = []
        subjects = []
        difficulties = []
        metadatas = []
    
        for q in validated_questions:
            # 1. On prépare le texte pour l'embedding (Sémantique)
            search_text = f"Matière: {q['matiere']} | Question: {q['question']}"
            
            # 2. On génère l'embedding correspondant
            emb = embedder_service.embed(search_text) 
            
            texts.append(search_text)
            embeddings.append(emb)
            subjects.append(q['matiere'])
            difficulties.append(q.get('difficulty', 'moyen'))
            
            # 3. On met tout le reste dans le JSON metadata
            metadatas.append({
                "options": q['options'],
                "reponse": q['reponse'],
                "explication": q['explication'],
                "type_concours": q['concours_type'] # Filtrable via JSON plus tard
            })
    
        # 4. Insertion massive
        self.insert(texts, embeddings, subjects, difficulties, metadatas)
    # ------------------------------------------------------------------
    # Recherche
    # ------------------------------------------------------------------

    def search(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        expr: Optional[str] = None,
        score_threshold: float = 0.75,
    ) -> List[Dict[str, Any]]:
        if not self.connected:
            logger.warning("Recherche annulée : pas de connexion Milvus.")
            return []

        collection = Collection(self.collection_name)
        collection.load()

        query_embedding = normalize(query_embedding)

        search_params = {
            "metric_type": "COSINE",
            "params": {"ef": 64},
        }

        results = collection.search(
            data=[query_embedding],
            anns_field="embedding",
            param=search_params,
            limit=top_k,
            expr=expr,
            output_fields=["content", "subject", "difficulty", "metadata"],
        )

        output = []
        for hit in results[0]:
            similarity = float(hit.score)

            # FILTRAGE ESSENTIEL
            if similarity < score_threshold:
                continue

            output.append({
                "pk": hit.id,
                "similarity": round(similarity, 4),
                "content": hit.entity.get("content"),
                "subject": hit.entity.get("subject"),
                "difficulty": hit.entity.get("difficulty"),
                "metadata": hit.entity.get("metadata"),
            })

        return output

    # ------------------------------------------------------------------
    # Utils
    # ------------------------------------------------------------------

    def count(self) -> int:
        return Collection(self.collection_name).num_entities

    def drop(self):
        if utility.has_collection(self.collection_name):
            utility.drop_collection(self.collection_name)
            logger.info(f"Collection '{self.collection_name}' supprimée")


vector_store = VectorStore()
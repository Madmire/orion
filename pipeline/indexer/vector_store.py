"""
interface avec la vector db.
utilise milvus.
"""

from typing import List, Dict, Any, Optional


class VectorStore:
    """wrapper pour la vector db."""
    
    def __init__(self, host: str = "localhost", port: int = 19530):
        self.host = host
        self.port = port
        # todo: connexion milvus
    
    def create_collection(self, name: str, dimension: int = 384):
        """cree une collection pour stocker les vecteurs."""
        # todo: implementer
        pass
    
    def insert(
        self, 
        collection: str, 
        vectors: List[List[float]], 
        metadata: List[Dict[str, Any]]
    ):
        """insere des vecteurs avec leurs metadonnees."""
        # todo: implementer
        pass
    
    def search(
        self, 
        collection: str, 
        query_vector: List[float], 
        top_k: int = 10,
        filters: Optional[Dict] = None
    ) -> List[Dict[str, Any]]:
        """recherche les vecteurs les plus proches."""
        # todo: implementer
        return []


"""
service rag (retrieval-augmented generation) pour recherche semantique.
"""

from typing import List, Optional

from orion.pipeline.indexer.vector_store import vector_store
from orion.pipeline.indexer.embeddings import embedder_service


class RAGService:
    """service de recherche semantique dans la base de questions."""
    
    def __init__(self):
        self.vector_store = vector_store
        self.llm = None # llm non défini pour l'instant
    
    def search_questions(
        self, 
        query: str, 
        subject: Optional[str] = None,
        difficulty: Optional[str] = None,
        concours_type: Optional[str] = None,
        limit: int = 10
    ) -> List[dict]:
        """
        recherche semantique de questions.
        utilise les embeddings et la vector db.
        """
        # 1. Préparation de la requête sémantique
        search_text = f"Matière: {subject} | Question: {query}" if subject else query
        query_embedding = embedder_service.embed(search_text)

        # 2. Construction de l'expression de filtrage
        filters = []
        if subject:
            filters.append(f'subject == "{subject}"')
        if difficulty:
            filters.append(f'difficulty == "{difficulty}"')
        if concours_type:
            # Filtrage sur un champ JSON
            filters.append(f'metadata["type_concours"] == "{concours_type}"')
        
        expr = " and ".join(filters) if filters else None

        # 3. Recherche via la méthode de VectorStore
        results = self.vector_store.search(
            query_embedding=query_embedding,
            top_k=limit,
            expr=expr
        )

        # 4. Formatage des résultats (la méthode search le fait déjà en partie)
        return results
    
    def generate_explanation(self, question: dict, user_answer: str) -> str:
        """genere une explication pour une reponse incorrecte."""
        # todo: implementer avec llm
        pass

rag_service = RAGService()


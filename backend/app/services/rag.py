"""
service rag (retrieval-augmented generation) pour recherche semantique.
"""

from typing import List, Optional


class RAGService:
    """service de recherche semantique dans la base de questions."""
    
    def __init__(self, vector_store=None, llm=None):
        self.vector_store = vector_store
        self.llm = llm
    
    def search_questions(
        self, 
        query: str, 
        subject: Optional[str] = None,
        limit: int = 10
    ) -> List[dict]:
        """
        recherche semantique de questions.
        utilise les embeddings et la vector db.
        """
        # todo: implementer avec milvus/langchain
        pass
    
    def generate_explanation(self, question: dict, user_answer: str) -> str:
        """genere une explication pour une reponse incorrecte."""
        # todo: implementer avec llm
        pass


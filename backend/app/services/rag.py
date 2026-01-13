"""
service rag (retrieval-augmented generation) pour recherche semantique.
"""

from typing import List, Optional
import logging

from langchain_google_genai import ChatGoogleGenerativeAI

try:
    from pipeline.indexer.vector_store import vector_store
    from pipeline.indexer.embeddings import embedder_service
except ImportError:
    # Fallback pour eviter les erreurs d'import si lance depuis backend/
    import sys
    import os
    sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../..")))
    from pipeline.indexer.vector_store import vector_store
    from pipeline.indexer.embeddings import embedder_service

from ..config import get_settings

logger = logging.getLogger(__name__)


class RAGService:
    """service de recherche semantique dans la base de questions."""
    
    def __init__(self):
        self.vector_store = vector_store
        self.settings = get_settings()
        
        # Initialisation du LLM si la clé est présente
        if self.settings.gemini_api_key or self.settings.google_api_key:
            api_key = self.settings.gemini_api_key or self.settings.google_api_key
            self.llm = ChatGoogleGenerativeAI(
                model="gemini-flash-latest",
                google_api_key=api_key,
                temperature=0.3
            )
        else:
            self.llm = None
    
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
        if not self.vector_store.connected:
            return []

        # 1. Préparation de la requête sémantique
        search_text = f"Matière: {subject} | Question: {query}" if subject else query
        query_embedding = embedder_service.embed(search_text)

        # 2. Construction de l'expression de filtrage
        filters = []
        if subject:
            filters.append(f'subject == "{subject}"')
        if difficulty:
            filters.append(f'difficulty == "{difficulty}"')
        # Note: metadata filtering in Milvus usually requires loading collection and query
        # Here assuming standard scalar filtering or handled within vector_store.search impl if updated
        
        expr = " and ".join(filters) if filters else None

        # 3. Recherche via la méthode de VectorStore
        results = self.vector_store.search(
            query_embedding=query_embedding.tolist(),
            top_k=limit,
            expr=expr,
            score_threshold=0.55
        )

        return results
    
    async def generate_explanation(self, question: dict, user_answer: str) -> str:
        """genere une explication pour une reponse incorrecte."""
        if not self.llm:
            return "Correction non disponible (IA non configurée)."
            
        q_text = question.get('content', '')
        correct = question.get('reponse', '')
        
        prompt = f"""
        Question: {q_text}
        Réponse correcte: {correct}
        Réponse étudiant: {user_answer}
        
        Explique brièvement pourquoi la réponse est correcte ou incorrecte.
        """
        
        try:
            resp = await self.llm.ainvoke(prompt)
            return resp.content
        except Exception as e:
            logger.error(f"Erreur generation explication: {e}")
            return "Erreur lors de la génération de l'explication."

rag_service = RAGService()


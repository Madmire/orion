import os
import requests
from typing import List, Dict
from utils.config import setting

class WebSearchClient:
    def __init__(self):
        self.api_key = setting.TAVILY_API_KEY
        self.base_url = "https://api.tavily.com/search"

    def search_facts(self, query: str) -> str:
        """
        Effectue une recherche et retourne une synthèse textuelle.
        """
        payload = {
            "api_key": self.api_key,
            "query": query,
            "search_depth": "basic",
            "include_answer": True,
            "max_results": 3
        }
        
        try:
            response = requests.post(self.base_url, json=payload)
            response.raise_for_status()
            data = response.json()
            
            # On récupère le contenu des résultats pour le contexte du LLM
            context = "\n".join([result['content'] for result in data.get('results', [])])
            return context
        except Exception as e:
            print(f"Erreur WebSearch : {e}")
            return ""
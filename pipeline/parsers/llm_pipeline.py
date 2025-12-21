# groq_client.py
import requests
import json
import re

import google.generativeai as genai
from typing import Dict, Any, Union, Optional
from db.mongo_database import db_connection
from utils.config import setting

class LLMPipeline:
    def __init__(self, groq_api_key: str, groq_api_url: str = "https://api.groq.com/openai/v1/chat/completions", gemini_api_key: Optional[str] = None):

        # Initialisation des clés API et configuration Gemini si fournie
        self.groq_api_key = groq_api_key
        self.groq_api_url = groq_api_url

        genai.configure(api_key=gemini_api_key)
        self.model = genai.GenerativeModel('gemini-2.5-flash')




        # Prompt pour l'extraction des quiz
        self.prompt = """
            Tu es un expert des concours directs au Burkina Faso (ENAM, ENAREF, Police, Greffiers, Magistrature, etc.).
            Analyse cette page et transforme TOUT le contenu utile en questions-réponses pour révision.
            
            Retourne EXCLUSIVEMENT ce JSON valide (rien d'autre, pas de markdown, pas de ```json) :
            
            {
              "type_concours": "Greffier et Secrétaire des Greffes et Parquets" ou "Police nationale" ou "Magistrature" ou "" si non mentionné,
              "matiere": "culture generale" ou "droit constitutionnel" ou "mathematiques" ou "histoire-geographie" ou "" si non mentionné,
              "questions": [
                {
                  "numero": "1" ou "" si non numérotée,
                  "type": "qcm",
                  "texte": "Texte complet de la question",
                  "options": {"A": "Option A", "B": "B": "Option B", "C": "...", "D": "..."},
                  "reponse": "B" ou "" si pas d'annotation visible (cochée, surlignée, couleur, cercle, coche),
                  "explication": "Justification si présente, sinon ''"
                },
                {
                  "numero": "15" ou "",
                  "type": "ouverte",
                  "texte": "Développez le rôle du Conseil constitutionnel au Burkina Faso.",
                  "reponse": "Texte de la réponse manuscrite si visible, sinon ''"
                },
                {
                  "numero": "",
                  "type": "info_transformee",
                  "texte": "Quelle est la date de création de l’ENAM ?",
                  "reponse": "4 décembre 1959"
                },
                {
                  "numero": "",
                  "type": "info_transformee",
                  "texte": "Qui est le directeur actuel de l’ASCE-LC ?",
                  "reponse": "Philippe Néri Kouthon NION"
                }
                // ... toutes les infos factuelles (dates, directeurs, régions, capitales, noces, etc.) deviennent des questions
              ],
              "metadonnees": [
                {
                  "titre": "Points de vente" ou "Contacts revendeurs" ou "",
                  "contenu": "Koudougou - Madi ZONGO 77 43 84 03\\nBobo - Abdoul Moumine ZONGO 66 47 47 40 42\\n..."
                }
              ]
            }
            
            RÈGLES STRICTES À RESPECTER :
            - Pour un QCM → garde "options" et "explication" (vide si pas de justification).
            - Pour une question ouverte ou info_transformee → NE JAMAIS mettre "options" ni "explication". Seulement : numero, type, texte, reponse.
            - Toute liste, tableau, date, nom de directeur, institution, région, capitale, monnaie, noces de mariage → transforme en question claire + réponse exacte.
            - Détecte automatiquement les annotations visuelles (cocher, surligner, couleur, cercle) → remplis "reponse".
            - Analyse l'intégralité du texte pour repérer une section « Corrigé », « Réponses » ou « Grille de correction » (souvent à la fin) ; si elle existe, fais un matching sémantique entre chaque question et la réponse correspondante afin de remplir "reponse" (même pour les QCM sans annotation visuelle).
            - Si rien n’est coché/surligné → "reponse": ""
            - Pub, points de vente, numéros de téléphone, noms de librairies → va dans "metadonnees" sans transformation.
            - Si pas de métadonnées → "metadonnees": []
            - Ne retourne QUE le JSON, rien avant, rien après, pas de ```.
        """

    def extract_quiz_with_groq(self, content: Union[str, Dict[str, Any]]) -> str:
        """
        Appelle l'API Groq et retourne la réponse brute du LLM.
        """
        if isinstance(content, dict):
        # Sécuriser la sérialisation JSON même si le dict contient des types non sérialisables (set, etc.)
            content_str = json.dumps(content, ensure_ascii=False, indent=2, default=str)
        else:
            content_str = str(content)

        full_prompt = f"{self.prompt}\n\nContenu à analyser :\n{content_str}"

        headers = {
            "Authorization": f"Bearer {self.groq_api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": "llama-3.3-70b-versatile",
            "messages": [
                {"role": "system", "content": "Tu es un extracteur de données JSON pur. Ne réponds QUE par le JSON, sans texte avant ou après."},
                {"role": "user", "content": full_prompt}
            ],
            "temperature": 0.1,
        }

        response = requests.post(self.groq_api_url, headers=headers, json=payload)
        
        if response.status_code != 200:
            raise ValueError(f"Erreur API Groq : {response.status_code} - {response.text}")

        response_data = response.json()
        return response_data['choices'][0]['message']['content']
    
    def extract_quiz_with_gemini(self, content: Union[str, Dict[str, Any]]) -> str:
        """
        Appelle l'API Gemini et retourne la réponse brute du LLM.
        """
        try:
            if isinstance(content, dict):
            # Idem pour Gemini : sérialisation robuste des dicts
                content_str = json.dumps(content, ensure_ascii=False, indent=2, default=str)
            else:
                content_str = str(content)

            full_prompt = self.prompt + "\n\nContenu de la page à analyser :\n" + content_str
            
            response = self.model.generate_content(full_prompt)
            
            return response.text
            
        except Exception as e:
            raise ValueError(f"Error calling Gemini API: {e}")


# Initialisation avec les nouveaux paramètres
llm_pipeline = LLMPipeline(groq_api_key=setting.GROK_API_KEY, gemini_api_key=setting.GOOGLE_API_KEY)
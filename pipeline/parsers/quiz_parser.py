"""
parser pour extraire les qcm/qroc depuis le texte brut.
"""
import json
import re
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional, Union

from parsers.llm_pipeline import llm_pipeline
from db.mongo_database import db_connection



class QuestionSchema(BaseModel):
    numero: Optional[str] = ""
    type: str  # qcm, ouverte, info_transformee
    texte: str
    options: Optional[Dict[str, str]] = None
    reponse: str = ""
    explication: Optional[str] = ""

class ParsedQuestion(BaseModel):
    """structure unifiee pour une question extraite."""
    type_concours: str
    matiere: str
    questions: List[QuestionSchema]
    metadonnees: List[Dict[str, str]] = []


class QuizParser:
    """extracteur de questions depuis le texte ocr."""
    
    def __init__(self):
        pass
    
    def clean_and_load_json(self, text: str) -> Dict[str, Any]:
        """
        Nettoie la sortie du LLM pour n'extraire que le JSON valide.
        Gère les cas où le modèle ajoute du Markdown (```json ... ```) ou du texte.
        """
        try:
            # 1. Tentative de chargement direct (cas idéal)
            return json.loads(text)
        except json.JSONDecodeError:
            # 2. Recherche du premier '{' et du dernier '}'
            match = re.search(r'(\{.*\}|\[.*\])', text, re.DOTALL)
            if match:
                clean_json = match.group(0)
                
                # 3. Tenter de corriger les échappements courants
                # Remplacer les backslash simples qui ne font pas partie d'une séquence valide
                try:
                    # Échapper les backslashes non suivis de caractères d'échappement valides
                    clean_json = re.sub(r'\\(?!["\\/bfnrtu])', r'\\\\', clean_json)
                    return json.loads(clean_json)
                except json.JSONDecodeError as e:
                    # Afficher un extrait du JSON pour le débogage
                    error_pos = e.pos if hasattr(e, 'pos') else 0
                    start = max(0, error_pos - 50)
                    end = min(len(clean_json), error_pos + 50)
                    excerpt = clean_json[start:end]
                    
                    print(f"Erreur JSON à la position {error_pos}:")
                    print(f"Extrait: ...{excerpt}...")
                    raise ValueError(f"JSON trouvé mais mal formé : {str(e)}")
            
            raise ValueError("Aucun bloc JSON trouvé dans la réponse du modèle.")
        

        
    def parse(self, text: Union[str, Dict[str, Any]]) -> Optional[ParsedQuestion]:
        """
        Parse le texte, valide la structure avec Pydantic et retourne un objet ParsedQuestion.
        
        Args:
            text: Texte brut issu de l'OCR.
        
        Returns:
            Un objet ParsedQuestion si la validation réussit, sinon None.
        """
        try:
            # 1. Obtenir la réponse brute du LLM
            llm_response = llm_pipeline.extract_quiz_with_groq(content=text)
    
            # 2. Nettoyer et charger le JSON en dictionnaire
            quiz_dict = self.clean_and_load_json(llm_response)
    
            # 3. Valider et créer l'objet Pydantic
            # C'est ici que la validation a lieu.
            parsed_quiz = ParsedQuestion(**quiz_dict)
    
            return parsed_quiz
            
        except ValueError as ve:
            print(f"Erreur de validation ou de parsing JSON : {ve}")
            return None
        except Exception as e:
            print(f"Erreur inattendue lors de l'extraction des questions : {e}")
            return None
    
    
    def parse_and_save(self, content: Union[str, Dict[str, Any]], collection_name: str = "quiz_extractions") -> Dict[str, any]:
        """
        parse le texte et extrait les questions, puis stocke dans la db.
        
        args:
            content: texte brut issu de l'ocr.
            collection_name: nom de la collection mongo pour stocker les resultats.
        """
        
        try:
            # La méthode parse retourne maintenant un seul objet validé ou None
            extracted_quiz = self.parse(content)
    
            if not extracted_quiz:
                return {"status": "error", "message": "L'extraction et la validation ont échoué."}

            # Stockage dans la DB
            db_connection.store_data(collection_name=collection_name, data=extracted_quiz.dict())
    
            return {"status": "success", "count": len(extracted_quiz.questions)}
        except Exception as e:
            print(f"Erreur lors de l'analyse et du stockage des questions : {e}")
            return {"status": "error", "message": str(e)}


quiz_parser = QuizParser()



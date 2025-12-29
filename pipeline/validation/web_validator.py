import os
import json
import requests
from typing import List, Dict, Any, Optional
from db.mongo_database import db_connection 
from parsers.llm_pipeline import llm_pipeline 
from utils.search_engine import WebSearchClient
from indexer.vector_store import vector_store

class QuizValidator:
    def __init__(self):
        self.web_search_client = WebSearchClient()
        self.db_conn = db_connection

    def validate_question(self, question_text: str, option: Optional[Dict[str, str]], proposed_answer: str) -> Dict:
        """
        Vérifie si la réponse proposée est correcte selon le web.
        """
        # 1. Lancer la recherche web
        if option:
            options_text = ", ".join([f"{key}: {value}" for key, value in option.items()])
            question_text = question_text + f" Options: {options_text}"
            keywords_burkina = ["Burkina", "Faso", "Ouagadougou", "ministre", "décret", "local"]
            if any(word in question_text for word in keywords_burkina):
                question_text += " Burkina Faso"
            print("Question avec options pour validation:", question_text)
        search_context = self.web_search_client.search_facts(question_text)

        #print("Contexte web récupéré pour la validation:", search_context)

        # 2. Demander au LLM de juger avec le contexte web
        prompt = f"""
        CONTEXTE WEB RÉCUPÉRÉ :
        {search_context}
        
        QUESTION À VALIDER : {question_text}
        RÉPONSE À VÉRIFIER : {proposed_answer}
        
        Tâche :
         - Analyse si la réponse est exacte selon le contexte. 
         - Si incorrecte, propose la bonne réponse.
         - Fournis une explication concise basée sur le contexte web.
         - si la question est de forme qcm et la réponse est incorrecte:
          - si elle correspond à l'une des options fournies, donner la lettre correspondante (A, B, C, D, etc.) dans response_letter et mettre is_correspond_option à True
          - sinon, donner la réponse correcte dans 'correction_si_besoin', mets UNIQUEMENT le nom de l'entité correcte (ex: "Venezuela", "Ouagadougou", "1960"). Pas de phrases
            et mettre is_correspond_option à False et la lettre logique à ajouter dans les options de reponse(ex: si dans les option on a A,B,C,D , mettre add_option: E)
        Renvoie un JSON : 
        {{
          "is_correct": boolean,
          "confidence_score": float (0-1),
          "correction_si_besoin": "texte",
          "is_correspond_option": boolean (si QCM),
          "response_letter": "lettre si QCM et is_correspond_option est True",
          "add_option": "lettre logique à ajouter si is_correspond_option est False",
          "explication_web": "..."
        }}

        RÈGLES DE SORTIE :
        - Ne fournis aucun commentaire avant ou après le JSON.
        - Assure-toi que 'confidence_score' reflète la certitude réelle basée sur la qualité du 'search_context'.
        """
        
        validation_result_str = llm_pipeline.extract_quiz_with_groq(prompt=prompt, content=None)
        
        try:
            validation_result = json.loads(validation_result_str)
            return validation_result
        except json.JSONDecodeError:
            print(f"Erreur: La réponse du LLM n'est pas un JSON valide. Réponse reçue : {validation_result_str}")
            # Retourner un dict d'erreur ou lever une exception comme vous préférez
            return {
                "is_correct": False,
                "confidence_score": 0.0,
                "correction_si_besoin": "Erreur de format de réponse du LLM",
                "is_correspond_option": False,
                "response_letter": "",
                "add_option": "",
                "explication_web": "Impossible de valider la question car la réponse du LLM était mal formée."
            }

    def fetch_unverified_quizzes(self, collection_name: str) -> List[Dict[str, Any]]:
        """
        Récupère les quiz non vérifiés depuis la collection spécifiée.
        """
        with self.db_conn.get_db() as db:
            collection = db[collection_name]
            unverified = list(collection.find({"verify": False}))
            print(f"Found {len(unverified)} unverified documents.")
            return unverified 

    def validate_and_correct_quiz(self, quiz_doc: Dict[str, Any]) -> Dict[str, Any]:
        
        validated_questions = []
        matiere = quiz_doc.get('matiere',"")
        concours_type = quiz_doc.get('type_concours',"")

        for question in quiz_doc.get('questions', []):
          
            should_validate = True
            if should_validate:
                if question.get('type','').lower() == 'qcm':
                    validation_result = self.validate_question(
                        question_text=question.get('texte', ''),
                        option=question.get('options', {}),
                        proposed_answer=question.get('reponse', '')
                    )
                else:
                    validation_result = self.validate_question(
                        question_text=question.get('texte', ''),
                        option=None,
                        proposed_answer=question.get('reponse', '')
                    )
                print("Résultat de la validation:", validation_result)
                if validation_result.get('is_correct'):

                    explication = f"{question.get('explication', '')} " + validation_result.get('explication_web', '')
                    validated_questions.append({
                        "concours_type": concours_type,
                        "matiere": matiere,
                        "question": question.get('texte', ''),
                        "options": question.get('options', {}),
                        "reponse": question.get('reponse', ''),
                        "explication": explication
                    })
                elif not validation_result.get('is_correct'): # Cas où validation_result.get('is_correct') est False
                    corrected_val = validation_result.get('correction_si_besoin', '')
                    explication = validation_result.get('explication_web', '')
                    
                    final_reponse = "" # Variable pour stocker la lettre finale
                
                    if question.get('type','').lower() == 'qcm':
                        if validation_result.get('is_correspond_option'):
                            # Cas A: La bonne réponse est déjà dans A, B, C ou D
                            final_reponse = validation_result.get('response_letter', '')
                        else:
                            # Cas B: Il faut ajouter une option (ex: E)
                            current_options = question.get('options', {})
                            new_key = validation_result.get('add_option', '') # 'E' par défaut
                            
                            # 1. On ajoute réellement l'option au dictionnaire
                            current_options[new_key] = corrected_val
                            
                            # 2. IMPORTANT: La réponse du quiz doit être la LETTRE, pas la valeur
                            final_reponse = new_key
                            
                            # On met à jour l'objet question pour être sûr
                            question['options'] = current_options
                    else:
                        # Pour une question ouverte
                        final_reponse = corrected_val
                
                    # Ajout à la liste finale avec les options mises à jour
                    validated_questions.append({
                        "concours_type": concours_type,
                        "matiere": matiere,
                        "question": question.get('texte', ''),
                        "options": question.get('options', {}), 
                        "reponse": final_reponse,               
                        "explication": explication
                    })
            else:
                validated_questions.append({
                    "concours_type": concours_type,
                    "matiere": matiere,
                    "question": question.get('texte', ''),
                    "options": question.get('options', {}),
                    "reponse": question.get('reponse', ''),
                    "explication": question.get('explication', '')
                })

        return validated_questions

    def process_and_store_validated_quizzes(self, source_collection: str, target_collection: str):
        """
        Fetches unverified quizzes, validates them, and stores them in a new collection.
        """
        unverified_docs = self.fetch_unverified_quizzes(source_collection)
        
        for doc in unverified_docs:
            print("Processing de la validation des questions du document ID:", doc.get('_id'))
            validated_extraction = self.validate_and_correct_quiz(doc)

            # Stocker les résultats validés dans la collection cible
            self.db_conn.store_data(target_collection, validated_extraction, validate=False)
            print(f"Stored validated extraction for source doc ID: {doc.get('_id')}")

            # Indexer les questions validées dans la vector store
            vector_store.index_validated_quiz(validated_extraction)

            with self.db_conn.get_db() as db:
                db[source_collection].update_one(
                    {'_id': doc.get('_id')},
                    {'$set': {'verify': True}}
                )
                print(f"Updated source document {doc.get('_id')} to verify: True")




quiz_validator = QuizValidator()



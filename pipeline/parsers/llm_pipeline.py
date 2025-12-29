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
              "type_concours": "Extrait le nom du concours du texte. Il est souvent dans le titre ou l'en-tête. Il peut être un des éléments de la liste fournie, mais pas obligatoirement. Si non mentionné, mettre une chaîne vide.",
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
            - Analyse l'intégralité du texte pour repérer une section « Corrigé », « Réponses » ou « Grille de correction » (souvent à la fin) ; si elle existe, fais un matching sémantique entre chaque question et la réponse correspondante afin de remplir "reponse" (même pour les QCM sans annotation visuelle).
            - Si rien n’est coché/surligné → "reponse": ""
            - Pub, points de vente, numéros de téléphone, noms de librairies → va dans "metadonnees" sans transformation.
            - Si pas de métadonnées → "metadonnees": []
            - Ne retourne QUE le JSON, rien avant, rien après, pas de ```.
        """

        self.concours_types = [
            "Infirmier",
            "Technicien biomédical (laboratoire)",
            "Technicien biomédical (maintenance)",
            "Technicien radiologie",
            "Préparateur d’État en pharmacie",
            "Technicien en médecine Physique et Réadaptation",
            "Secrétaire médical",
            "Technicien en bâtiment (maçonnerie)",
            "Technicien en topographie",
            "Technicien en dessin",
            "Technicien en froid et climatisation",
            "Technicien en électricité bâtiment",
            "Technicien en construction métallique",
            "Technicien en menuiserie bois",
            "Génie civil",
            "Technicien en Maintenance génie électrique",
            "Technicien en mécanique automobile option électricité ou électronique",
            "Technicien en mécanique auto option véhicule poids lourd",
            "Technicien en mécanique auto option véhicule léger",
            "Technicien en mécanique auto option engin",
            "Technicien en mécanique générale",
            "Technicien en maintenance industrielle",
            "Secrétaire administratif",
            "Technicien en génie logiciel",
            "Technicien en réseaux informatiques",
            "Technicien en Maintenance Automobile",
            "Technicien en Electromécanique",
            "Technicien en Structure Métallique",
            "Technicien en Electrotechnique/Électromécanique",
            "Technicien en froid et climatisation (automobile)",
            "Gestionnaire des Ressources Humaines",
            "Comptable",
            "Cuisinier",
            "Maître d’hôtel",
            "Assistant en éducation sociale",
            "Assistant en éducation féminine",
            "Assistant en éducation spécialisée",
            "Éducateur de la petite enfance",
            "Maître en Science et Technique des Activités Physiques et Sportives (STAPS) option entraînement",
            "Maître en Science et Technique des Activités Physiques et Sportives (STAPS) option santé",
            "Assistant des affaires culturelles",
            "Assistant en gestion du patrimoine culturel",
            "Assistant des services touristiques ou hôteliers",
            "Assistant en Documentation",
            "Communication digitale",
            "Monteur vidéo",
            "Cadreur Vidéo",
            "Greffier",
            "Technicien en Électromécanique",
            "Technicien en Électrotechnique",
            "Greffiers et Secrétaires de Greffes et Parquets",
            "Accoucheuses Brevetés (AB)",
            "Infirmiers Diplômés d'Etat (IDE)",
            "Sages Femmes et Maïeuticiens d’État (SFME/LSO)",
            "Agents Communautaire de Santé (ASC)",
            "Douanes & Paramilitaires",
            "Assistant",
            "Conseiller des Affaires Economiques",
            "Des Douanes",
            "Contrôleur des Douanes",
            "Technicien d'Hygiène Hospitalière (THH)",
            "Technologistes Biomédicaux (TBM)",
            "Contrôleur / Inspecteur des Impôts",
            "Conseillers d'Education",
            "ENAREF A",
            "Professeurs des Ecoles",
            "Attachés d'Intendance Scolaire et Universitaire (AISU)",
            "Professeurs Certifiés des Lycées et Collèges d'Enseignement Général Option : Français",
            "Assistants des Affaires Etrangères",
            "Sous Officiers de Police",
            "Sapeurs Pompiers",
            "Des Eaux et Forêts",
            "Secrétaires des Affaires Etrangères",
            "Elèves Officiers d'Active (EOA)",
            "Educateurs de la Petite Enfance",
            "Assistants en Interprétation Judiciaire",
            "Ingénieurs en Génie Biomédical",
            "Agriculture",
            "Elevage et Santé Animale",
            "Douane",
            "ENAREF Cycle A",
            "ENAREF Cycle B",
            "ENAREF Cycle C",
            "Conseillers d'Orientation Scolaire et Professionnelle",
            "Ingénieur en Agriculture",
            "Professeurs Certifiés des Lycées et Collèges d'Enseignement Général Option : Histoire & Géographie",
            "Assistant en Droits Humains",
            "Conseiller en Gestion des Ressources Humaines et Management des Administrations",
            "Instituteurs Adjoints Certifiés (ENEP)",
            "Attachés d'Education",
            "Sages Femmes",
            "Agents de Santé Communautaire",
            "Accoucheuses Brevetées",
            "Technicien d'Hygiène Hospitalier",
            "Assistants en Gestion des Ressources Humaines et Management des Administrations",
            "Sous-Officiers de Gendarmerie",
            "Sous Officiers d'Active (ESOA)",
            "Agronomie",
            "Conseillers en Statistique et en Analyse de Développement",
            "Technicien Supérieur d'Elevage et de Santé Animale",
            "Sécurité Pénitentiaire",
            "Gestionnaires des Services de Santé",
            "Assistant des Affaires Economiques",
            "Professeurs Agrégés de l'Enseignement Secondaire Option / SVT",
            "Administration Economique et Financière",
            "Administrateur des Services de Santé",
            "Inspecteur des Douanes",
            "Inspecteur des Impôts",
            "Inspecteur du Trésor",
            "Administrateur des Services Financiers",
            "Contrôleurs des Services Financiers",
            "CAPES Physique Chimie",
            "Technicien Supérieur en Maintenance Biomédicale",
            "Conseiller des Affaires Etrangères",
            "Agents Techniques de l'Environnement et des Techniciens Supérieurs de l'Environnement",
            "Techniciens Supérieurs en Hydraulique",
            "Médecins Spécialistes",
            "IDS Option Maths/PC",
            "Ingénieur de Conception de Génie Rural",
            "Ingénieur de Conception de Génie Civil",
            "Inspecteur du Travail",
            "Physiciens Médicaux",
            "Maître d'EPS",
            "IDS Option SVT",
            "Techniciens Biomédicaux",
            "Mines et des Carrières",
            "Conseiller des Ressources Humaines et Management des Organisations",
            "Conseiller en Éducation Sociale",
            "Conseiller d'Orientation Scolaire et Professionnelle",
            "Psychologue Clinicien",
            "Inspecteur de Travail",
            "CAPES CAP-CEG SVT",
            "CAPES Mathématique",
            "Agronomie et Vulgarisation Agricole",
            "CAPES CAP-CEG Histoire/Géographie",
            "CAPES CAP-CEG Anglais",
            "Conseiller en Aménagement et en Développement Local",
            "Ingénieur de Conception en Géomètre",
            "Conseillers en Economie et Développement",
            "Pharmaciens Spécialistes",
            "Ingénieurs en Transport",
            "Administrateur Civil",
            "Technicien Supérieur en Maintenance Biomédical Spécialisé"
          ]

    def extract_quiz_with_groq(self, content: Optional[Union[str, Dict[str, Any]]], prompt: Optional[str] = None) -> str:
        """
        Appelle l'API Groq et retourne la réponse brute du LLM.
        """
        if prompt is None:
            prompt = self.prompt

            concours_list_str = "\n\nVoici une liste non exhaustive de types de concours pour t'aider à identifier celui dans le texte:\n" + "\n".join(f"- {t}" for t in self.concours_types)
            prompt = prompt + concours_list_str

        headers = {
            "Authorization": f"Bearer {self.groq_api_key}",
            "Content-Type": "application/json"
        }

        if content is None:
            full_prompt = prompt
        else:   
            if isinstance(content, dict):
            # Sécuriser la sérialisation JSON même si le dict contient des types non sérialisables (set, etc.)
                content_str = json.dumps(content, ensure_ascii=False, indent=2, default=str)
            else:
                content_str = str(content)
            
            full_prompt = f"{prompt}\n\nContenu à analyser :\n{content_str}"
    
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
    
    def extract_quiz_with_gemini(self, content: Optional[Union[str, Dict[str, Any]]], prompt: Optional[str] = None) -> str:
        """
        Appelle l'API Gemini et retourne la réponse brute du LLM.
        """
        try:
            
            if prompt is None:
                prompt = self.prompt

            concours_list_str = "\n\nVoici une liste non exhaustive de types de concours pour t'aider à identifier celui dans le texte:\n" + "\n".join(f"- {t}" for t in self.concours_types)
            prompt_with_list = prompt + concours_list_str
              
            if content is None:
                full_prompt = prompt_with_list
            else:
                if isinstance(content, dict):
                    content_str = json.dumps(content, ensure_ascii=False, indent=2, default=str)
                else:
                    content_str = str(content)
                full_prompt = prompt_with_list + "\n\nContenu de la page à analyser :\n" + content_str
            
            response = self.model.generate_content(full_prompt)
            
            return response.text
            
        except Exception as e:
            raise ValueError(f"Error calling Gemini API: {e}")


llm_pipeline = LLMPipeline(groq_api_key=setting.GROK_API_KEY, gemini_api_key=setting.GOOGLE_API_KEY)
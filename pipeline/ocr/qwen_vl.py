"""
backend ocr utilisant qwen-vl.
meilleur pour les docs de type 2 (reponses marques surlignees, cochees, encercles, etc.).
"""

from pathlib import Path
import fitz  # PyMuPDF
import base64
from typing import List, Dict, Any
from huggingface_hub import InferenceClient
import io
import json
from PIL import Image

#from ocr.base import BaseOCR
from utils.config import setting



class QwenVLOCR():
    """implementation qwen-vl pour l'extraction ocr."""
    
    def __init__(self, token: str, model_name: str = "Qwen/Qwen2.5-VL-72B-Instruct"):

        if not token:
            raise ValueError("Token HuggingFace manquant.")

        self.client = InferenceClient(model=model_name, token=token)

        self.qcm_prompt = """
        Tu es un expert en analyse de documents. Analyse l'image (qui peut contenir une ou deux pages de QCM) et retourne un JSON strict.

        Tâche :
        1.  **Extraire les questions** : Identifie chaque question, son numéro, son texte, ses options (A/B/C/D) et la réponse sélectionnée (cochée, surlignée, etc.).
        2.  **Extraire les métadonnées** : Identifie toute information qui n'est PAS une question, comme le titre du document, les en-têtes, les pieds de page, les instructions générales, etc.

        IMPORTANT :
        - Si une question est coupée entre deux pages, fusionne-la correctement.
        - Si une réponse est ambiguë, marque la confiance comme "faible".

        Format de sortie JSON attendu :
        {
          "metadata": {
            "titre": "Titre du document ou du concours",
            "instructions": "Instructions générales trouvées sur la page",
            "autres_informations": "Tout autre texte pertinent qui n'est pas une question."
          },
          "questions": [
            {
              "numero": "1",
              "texte": "Texte complet de la question.",
              "options": {"A": "Option A", "B": "Option B", "C": "Option C", "D": "Option D"},
              "reponse": "C",
              "confiance": "élevée"
            }
          ]
        }
        """
        self.psycho_prompt = """
        Tu es expert en tests psychotechniques.

        Tâche :
        1. Identifie chaque question.
        2. Résous-la logiquement.
        3. Donne la réponse finale.
        4. Explique brièvement le raisonnement.
        
        Structure claire et numérotée.
        """

    @staticmethod
    def pdf_page_to_base64(pdf_path: Path, page_index: int = 0, dpi=200) -> str:
        """
        Convertit une page PDF en image Base64 directement en mémoire.
        Idéal pour l'envoi vers une API (Qwen-VL, GPT-4o).
        """
        doc = fitz.open(pdf_path)
        
        # Gestion sécurisée de l'index de page
        if page_index >= len(doc):
            doc.close()
            raise ValueError(f"La page {page_index} n'existe pas.")
    
        page = doc[page_index]
        
        # Zoom pour améliorer la qualité OCR (200 DPI comme avant)
        pix = page.get_pixmap(matrix=fitz.Matrix(dpi / 72, dpi / 72))
        
        # --- CHANGEMENT ICI ---
        image_bytes = pix.tobytes("png")
        
        doc.close()
        
        # Encodage en base64 (string) pour l'envoyer au LLM
        return base64.b64encode(image_bytes).decode('utf-8')


    def infer_image(self, img_b64, prompt):

        res = self.client.chat.completions.create(
            messages=[{
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/png;base64,{img_b64}"
                        }
                    }
                ]
            }],
            temperature=0.1
        )
        return res.choices[0].message.content


    def extract_qcm(self, file_path: Path) -> Dict[str, Any]:
        """extrait le texte avec qwen-vl."""
        
        print(f"Debut de l'extraction avec QWENVL pour: {file_path.name}")

        try:
            # Ouvre le document pour connaître le nombre de pages
            
            doc = fitz.open(file_path)
            page_count = len(doc)
            doc.close()

            pages_results = []
            for p in range(page_count):
                img_b64 = self.pdf_page_to_base64(file_path, page_index=p)
                result = self.infer_image(img_b64, self.qcm_prompt)
                pages_results.append({"page": p, "text": result})

            return {"text": pages_results, 
                    "metadata": {"page_count": page_count}}

        except Exception as e:
            print(f"Ereur QwenVL sur {file_path.name}: {str(e)}")
            return {}
    

    def extract_psycho(self, file_path: Path) -> Dict[str, Any]:
         """extrait le texte avec qwen-vl."""
         
         print(f"Debut de l'extraction avec QWENVL pour: {file_path.name}")
         try:
             
            doc = fitz.open(file_path)
            page_count = len(doc)
            doc.close()
            pages_results = []
            for p in range(page_count):
                img_b64 = self.pdf_page_to_base64(file_path, page_index=p)
                result = self.infer_image(img_b64, self.psycho_prompt)
                pages_results.append({"page": p, "text": result})

            return {"text": pages_results, 
                    "metadata": {"page_count": page_count}}
         except Exception as e:
             print(f"Ereur QwenVL sur {file_path.name}: {str(e)}")
             return {}

Qwenlm_ocr = QwenVLOCR(setting.hf_token)
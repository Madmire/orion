"""
backend ocr utilisant qwen-vl.
meilleur pour les docs de type 2 (reponses marques surlignees, cochees, encercles, etc.).
"""

from pathlib import Path
from typing import List, Dict, Any

from pipeline.ocr.base import BaseOCR


class QwenVLOCR(BaseOCR):
    """implementation qwen-vl pour l'extraction ocr."""
    
    def __init__(self, model_name: str = "Qwen/Qwen2-VL", config: dict = None):
        self.model_name = model_name
        self.config = config or {}
        # todo: initialiser le modele
    
    def extract(self, file_path: Path) -> Dict[str, Any]:
        """extrait le texte avec qwen-vl."""
        # todo: implementer
        return {"text": "", "metadata": {}}

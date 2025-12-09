"""
backend ocr utilisant mineru.
meilleur pour les docs de type 1 (reponses explicites sur la meme page).
"""

from pathlib import Path
from typing import List, Dict, Any

from pipeline.ocr.base import BaseOCR


class MinerUOCR(BaseOCR):
    """implementation mineru pour l'extraction ocr."""
    
    def __init__(self, config: dict = None):
        self.config = config or {}
        # todo: initialiser mineru
    
    def extract(self, file_path: Path) -> Dict[str, Any]:
        """extrait le texte avec mineru."""
        # todo: implementer
        return {"text": "", "metadata": {}}

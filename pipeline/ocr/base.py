"""
interface abstraite pour les backends ocr.
permet de facilement switcher entre modeles (model-agnostic).
"""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import List, Dict, Any


class BaseOCR(ABC):
    """classe abstraite pour tous les backends ocr."""
    
    @abstractmethod
    def extract(self, file_path: Path) -> Dict[str, Any]:
        """
        extrait le contenu textuel d'un document.
        
        args:
            file_path: chemin vers le fichier (pdf, image).
            
        returns:
            dict avec 'text' et 'metadata'.
        """
        pass

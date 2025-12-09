"""
parser pour extraire les qcm/qroc depuis le texte brut.
"""

from typing import List, Dict, Any, Optional
from dataclasses import dataclass


@dataclass
class ParsedQuestion:
    """structure unifiee pour une question extraite."""
    # todo: implementer (@Ismael)


class QuizParser:
    """extracteur de questions depuis le texte ocr."""
    
    def __init__(self):
        pass
    
    def parse(self, text: str, doc_type: str = "type_1") -> List[ParsedQuestion]:
        """
        parse le texte et extrait les questions.
        
        args:
            text: texte brut issu de l'ocr.
            doc_type: type de document (type_1, type_2 etc.).
        """
        # todo: implementer parsing
        return []
    
    def match_answers(
        self, 
        questions: List[ParsedQuestion], 
        answers_text: str
    ) -> List[ParsedQuestion]:
        """
        associe les reponses aux questions.
        utile quand les reponses sont en fin de doc.
        """
        # todo: implementer le matching question-reponse
        return questions


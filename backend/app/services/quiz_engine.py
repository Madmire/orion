"""
moteur de quiz adaptatif avec algorithme sm-2 (spaced repetition).
"""

from datetime import datetime, timedelta
from typing import List, Optional

from sqlalchemy.orm import Session


class SM2Algorithm:
    """implementation de l'algorithme sm-2 pour revision espacee."""
    
    @staticmethod
    def calculate_next_review(
        quality: int,  # 0-5 (0=echec total, 5=parfait)
        repetitions: int,
        ease_factor: float,
        interval: int
    ) -> tuple[int, float, int]:
        """
        calcule les nouveaux parametres apres une revision.
        retourne (new_interval, new_ease_factor, new_repetitions).
        """
        # todo: implementer
        pass


class QuizEngine:
    """moteur de generation de quiz adaptatifs."""
    
    def __init__(self, db: Session):
        self.db = db
        self.sm2 = SM2Algorithm()
    
    def get_daily_questions(self, user_id: int, count: int = 10) -> List:
        """
        selectionne les questions du jour pour un utilisateur.
        priorise les questions a reviser (spaced learning).
        """
        # todo: implementer la selection adaptative
        pass
    
    def process_answer(self, user_id: int, question_id: int, is_correct: bool):
        """traite une reponse et met a jour les parametres sm-2."""
        # todo: implementer
        pass


"""
schemas quiz.
"""

from typing import Optional, List
from pydantic import BaseModel


class QuestionResponse(BaseModel):
    """schema de reponse pour une question."""
    id: int
    # todo: implementer
    
    class Config:
        from_attributes = True


class AnswerSubmit(BaseModel):
    """schema pour soumettre une reponse."""
    question_id: int
    user_answer: str


class AnswerResult(BaseModel):
    """schema resultat apres soumission."""
    is_correct: bool
    correct_answer: str
    explanation: Optional[str]


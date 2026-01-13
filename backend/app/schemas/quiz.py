from typing import Optional, List, Dict
from pydantic import BaseModel, Field

class QuestionCreate(BaseModel):
    """schema de creation de question (interne ou api)."""
    content: str = Field(description="L'intitulé de la question")
    question_type: str = "qcm"
    options: Dict[str, str] = Field(description="Dictionnaire des options (ex: {'A': '...', 'B': '...'})")
    correct_answer: str = Field(description="La clé de la bonne réponse (ex: 'A')")
    explanation: Optional[str] = Field(None, description="Explication de la réponse")
    subject: Optional[str] = None
    difficulty: Optional[str] = None
    concours: Optional[str] = None

class QuizGenerationRequest(BaseModel):
    """schema de demande de generation de quiz."""
    subject: str
    count: int = 10
    difficulty: Optional[str] = "moyen"
    concours: Optional[str] = "general"

class QuestionResponse(BaseModel):
    """schema de reponse pour une question."""
    id: Optional[int] = None
    content: str
    options: Dict[str, str]
    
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

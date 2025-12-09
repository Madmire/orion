"""
modeles pour les quiz et questions.
"""

from sqlalchemy import Column, Integer, String, Text, Float, DateTime, ForeignKey, JSON
from sqlalchemy.sql import func

from app.core.database import Base


class Question(Base):
    """table des questions."""
    
    __tablename__ = "questions"
    
    id = Column(Integer, primary_key=True, index=True)
    content = Column(Text, nullable=False)  # enonce de la question
    question_type = Column(String)  # qcm, qroc, etc.
    options = Column(JSON)  # options pour qcm
    correct_answer = Column(Text)
    explanation = Column(Text)  # explication de la reponse
    
    # metadata
    subject = Column(String, index=True)  # matiere
    difficulty = Column(String)  # facile, moyen, difficile
    concours = Column(String, index=True)  # concours source
    source_document = Column(String)  # fichier source
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class QuizAttempt(Base):
    """table des tentatives de quiz (pour spaced learning sm-2)."""
    
    __tablename__ = "quiz_attempts"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    question_id = Column(Integer, ForeignKey("questions.id"), index=True)
    
    user_answer = Column(Text)
    is_correct = Column(Integer)  # 0 ou 1
    
    # parametres sm-2 pour spaced repetition
    ease_factor = Column(Float, default=2.5)
    interval = Column(Integer, default=1)  # jours avant prochaine revision
    repetitions = Column(Integer, default=0)
    next_review = Column(DateTime(timezone=True))
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())


"""
routes pour le moteur de quiz adaptatif.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db

router = APIRouter()


@router.get("/daily")
async def get_daily_quiz(db: Session = Depends(get_db)):
    """genere le quiz quotidien adaptatif pour l'utilisateur."""
    # todo: implementer avec le moteur adaptatif (sm-2)
    return {"message": "endpoint daily quiz"}


@router.post("/submit")
async def submit_answer(db: Session = Depends(get_db)):
    """soumet une reponse et retourne la correction."""
    # todo: implementer
    return {"message": "endpoint submit answer"}


@router.get("/test-blanc")
async def get_test_blanc(db: Session = Depends(get_db)):
    """genere un test blanc complet par matiere/concours."""
    # todo: implementer
    return {"message": "endpoint test blanc"}


@router.get("/search")
async def search_questions(query: str, db: Session = Depends(get_db)):
    """recherche semantique de questions via rag."""
    from app.services.rag import rag_service
    results = rag_service.search_questions(query=query)
    return {"results": results, "count": len(results)}


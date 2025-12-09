"""
routes de gestion des utilisateurs et profils.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db

router = APIRouter()


@router.get("/me")
async def get_current_user(db: Session = Depends(get_db)):
    """recupere le profil de l'utilisateur connecte."""
    # todo: implementer
    return {"message": "endpoint current user"}


@router.put("/me")
async def update_profile(db: Session = Depends(get_db)):
    """met a jour le profil utilisateur (concours cible, matieres, horaires)."""
    # todo: implementer
    return {"message": "endpoint update profile"}


@router.get("/me/progress")
async def get_progress(db: Session = Depends(get_db)):
    """recupere la progression de l'utilisateur."""
    # todo: implementer
    return {"message": "endpoint progress"}


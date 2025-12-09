"""
routes d'authentification: login, register.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db

router = APIRouter()


@router.post("/register")
async def register(db: Session = Depends(get_db)):
    """inscription d'un nouvel utilisateur."""
    # todo: implementer logique d'inscription
    return {"message": "endpoint register"}


@router.post("/login")
async def login(db: Session = Depends(get_db)):
    """connexion d'un utilisateur."""
    # todo: implementer logique de login
    return {"message": "endpoint login"}


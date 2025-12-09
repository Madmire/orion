"""
schemas utilisateur.
"""

from typing import Optional, List
from pydantic import BaseModel, EmailStr


class UserCreate(BaseModel):
    """schema pour creation d'utilisateur."""
    email: EmailStr
    password: str
    full_name: Optional[str] = None
    phone: Optional[str] = None


class UserResponse(BaseModel):
    """schema de reponse utilisateur."""
    id: int
    email: str
    full_name: Optional[str]
    phone: Optional[str]
    target_concours: Optional[str]
    subjects: Optional[List[str]]
    
    class Config:
        from_attributes = True


class UserProfileUpdate(BaseModel):
    """schema pour mise a jour du profil."""
    target_concours: Optional[str] = None
    subjects: Optional[List[str]] = None
    study_schedule: Optional[dict] = None


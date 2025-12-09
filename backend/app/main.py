"""
point d'entree principal de l'api fastapi.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.api.routes import auth, users, quiz, whatsapp

settings = get_settings()

app = FastAPI(
    title="Orion API",
    description="api pour la plateforme de preparation aux concours",
    version="0.1.0",
)

# cors middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # a restreindre en prod
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# routes
app.include_router(auth.router, prefix="/api/v1/auth", tags=["auth"])
app.include_router(users.router, prefix="/api/v1/users", tags=["users"])
app.include_router(quiz.router, prefix="/api/v1/quiz", tags=["quiz"])
app.include_router(whatsapp.router, prefix="/api/v1/whatsapp", tags=["whatsapp"])


@app.get("/health")
async def health_check():
    """endpoint de verification de sante de l'api."""
    return {"status": "ok"}


"""
configuration centrale de l'app.
charge les variables d'environnement et definit les settings.
"""

from functools import lru_cache
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """parametres de configuration de l'app."""
    
    # app
    app_name: str = "orion-api"
    debug: bool = False
    
    # database
    database_url: str = "postgresql://user:password@localhost:5432/orion"
    postgres_user: str = "orion"
    postgres_password: str = "orion"
    postgres_db: str = "orion"
    mongo_url: str = ""
    
    # redis
    redis_url: str = "redis://localhost:6379/0"
    
    # jwt
    secret_key: str = "changeme-in-prod"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    
    # twilio/whatsapp
    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_whatsapp_number: str = ""
    
    # vector db
    milvus_host: str = "localhost"
    milvus_port: int = 19530
    
    # llm
    openai_api_key: str = ""
    gemini_api_key: str = ""
    google_api_key: str = ""
    grok_api_key: str = ""
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


@lru_cache
def get_settings() -> Settings:
    """retourne l'instance singleton des settings."""
    return Settings()


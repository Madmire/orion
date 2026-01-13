import os
from pydantic_settings import BaseSettings
from dotenv import load_dotenv, find_dotenv

load_dotenv(find_dotenv())

class Settings(BaseSettings):
    
    # GROK
    GROK_API_KEY: str = os.getenv("GROK_API_KEY") or ""

    # GEMINI
    GOOGLE_API_KEY: str = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY") or ""

    # MONGODB
    mongo_url: str = os.getenv("MONGO_URL") or ""
    db_name: str = os.getenv("DB_NAME", "orion_db")

    # AWS
    bucket_name: str = os.getenv("BUCKET_NAME") or ""
    aws_region: str = os.getenv("AWS_REGION") or ""
    aws_access_key_id: str = os.getenv("aws_access_key_id") or ""
    aws_secret_access_key: str = os.getenv("aws_secret_access_key") or ""

    # HUGGING FACE
    hf_token: str = os.getenv("HF_TOKEN") or ""

    # TAVILY
    TAVILY_API_KEY: str = os.getenv("TAVILY_API_KEY") or ""


setting = Settings()
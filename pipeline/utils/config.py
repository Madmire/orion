import os
from pydantic_settings import BaseSettings
from dotenv import load_dotenv, find_dotenv

load_dotenv(find_dotenv())

class Settings(BaseSettings):
    
    # GROK
    GROK_API_KEY: str = os.getenv("GROK_API_KEY")

    # GEMINI
    GOOGLE_API_KEY: str = os.getenv("GOOGLE_API_KEY")

    # MONGODB
    mongo_url: str = os.getenv("MONGO_URL")
    db_name: str = os.getenv("DB_NAME", "orion_db")

    # AWS
    bucket_name: str = os.getenv("BUCKET_NAME")
    aws_region: str = os.getenv("AWS_REGION")
    aws_access_key_id: str = os.getenv("aws_access_key_id")
    aws_secret_access_key: str = os.getenv("aws_secret_access_key")

    # HUGGING FACE
    hf_token: str = os.getenv("HF_TOKEN")

    # TAVILY
    TAVILY_API_KEY: str = os.getenv("TAVILY_API_KEY")


setting = Settings()
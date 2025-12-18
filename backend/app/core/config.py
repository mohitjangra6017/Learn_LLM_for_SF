import os
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

load_dotenv(override=True)

class Settings(BaseSettings):
    PROJECT_NAME: str = "AI Data Builder"
    SF_CLIENT_ID: str = os.getenv("SF_CLIENT_ID", "")
    SF_CLIENT_SECRET: str = os.getenv("SF_CLIENT_SECRET", "")
    SF_REDIRECT_URI: str = os.getenv("SF_REDIRECT_URI", "http://localhost:8000/auth/callback")
    SF_LOGIN_URL: str = os.getenv("SF_LOGIN_URL", "https://login.salesforce.com")
    SF_USERNAME: str = os.getenv("SF_USERNAME", "")
    SF_PRIVATE_KEY_PATH: str = os.getenv("SF_PRIVATE_KEY_PATH", "certs/server.key")
    
    class Config:
        case_sensitive = True

settings = Settings()

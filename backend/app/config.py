"""Application configuration settings."""

from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Database
    database_url: str = "postgresql://postgres:postgres@localhost:5432/wsb_tracker"
    
    # Reddit API (for live tracking)
    reddit_client_id: str = ""
    reddit_client_secret: str = ""
    reddit_user_agent: str = "WSBTracker/1.0"
    
    # Application settings
    debug: bool = False
    cors_origins: list[str] = ["http://localhost:3000"]
    
    # Recommendation settings
    cooldown_days: int = 30
    
    # Price update settings
    price_update_batch_size: int = 100
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()

"""
MarketLens Backend Configuration
================================
Centralized configuration management using Pydantic settings.
"""

import os
from typing import Optional
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Application
    APP_NAME: str = "MarketLens"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    
    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    
    # Database
    DATABASE_URL: str = "postgresql+asyncpg://Cool:Jayanth@localhost:5432/marketlens"
    SQL_ECHO: bool = False
    
    # Google AI / Gemini
    GOOGLE_API_KEY: Optional[str] = None
    GEMINI_MODEL: str = "gemini-2.0-flash-lite"
    GEMINI_TEMPERATURE: float = 0.1
    GEMINI_TOP_P: float = 0.95
    
    # Market Data
    POLL_INTERVAL_SECONDS: int = 60
    MARKET_DATA_CACHE_TTL: int = 60
    
    # Anomaly Detection
    ZSCORE_THRESHOLD: float = 2.5
    ROLLING_WINDOW_DAYS: int = 30
    
    # CORS
    CORS_ORIGINS: list[str] = ["http://localhost:5173", "http://localhost:3000"]
    
    # Logging
    LOG_LEVEL: str = "INFO"
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


# Export settings instance
settings = get_settings()

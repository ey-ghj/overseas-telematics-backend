"""
Application configuration using Pydantic Settings.
"""
from typing import List, Optional
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Application Configuration
    APP_ENV: str = "development"
    APP_NAME: str = "overseas-telematics-backend"
    APP_PORT: int = 8000
    APP_DEBUG: bool = False
    
    # Database Configuration
    DATABASE_URL: str = "sqlite+aiosqlite:///./telematics.db"
    
    # Harbor Data Source Configuration
    HARBOR_TOKEN: str = ""
    HARBOR_LATEST_JSON_PATH: str = "/data01/data/harbor/latest.json"
    
    # Feature Flags
    ENABLE_MOCK_DATA: bool = False
    ENABLE_DEBUG_API: bool = False
    
    # Logging Configuration
    LOG_LEVEL: str = "INFO"
    LOG_FILE_PATH: str = "./logs/app.log"
    
    # CORS Configuration
    CORS_ALLOWED_ORIGINS: str = "*"
    
    # Cache Configuration
    CACHE_TTL_SECONDS: int = 300
    
    # Alert Configuration
    ALERT_STALE_THRESHOLD_MINUTES: int = 30
    
    # Scheduler Configuration
    SCHEDULER_ENABLED: bool = True
    
    @property
    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.APP_ENV == "production"
    
    @property
    def is_development(self) -> bool:
        """Check if running in development environment."""
        return self.APP_ENV == "development"
    
    @property
    def cors_origins(self) -> List[str]:
        """Parse CORS origins from comma-separated string."""
        if self.CORS_ALLOWED_ORIGINS == "*":
            return ["*"]
        return [origin.strip() for origin in self.CORS_ALLOWED_ORIGINS.split(",")]
    
    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


# Global settings instance
settings = get_settings()

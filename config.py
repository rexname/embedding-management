"""
Configuration management for REST Embedding API
"""

import os
from typing import Optional
try:
    from pydantic_settings import BaseSettings
except ImportError:
    from pydantic import BaseSettings


class Settings(BaseSettings):
    """Application settings"""
    
    # Database settings
    db_host: str = "localhost"
    db_port: int = 5432
    db_user: str = "postgres"
    db_password: str = "password"
    db_name: str = "embeddings_db"
    
    # API settings
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_reload: bool = True
    
    # Embedding provider settings
    embedding_provider: str = "openai"  # openai or ollama
    openai_api_key: Optional[str] = None
    
    # Ollama settings
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "nomic-embed-text"
    
    # Vector settings
    embedding_dimension: int = 1536  # OpenAI ada-002 dimension
    similarity_threshold: float = 0.7
    
    # Logging
    log_level: str = "INFO"
    
    class Config:
        env_file = ".env"
        case_sensitive = False
    
    @property
    def database_url(self) -> str:
        """Get database connection URL"""
        return f"postgresql://{self.db_user}:{self.db_password}@{self.db_host}:{self.db_port}/{self.db_name}"
    
    def validate_settings(self) -> None:
        """Validate settings based on provider"""
        if self.embedding_provider == "openai" and not self.openai_api_key:
            print("⚠️  Warning: OPENAI_API_KEY not set. Using mock provider for development.")
            self.embedding_provider = "mock"
        elif self.embedding_provider == "openai" and self.openai_api_key == "sk-your-actual-openai-api-key-here":
            print("⚠️  Warning: Please set a real OPENAI_API_KEY. Using mock provider for development.")
            self.embedding_provider = "mock"


# Global settings instance
settings = Settings()

# Validate settings on import
settings.validate_settings()

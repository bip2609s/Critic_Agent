from pydantic_settings import BaseSettings
from typing import Optional
import os


class CriticSettings(BaseSettings):
    """
    Настройки Агента Критика.
    """
    
    # LLM Configuration
    LLM_PROVIDER: str = "mock"  # mock, openai, anthropic, etc.
    LLM_MODEL_NAME: str = "gpt-4"
    LLM_TEMPERATURE: float = 0.1
    LLM_MAX_TOKENS: int = 2000
    LLM_API_KEY: Optional[str] = None
    LLM_BASE_URL: Optional[str] = None
    
    # RAG Configuration
    VECTOR_DB_TYPE: str = "chroma"
    VECTOR_DB_PATH: str = "./data/chroma_db"
    VECTOR_DB_URL: str = "http://localhost:6333"
    VECTOR_DB_COLLECTION: str = "math_theorems"
    EMBEDDING_MODEL: str = "paraphrase-multilingual-MiniLM-L12-v2"
    
    # Verification Configuration
    MAX_ITERATIONS: int = 3
    CONFIDENCE_THRESHOLD: float = 0.7
    ENABLE_FORMAL_PROVER: bool = False
    FORMAL_PROVER_TYPE: str = "lean"
    
    # Logging
    LOG_LEVEL: str = "INFO"
    
    class Config:
        env_file = ".env"
        env_prefix = "CRITIC_"


# Глобальный экземпляр настроек
settings = CriticSettings()
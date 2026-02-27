from pydantic import BaseSettings
from typing import Optional
import os


class CriticSettings(BaseSettings):
    """
    Настройки Агента Критика.
    """
    
    LLM_MODEL_NAME: str = "хз что"
    LLM_TEMPERATURE: float = 0.1
    LLM_MAX_TOKENS: int = 2000
    LLM_API_KEY: Optional[str] = None
    
    VECTOR_DB_URL: str = "http://localhost:6333"
    VECTOR_DB_COLLECTION: str = "math_theorems"
    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    
    MAX_ITERATIONS: int = 3
    CONFIDENCE_THRESHOLD: float = 0.7
    ENABLE_FORMAL_PROVER: bool = False
    FORMAL_PROVER_TYPE: str = "lean"
    
    LOG_LEVEL: str = "INFO"
    
    class Config:
        env_file = ".env"
        env_prefix = "CRITIC_"


settings = CriticSettings()
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional

class Settings(BaseSettings):
    # App Settings
    APP_NAME: str = "GICAP Prototype"
    DEBUG_MODE: bool = True
    
    # LLM Settings (Cloud-based for low-end PC)
    LLM_PROVIDER: str = "gemini" # options: "gemini", "openai"
    GEMINI_API_KEY: Optional[str] = None
    OPENAI_API_KEY: Optional[str] = None
    
    # Knowledge Graph Settings (Can use local or Neo4j Aura Cloud)
    NEO4J_URI: str = "bolt://localhost:7687"
    NEO4J_USER: str = "neo4j"
    NEO4J_PASSWORD: str = "password"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

# Instantiate settings to be imported by other modules
settings = Settings()

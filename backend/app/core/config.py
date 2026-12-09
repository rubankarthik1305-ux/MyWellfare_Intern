from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env file."""

    app_name: str = "MyWelfare - AI Job Mentor"
    app_env: str = "development"
    log_level: str = "INFO"

    # Local IBM Granite via Ollama
    ollama_base_url: str = "http://localhost:11434"
    granite_chat_model: str = "granite3.3:2b"
    granite_embed_model: str = "granite-embedding:278m"

    # Local Storage
    database_url: str = "sqlite:///./data/kaamsaathi.db"
    chroma_persist_dir: str = "./data/chroma_db"

    # Server
    backend_host: str = "127.0.0.1"
    backend_port: int = 8000
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()

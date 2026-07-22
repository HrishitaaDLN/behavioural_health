"""Application configuration — keys and connection strings from environment."""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Database
    database_url: str = (
        "postgresql+psycopg2://bh_user:bh_password@localhost:5432/bh_referrals"
    )

    # OpenAI (LLM + embeddings)
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    openai_embedding_model: str = "text-embedding-3-small"

    # ChromaDB
    chroma_persist_dir: str = "./data/chroma"
    chroma_collection_name: str = "treatment_programs"

    # Synthetic client used for referral shortlists (no real PHI)
    default_client_id: str = "client-synth-001"
    default_client_name: str = "Alex Rivera (synthetic)"

    # CORS
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"


@lru_cache
def get_settings() -> Settings:
    return Settings()

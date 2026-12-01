
from functools import lru_cache

from pydantic import SecretStr, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Authentication
    jwt_secret_key: SecretStr
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    # Groq
    groq_api_key: SecretStr
    groq_model: str = "openai/gpt-oss-120b"

    # RAG retrieval
    rag_candidate_k: int = Field(default=20, ge=1, le=100)
    rag_final_k: int = Field(default=5, ge=1, le=20)

    # Leave unset until relevance evaluation is performed.
    rag_min_relevance_score: float | None = None

    # Local reranker
    reranker_model: str = "BAAI/bge-reranker-v2-m3"

    # Context and question limits
    max_question_length: int = 4000
    max_context_characters: int = 16000


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()

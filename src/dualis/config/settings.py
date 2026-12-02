"""Application settings loaded from environment / .env (pydantic-settings)."""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict

from dualis.contracts.common import Locale


class Settings(BaseSettings):
    """Immutable runtime configuration. Secrets come from env, never config files."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    default_locale: Locale = Locale.en
    tenant_id: str = "demo"

    database_url: str = "postgresql+asyncpg://dualis:dualis@localhost:5432/dualis"
    redis_url: str = "redis://localhost:6379/0"
    qdrant_url: str = "http://localhost:6333"
    neo4j_uri: str = "bolt://localhost:7687"
    neo4j_user: str = "neo4j"
    neo4j_password: str = "dualis-neo4j"

    llm_base_url: str = "https://api.openai.com/v1"
    llm_api_key: str = ""
    llm_model: str = "gpt-4o-mini"
    embedding_model: str = "BAAI/bge-m3"
    reranker_model: str = "BAAI/bge-reranker-v2-m3"

    auto_detect_query_locale: bool = False
    enable_web_search: bool = False
    allow_agent_merge: bool = False

    auth_token: str = ""
    admin_token: str = ""
    rate_limit_per_minute: int = 60
    cors_origins: str = "*"
    idempotency_ttl_seconds: int = 3600


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()

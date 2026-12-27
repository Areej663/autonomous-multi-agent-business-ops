import os
from dataclasses import dataclass


@dataclass
class Settings:
    llm_provider: str = os.getenv("LLM_PROVIDER", "gemini").lower()
    llm_api_key: str = os.getenv("LLM_API_KEY", "")
    llm_model: str = os.getenv("LLM_MODEL", "gemini-3.5-flash-lite")
    llm_base_url: str = os.getenv("LLM_BASE_URL", "")
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./dev.db")
    cors_origins: str = os.getenv("CORS_ORIGINS", "http://localhost:5173")

    @property
    def db_kind(self) -> str:
        return "postgresql" if self.database_url.startswith("postgres") else "sqlite (dev fallback)"


def get_settings() -> Settings:
    # Re-read env each call so tests / .env changes are honoured.
    return Settings(
        llm_provider=os.getenv("LLM_PROVIDER", "gemini").lower(),
        llm_api_key=os.getenv("LLM_API_KEY", ""),
        llm_model=os.getenv("LLM_MODEL", "gemini-3.5-flash-lite"),
        llm_base_url=os.getenv("LLM_BASE_URL", ""),
        database_url=os.getenv("DATABASE_URL", "sqlite:///./dev.db"),
        cors_origins=os.getenv("CORS_ORIGINS", "http://localhost:5173"),
    )


from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    github_owner: str
    github_repo: str
    github_token: str = ""

    postgres_host: str = "localhost"
    postgres_port: int = 5545
    postgres_db: str
    postgres_user: str
    postgres_password: str

    initial_lookback_days: int = 90
    
    # Knowledge base settings
    qdrant_url: str = "http://localhost:6335"
    qdrant_collection: str = "github_kpi_knowledge"

    embedding_model: str = "BAAI/bge-small-en-v1.5"
    embedding_dimension: int = 384
    knowledge_top_k: int = 3
    
    # LLM settings
    llm_provider: str = "groq"

    groq_api_key: str = ""
    groq_model: str = "openai/gpt-oss-20b"

    google_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"

    # Read-only database settings
    postgres_readonly_user: str = "capstone_reader"
    postgres_readonly_password: str

    # SQL tool settings
    sql_max_rows: int = 100
    sql_timeout_ms: int = 10000
    
    # Backend settings
    backend_host: str = "127.0.0.1"
    backend_port: int = 8000
    backend_url: str = "http://127.0.0.1:8000"

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def github_api_url(self) -> str:
        return (
            f"https://api.github.com/repos/"
            f"{self.github_owner}/{self.github_repo}/issues"
        )

    @property
    def source_name(self) -> str:
        return f"github/{self.github_owner}/{self.github_repo}"

    @property
    def landing_dir(self) -> Path:
        return BASE_DIR / "data" / "landing" / "github" / "issues"


settings = Settings()

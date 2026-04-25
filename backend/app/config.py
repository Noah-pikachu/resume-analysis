from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/ (contains app/ package) — works locally and in Docker (WORKDIR /app)
_BACKEND_ROOT = Path(__file__).resolve().parent.parent


def _env_files() -> tuple[str, ...]:
    """Load <repo>/.env then <backend>/.env (later overrides). Always use absolute paths.
    Pydantic skips missing files; a relative `.env` fallback breaks when CWD is not the repo.
    """
    backend = Path(__file__).resolve().parent.parent
    repo = backend.parent
    return (str(repo / ".env"), str(backend / ".env"))


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=_env_files(),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = "mysql+pymysql://root:password@db:3306/resume_ai"
    jwt_secret: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24 * 7
    # Default: <backend>/uploads (e.g. hr-hire/backend/uploads). Set UPLOAD_DIR to override.
    upload_dir: str = Field(default_factory=lambda: str(_BACKEND_ROOT / "uploads"))
    max_upload_bytes: int = 15 * 1024 * 1024
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3-flash-preview"
    # Browsers treat localhost vs 127.0.0.1 as different origins; list both.
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    # DSEA credit report (used during analysis if candidate has IC; optional)
    dsea_credit_enabled: bool = True
    dsea_credit_report_url: str = ""
    dsea_platform: str = ""
    dsea_request_timeout: float = 20.0
    # Full "Basic <base64>" or raw base64; sent as Authorization on DSEA requests.
    dsea_authorization: str = ""


def env_file_paths() -> tuple[str, ...]:
    """Paths used for Settings (for debugging)."""
    return _env_files()


def get_settings() -> Settings:
    """Not cached: each call re-reads env + .env so a running server picks up fixes after .env changes without guessing."""
    return Settings()

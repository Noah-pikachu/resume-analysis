import time
from contextlib import asynccontextmanager
from pathlib import Path

from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import OperationalError

from app.config import get_settings
from app.routers import analysis, auth, integration, jobs, resumes

def _run_migrations() -> None:
    s = get_settings()
    root = Path(__file__).resolve().parent.parent
    cfg = Config(str(root / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", s.database_url)
    command.upgrade(cfg, "head")


@asynccontextmanager
async def lifespan(_: FastAPI):
    for attempt in range(30):
        try:
            _run_migrations()
            break
        except OperationalError:
            if attempt == 29:
                raise
            time.sleep(2.0)
    yield


def create_app() -> FastAPI:
    s = get_settings()
    origins = [o.strip() for o in s.cors_origins.split(",") if o.strip()]
    if not origins:
        origins = [
            "http://localhost:3000",
            "http://127.0.0.1:3000",
        ]

    app = FastAPI(title="HR Hire API", version="0.1.0", lifespan=lifespan)
    # JWT in Authorization does not need cookies; credentials=False avoids invalid
    # "wildcard origin + Access-Control-Allow-Credentials" in browsers (Failed to fetch).
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
    app.include_router(resumes.router, prefix="/api/resumes", tags=["resumes"])
    app.include_router(jobs.router, prefix="/api/jobs", tags=["jobs"])
    app.include_router(analysis.router, prefix="/api/analysis", tags=["analysis"])
    app.include_router(
        integration.router, prefix="/api/integration", tags=["integration"]
    )

    @app.get("/api/health")
    def health() -> dict:
        return {"status": "ok"}

    @app.get("/api/health/config")
    def health_config() -> dict:
        """Check what this process actually loaded (key present or not, no secret values)."""
        from app.config import env_file_paths

        s = get_settings()
        k = (s.gemini_api_key or "").strip()
        return {
            "status": "ok",
            "gemini_configured": bool(k),
            "gemini_model": s.gemini_model,
            "env_file_paths": list(env_file_paths()),
        }

    return app


app = create_app()

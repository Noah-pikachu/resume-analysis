from __future__ import annotations

import os
import sys
from alembic import context
from sqlalchemy import create_engine, pool

# backend/ on sys.path
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from app.config import get_settings  # noqa: E402
from app.database import Base  # noqa: E402

# Import all models for metadata
from app.models import Analysis, Candidate, JobPosition, UploadBatch, User  # noqa: F401, E402

config = context.config

target_metadata = Base.metadata


def get_database_url() -> str:
    url = os.environ.get("DATABASE_URL", "").strip()
    if url:
        return url
    if os.environ.get("ALEMBIC_DATABASE_URL", "").strip():
        return os.environ["ALEMBIC_DATABASE_URL"].strip()
    return get_settings().database_url


def run_migrations_offline() -> None:
    url = get_database_url()
    config.set_main_option("sqlalchemy.url", url)
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = create_engine(
        get_database_url(),
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()

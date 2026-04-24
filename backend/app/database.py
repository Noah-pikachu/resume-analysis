from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, DeclarativeBase, sessionmaker

from app.config import get_settings


class Base(DeclarativeBase):
    pass


def _build_engine():
    s = get_settings()
    return create_engine(
        s.database_url,
        pool_pre_ping=True,
        pool_recycle=3600,
    )


engine = _build_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

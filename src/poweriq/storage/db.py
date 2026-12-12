"""Database engine/session helpers (PostgreSQL)."""

from __future__ import annotations

import os

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker


def get_database_url() -> str:
    url = os.getenv("DATABASE_URL")
    if not url:
        raise RuntimeError(
            "DATABASE_URL is not set. Set it to a PostgreSQL URL, e.g. "
            "postgresql+psycopg://user:password@localhost:5432/telangana_poweriq"
        )
    return url


def get_engine(echo: bool = False):
    return create_engine(get_database_url(), echo=echo, pool_pre_ping=True)


SessionLocal = sessionmaker(autocommit=False, autoflush=False)

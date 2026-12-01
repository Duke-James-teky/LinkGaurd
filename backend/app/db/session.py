"""Database engine and session factory."""
from __future__ import annotations

from collections.abc import Iterator

from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import settings

_connect_args: dict = {}
_engine_kwargs: dict = {"pool_pre_ping": True, "future": True}

if settings.database_url.startswith("sqlite"):
    _connect_args["check_same_thread"] = False
    if ":memory:" in settings.database_url:
        _engine_kwargs["poolclass"] = StaticPool
else:
    # Hosted Postgres behind a pooler (Supabase/Supavisor, PgBouncer) closes idle
    # sessions without warning. Recycle before that happens and use TCP keepalives
    # so a silently dropped socket is detected instead of erroring mid-query.
    _engine_kwargs["pool_recycle"] = 300
    _connect_args.update(
        {"keepalives": 1, "keepalives_idle": 30, "keepalives_interval": 10, "keepalives_count": 5}
    )
    # Supabase's session pooler allows only 15 clients for the whole project
    # (error EMAXCONNSESSION), so a single process must not claim the entire
    # budget: the defaults (5 pooled + 10 overflow) would exhaust it alone.
    _engine_kwargs["pool_size"] = 3
    _engine_kwargs["max_overflow"] = 2
    _engine_kwargs["pool_timeout"] = 30

engine = create_engine(
    settings.database_url,
    echo=settings.db_echo,
    connect_args=_connect_args,
    **_engine_kwargs,
)

if settings.database_url.startswith("sqlite"):

    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, _record):  # pragma: no cover - driver hook
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

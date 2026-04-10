from collections.abc import Generator

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings


class Base(DeclarativeBase):
    pass


def _engine_kwargs() -> dict[str, object]:
    kwargs: dict[str, object] = {"future": True}
    if settings.resolved_database_url.startswith("sqlite"):
        kwargs["connect_args"] = {
            "check_same_thread": False,
            "timeout": 30,
        }
    return kwargs


engine = create_engine(settings.resolved_database_url, **_engine_kwargs())
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


def get_db() -> Generator[Session, None, None]:
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def init_db() -> None:
    from app.models import audit, incident, knowledge, observability, support, ticket  # noqa: F401

    _configure_sqlite_runtime()
    Base.metadata.create_all(bind=engine)
    _ensure_observability_columns()


def _configure_sqlite_runtime() -> None:
    if not settings.resolved_database_url.startswith("sqlite"):
        return
    with engine.begin() as connection:
        connection.execute(text("PRAGMA journal_mode=WAL"))
        connection.execute(text("PRAGMA busy_timeout = 30000"))


def _ensure_observability_columns() -> None:
    inspector = inspect(engine)
    try:
        columns = {column["name"] for column in inspector.get_columns("incident_observability_runs")}
    except Exception:
        return

    statements: list[str] = []
    if "ticket_title" not in columns:
        statements.append("ALTER TABLE incident_observability_runs ADD COLUMN ticket_title VARCHAR(255)")
    if "issue_summary" not in columns:
        statements.append("ALTER TABLE incident_observability_runs ADD COLUMN issue_summary VARCHAR(255)")

    if not statements:
        return

    with engine.begin() as connection:
        for statement in statements:
            connection.execute(text(statement))

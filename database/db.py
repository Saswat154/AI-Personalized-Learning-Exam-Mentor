"""
Database engine and session management using SQLAlchemy.
"""
from contextlib import contextmanager
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, declarative_base
from config.settings import settings

Base = declarative_base()

_engine = None
_SessionLocal = None


def get_engine(database_url: str | None = None):
    """Create or return the SQLAlchemy engine."""
    global _engine
    url = database_url or settings.DATABASE_URL
    if _engine is None or (database_url and str(_engine.url) != database_url):
        connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
        _engine = create_engine(url, connect_args=connect_args, echo=False)
        if url.startswith("sqlite"):
            @event.listens_for(_engine, "connect")
            def _set_sqlite_pragma(dbapi_connection, connection_record):
                cursor = dbapi_connection.cursor()
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.close()
    return _engine


def get_session_factory(database_url: str | None = None):
    """Return a configured sessionmaker."""
    global _SessionLocal
    engine = get_engine(database_url)
    if _SessionLocal is None or database_url:
        _SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    return _SessionLocal


def init_db(database_url: str | None = None) -> None:
    """Initialize all database tables."""
    import database.models  # noqa: F401
    engine = get_engine(database_url)
    Base.metadata.create_all(bind=engine)


@contextmanager
def get_db_session(database_url: str | None = None):
    """Provide a transactional scope around a series of operations."""
    SessionLocal = get_session_factory(database_url)
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()

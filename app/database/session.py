"""
Database session helpers and context management.

Provides convenient session access for repositories and services.
"""

from contextlib import contextmanager
from typing import Generator

from sqlalchemy.orm import Session

from app.database.connection import get_db_manager


def get_session() -> Session:
    """Create and return a new database session."""
    return get_db_manager().create_session()


@contextmanager
def session_scope() -> Generator[Session, None, None]:
    """
    Provide a transactional scope around a series of operations.

    Commits on success, rolls back on exception, and always closes the session.

    Usage:
        with session_scope() as session:
            session.add(entity)
    """
    session = get_session()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()

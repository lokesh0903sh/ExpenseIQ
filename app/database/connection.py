"""
SQLite database connection and lifecycle management.

Provides a singleton DatabaseManager that handles engine creation,
schema initialization, and session factory setup.
"""

from typing import Optional

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker, Session

from app.database.base import Base
from app.database.config import DatabaseConfig


class DatabaseManager:
    """
    Manages the SQLAlchemy engine and session factory.

    Follows the singleton pattern via get_db_manager() to ensure a single
    database connection pool throughout the application lifecycle.
    """

    def __init__(self, config: Optional[DatabaseConfig] = None) -> None:
        self._config = config or DatabaseConfig.from_env()
        self._engine: Optional[Engine] = None
        self._session_factory: Optional[sessionmaker[Session]] = None

    @property
    def engine(self) -> Engine:
        """Lazy-initialize and return the SQLAlchemy engine."""
        if self._engine is None:
            self._engine = create_engine(
                self._config.database_url,
                echo=self._config.echo,
                future=True,
            )
            self._enable_sqlite_foreign_keys(self._engine)
        return self._engine

    @property
    def session_factory(self) -> sessionmaker[Session]:
        """Return the session factory, creating it on first access."""
        if self._session_factory is None:
            self._session_factory = sessionmaker(
                bind=self.engine,
                autocommit=False,
                autoflush=False,
                expire_on_commit=False,
            )
        return self._session_factory

    def create_session(self) -> Session:
        """Create and return a new database session."""
        return self.session_factory()

    def init_db(self) -> None:
        """
        Create all database tables defined by ORM models.

        Must be called after all models are imported so metadata is populated.
        """
        # Import models to register them with Base.metadata
        import app.models  # noqa: F401

        Base.metadata.create_all(bind=self.engine)

    def dispose(self) -> None:
        """Dispose of the engine and release all connections."""
        if self._engine is not None:
            self._engine.dispose()
            self._engine = None
            self._session_factory = None

    @staticmethod
    def _enable_sqlite_foreign_keys(engine: Engine) -> None:
        """Enable foreign key constraints for SQLite connections."""

        @event.listens_for(engine, "connect")
        def set_sqlite_pragma(dbapi_connection, connection_record) -> None:
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()


# Module-level singleton instance
_db_manager: Optional[DatabaseManager] = None


def get_db_manager() -> DatabaseManager:
    """Return the global DatabaseManager singleton."""
    global _db_manager
    if _db_manager is None:
        _db_manager = DatabaseManager()
    return _db_manager


def reset_db_manager_for_testing() -> None:
    """Reset the database manager singleton (for unit tests)."""
    global _db_manager
    if _db_manager is not None:
        _db_manager.dispose()
    _db_manager = None

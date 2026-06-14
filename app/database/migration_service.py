"""
Database migration service using Alembic.

Manages schema versioning and upgrades for production deployments.
"""

import logging
from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import inspect

from app.config.app_config import get_app_config
from app.database.connection import get_db_manager
from app.services.exceptions import MigrationError
from app.utils.paths import get_project_root

logger = logging.getLogger(__name__)


class MigrationService:
    """
    Runs Alembic migrations with fallback to create_all for legacy databases.

    On first run against an existing create_all database, stamps the current
    revision without re-creating tables.
    """

    def __init__(self, alembic_ini: Path | None = None) -> None:
        self._ini_path = alembic_ini or (get_project_root() / "alembic.ini")

    def run_migrations(self) -> None:
        """Apply pending database migrations up to head."""
        if not self._ini_path.exists():
            logger.warning("alembic.ini not found — falling back to create_all.")
            get_db_manager().init_db()
            return

        try:
            cfg = self._build_config()

            if self._needs_stamp(cfg):
                logger.info("Existing database detected — stamping Alembic revision.")
                command.stamp(cfg, "head")
                return

            command.upgrade(cfg, "head")
            logger.info("Database migrations applied successfully.")
        except Exception as exc:
            logger.exception("Migration failed, falling back to create_all.")
            try:
                get_db_manager().init_db()
            except Exception as fallback_exc:
                raise MigrationError(
                    f"Migration and fallback both failed: {exc}"
                ) from fallback_exc

    def get_current_revision(self) -> str | None:
        """Return the current Alembic revision ID, or None."""
        try:
            cfg = self._build_config()
            script = ScriptDirectory.from_config(cfg)
            with get_db_manager().engine.connect() as conn:
                context = MigrationContext.configure(conn)
                return context.get_current_revision() or None
        except Exception:
            return None

    def _build_config(self) -> Config:
        cfg = Config(str(self._ini_path))
        cfg.set_main_option("script_location", str(get_project_root() / "alembic"))
        cfg.set_main_option("sqlalchemy.url", get_app_config().database_url)
        return cfg

    def _needs_stamp(self, cfg: Config) -> bool:
        """
        Detect legacy databases created via create_all without alembic_version.

        Returns True when tables exist but no migration revision is recorded.
        """
        engine = get_db_manager().engine
        inspector = inspect(engine)
        tables = set(inspector.get_table_names())

        if "alembic_version" in tables:
            return False

        app_tables = tables - {"alembic_version", "sqlite_sequence"}
        return len(app_tables) > 0

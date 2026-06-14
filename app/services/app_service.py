"""
Application service for startup and lifecycle operations.

Coordinates database migrations, initialization, and default data seeding.
"""

import logging

from app.database.connection import get_db_manager
from app.database.migration_service import MigrationService
from app.database.session import session_scope
from app.models.category import Category, CategoryType
from app.repositories.base_repository import BaseRepository

logger = logging.getLogger(__name__)


DEFAULT_CATEGORIES = [
    ("Salary", CategoryType.INCOME),
    ("Freelancing", CategoryType.INCOME),
    ("Investment", CategoryType.INCOME),
    ("Bonus", CategoryType.INCOME),
    ("Food", CategoryType.EXPENSE),
    ("Travel", CategoryType.EXPENSE),
    ("Rent", CategoryType.EXPENSE),
    ("Utilities", CategoryType.EXPENSE),
    ("Medical", CategoryType.EXPENSE),
    ("Entertainment", CategoryType.EXPENSE),
    ("Shopping", CategoryType.EXPENSE),
]


class AppService:
    """
    Top-level application service.

    Handles database migrations, schema initialization, and seeding.
    """

    def __init__(self, migration_service: MigrationService | None = None) -> None:
        self._migrations = migration_service or MigrationService()

    def initialize_database(self) -> None:
        """Run migrations and seed default categories if needed."""
        logger.info("Initializing database...")
        self._migrations.run_migrations()
        self._seed_default_categories()
        logger.info("Database initialized successfully.")

    def _seed_default_categories(self) -> None:
        """Insert default categories when the categories table is empty."""
        with session_scope() as session:
            repo = BaseRepository(session, Category)
            if repo.get_all():
                return

            for name, category_type in DEFAULT_CATEGORIES:
                repo.add(Category(name=name, type=category_type))

            logger.info("Seeded %d default categories.", len(DEFAULT_CATEGORIES))

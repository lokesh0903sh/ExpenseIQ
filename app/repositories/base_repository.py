"""
Generic base repository for CRUD operations.

Provides reusable data access methods that concrete repositories can extend.
"""

from typing import Generic, TypeVar, Type, Optional, List

from sqlalchemy.orm import Session

from app.database.base import Base

T = TypeVar("T", bound=Base)


class BaseRepository(Generic[T]):
    """
    Abstract base repository implementing common CRUD operations.

    Type Parameters:
        T: SQLAlchemy model class bound to Base.
    """

    def __init__(self, session: Session, model: Type[T]) -> None:
        self._session = session
        self._model = model

    def get_by_id(self, entity_id: int) -> Optional[T]:
        """Retrieve a single entity by primary key."""
        return self._session.get(self._model, entity_id)

    def get_all(self) -> List[T]:
        """Retrieve all entities of this model type."""
        return list(self._session.query(self._model).all())

    def add(self, entity: T) -> T:
        """Persist a new entity and return it with generated fields populated."""
        self._session.add(entity)
        self._session.flush()
        return entity

    def update(self, entity: T) -> T:
        """Merge changes for an existing entity."""
        merged = self._session.merge(entity)
        self._session.flush()
        return merged

    def delete(self, entity: T) -> None:
        """Remove an entity from the database."""
        self._session.delete(entity)
        self._session.flush()

    def delete_by_id(self, entity_id: int) -> bool:
        """Delete an entity by ID. Returns True if found and deleted."""
        entity = self.get_by_id(entity_id)
        if entity is None:
            return False
        self.delete(entity)
        return True

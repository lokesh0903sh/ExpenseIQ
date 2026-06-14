"""
Category ORM model.

Represents income and expense categories for transaction classification.
"""

from sqlalchemy import String, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
import enum

from app.database.base import Base, TimestampMixin


class CategoryType(enum.Enum):
    """Enumeration of category types."""

    INCOME = "income"
    EXPENSE = "expense"


class Category(Base, TimestampMixin):
    """Represents a transaction category (income or expense)."""

    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    type: Mapped[CategoryType] = mapped_column(
        SQLEnum(CategoryType), nullable=False
    )

    transactions: Mapped[list["Transaction"]] = relationship(
        "Transaction", back_populates="category"
    )
    budgets: Mapped[list["Budget"]] = relationship(
        "Budget", back_populates="category"
    )

    def __repr__(self) -> str:
        return f"<Category(id={self.id}, name='{self.name}', type={self.type.value})>"

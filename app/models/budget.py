"""
Budget ORM model.

Tracks monthly spending limits per category.
"""

from decimal import Decimal

from sqlalchemy import ForeignKey, Numeric, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class Budget(Base):
    """Represents a monthly budget limit for a category."""

    __tablename__ = "budgets"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    category_id: Mapped[int] = mapped_column(
        ForeignKey("categories.id"), nullable=False
    )
    limit_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    month: Mapped[int] = mapped_column(Integer, nullable=False)
    year: Mapped[int] = mapped_column(Integer, nullable=False)

    category: Mapped["Category"] = relationship(
        "Category", back_populates="budgets"
    )

    @property
    def amount(self) -> Decimal:
        """Alias for limit_amount (API-friendly name)."""
        return self.limit_amount

    @amount.setter
    def amount(self, value: Decimal) -> None:
        self.limit_amount = value

    def __repr__(self) -> str:
        return (
            f"<Budget(id={self.id}, category_id={self.category_id}, "
            f"limit={self.limit_amount}, {self.month}/{self.year})>"
        )

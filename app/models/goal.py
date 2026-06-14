"""
Savings Goal ORM model.

Tracks user-defined savings targets and progress toward completion.
"""

from datetime import date
from decimal import Decimal

from sqlalchemy import String, Numeric, Date
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class Goal(Base):
    """Represents a savings goal with target amount and deadline."""

    __tablename__ = "goals"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    target_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    current_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), default=Decimal("0.00"), nullable=False
    )
    target_date: Mapped[date] = mapped_column(Date, nullable=False)

    @property
    def progress_percentage(self) -> float:
        """Calculate goal completion as a percentage (0–100)."""
        if self.target_amount <= 0:
            return 0.0
        return min(
            100.0,
            float(self.current_amount / self.target_amount) * 100,
        )

    def __repr__(self) -> str:
        return f"<Goal(id={self.id}, name='{self.name}', progress={self.progress_percentage:.1f}%)>"

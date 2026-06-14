"""
Transaction ORM model.

Stores individual income and expense records linked to users and categories.
"""

import enum
from datetime import date
from decimal import Decimal

from sqlalchemy import String, Enum as SQLEnum, ForeignKey, Numeric, Date
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin


class TransactionType(enum.Enum):
    """Enumeration of transaction types."""

    INCOME = "income"
    EXPENSE = "expense"


class PaymentMethod(enum.Enum):
    """Enumeration of supported payment methods."""

    CASH = "cash"
    CARD = "card"
    UPI = "upi"
    BANK_TRANSFER = "bank_transfer"
    OTHER = "other"


class Transaction(Base, TimestampMixin):
    """Represents a financial transaction (income or expense)."""

    __tablename__ = "transactions"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    category_id: Mapped[int] = mapped_column(
        ForeignKey("categories.id"), nullable=False
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"), nullable=False
    )
    description: Mapped[str] = mapped_column(String(500), default="", nullable=False)
    transaction_type: Mapped[TransactionType] = mapped_column(
        SQLEnum(TransactionType), nullable=False
    )
    transaction_date: Mapped[date] = mapped_column(Date, nullable=False)
    payment_method: Mapped[PaymentMethod] = mapped_column(
        SQLEnum(PaymentMethod), default=PaymentMethod.CASH, nullable=False
    )

    category: Mapped["Category"] = relationship(
        "Category", back_populates="transactions"
    )
    user: Mapped["User"] = relationship(
        "User", back_populates="transactions"
    )

    def __repr__(self) -> str:
        return (
            f"<Transaction(id={self.id}, type={self.transaction_type.value}, "
            f"amount={self.amount})>"
        )

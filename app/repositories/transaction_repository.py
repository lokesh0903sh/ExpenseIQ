"""
Transaction repository for financial data queries.

Provides CRUD, search, filtering, and aggregate queries for transactions.
"""

from calendar import monthrange
from datetime import date
from decimal import Decimal
from typing import Optional, List

from sqlalchemy import func, or_
from sqlalchemy.orm import Session, joinedload

from app.models.transaction import Transaction, TransactionType, PaymentMethod
from app.models.category import Category
from app.repositories.base_repository import BaseRepository


class TransactionRepository(BaseRepository[Transaction]):
    """Repository for Transaction entity, search, and aggregate queries."""

    def __init__(self, session: Session) -> None:
        super().__init__(session, Transaction)

    def get_for_user(self, user_id: int, transaction_id: int) -> Optional[Transaction]:
        """Retrieve a transaction belonging to a specific user."""
        return (
            self._session.query(Transaction)
            .options(joinedload(Transaction.category))
            .filter(
                Transaction.id == transaction_id,
                Transaction.user_id == user_id,
            )
            .first()
        )

    def search(
        self,
        user_id: int,
        *,
        query_text: str = "",
        category_id: Optional[int] = None,
        transaction_type: Optional[TransactionType] = None,
        date_from: Optional[date] = None,
        date_to: Optional[date] = None,
    ) -> List[Transaction]:
        """
        Search and filter transactions for a user.

        Supports text search on description/category name, category filter,
        type filter, and date range filter.
        """
        q = (
            self._session.query(Transaction)
            .options(joinedload(Transaction.category))
            .join(Category)
            .filter(Transaction.user_id == user_id)
        )

        if query_text.strip():
            pattern = f"%{query_text.strip().lower()}%"
            q = q.filter(
                or_(
                    func.lower(Transaction.description).like(pattern),
                    func.lower(Category.name).like(pattern),
                )
            )

        if category_id is not None:
            q = q.filter(Transaction.category_id == category_id)

        if transaction_type is not None:
            q = q.filter(Transaction.transaction_type == transaction_type)

        if date_from is not None:
            q = q.filter(Transaction.transaction_date >= date_from)

        if date_to is not None:
            q = q.filter(Transaction.transaction_date <= date_to)

        return list(
            q.order_by(Transaction.transaction_date.desc(), Transaction.id.desc()).all()
        )

    def create(
        self,
        user_id: int,
        amount: Decimal,
        category_id: int,
        description: str,
        transaction_type: TransactionType,
        transaction_date: date,
        payment_method: PaymentMethod = PaymentMethod.CASH,
    ) -> Transaction:
        """Create and persist a new transaction."""
        transaction = Transaction(
            user_id=user_id,
            amount=amount,
            category_id=category_id,
            description=description,
            transaction_type=transaction_type,
            transaction_date=transaction_date,
            payment_method=payment_method,
        )
        return self.add(transaction)

    def get_total_by_type(
        self,
        user_id: int,
        transaction_type: TransactionType,
        *,
        month: Optional[int] = None,
        year: Optional[int] = None,
    ) -> Decimal:
        """
        Sum transaction amounts for a user by type.

        Optionally filters to a specific month/year when provided.
        """
        query = (
            self._session.query(func.coalesce(func.sum(Transaction.amount), 0))
            .filter(
                Transaction.user_id == user_id,
                Transaction.transaction_type == transaction_type,
            )
        )

        if month is not None and year is not None:
            start, end = self._month_date_range(year, month)
            query = query.filter(
                Transaction.transaction_date >= start,
                Transaction.transaction_date <= end,
            )

        result = query.scalar()
        return Decimal(str(result))

    def get_category_expense(
        self,
        user_id: int,
        category_id: int,
        month: int,
        year: int,
    ) -> Decimal:
        """Sum expense transactions for a category in a given month."""
        start, end = self._month_date_range(year, month)
        result = (
            self._session.query(func.coalesce(func.sum(Transaction.amount), 0))
            .filter(
                Transaction.user_id == user_id,
                Transaction.category_id == category_id,
                Transaction.transaction_type == TransactionType.EXPENSE,
                Transaction.transaction_date >= start,
                Transaction.transaction_date <= end,
            )
            .scalar()
        )
        return Decimal(str(result))

    def get_total_balance(self, user_id: int) -> Decimal:
        """Calculate net balance as total income minus total expenses."""
        income = self.get_total_by_type(user_id, TransactionType.INCOME)
        expense = self.get_total_by_type(user_id, TransactionType.EXPENSE)
        return income - expense

    @staticmethod
    def _month_date_range(year: int, month: int) -> tuple[date, date]:
        """Return the first and last date of a given month."""
        last_day = monthrange(year, month)[1]
        return date(year, month, 1), date(year, month, last_day)

"""
Transaction management service.

Handles validation and business logic for transaction CRUD operations.
"""

import logging
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Optional, List

from app.database.session import session_scope
from app.models.category import CategoryType
from app.models.transaction import TransactionType, PaymentMethod
from app.repositories.transaction_repository import TransactionRepository
from app.repositories.category_repository import CategoryRepository
from app.services.exceptions import (
    ValidationError,
    TransactionNotFoundError,
    CategoryNotFoundError,
)

logger = logging.getLogger(__name__)


@dataclass
class TransactionData:
    """Lightweight transaction representation for the UI layer."""

    id: int
    amount: Decimal
    category_id: int
    category_name: str
    description: str
    transaction_type: TransactionType
    transaction_date: date
    created_at: datetime

    @property
    def type_label(self) -> str:
        """Return human-readable transaction type."""
        return "Income" if self.transaction_type == TransactionType.INCOME else "Expense"

    @property
    def date_display(self) -> str:
        """Return formatted transaction date."""
        return self.transaction_date.strftime("%d %b %Y")

    @property
    def amount_display(self) -> str:
        """Return formatted amount with currency symbol."""
        from app.utils.formatters import format_currency
        return format_currency(self.amount)


class TransactionService:
    """
    Business logic for transaction management.

    Coordinates validation, category checks, and repository access.
    """

    def search(
        self,
        user_id: int,
        *,
        query: str = "",
        category_id: Optional[int] = None,
        transaction_type: Optional[TransactionType] = None,
        date_from: Optional[date] = None,
        date_to: Optional[date] = None,
    ) -> List[TransactionData]:
        """Search and filter transactions for a user."""
        with session_scope() as session:
            repo = TransactionRepository(session)
            transactions = repo.search(
                user_id,
                query_text=query,
                category_id=category_id,
                transaction_type=transaction_type,
                date_from=date_from,
                date_to=date_to,
            )
            return [self._to_data(tx) for tx in transactions]

    def get_by_id(self, user_id: int, transaction_id: int) -> TransactionData:
        """Retrieve a single transaction for a user."""
        with session_scope() as session:
            repo = TransactionRepository(session)
            transaction = repo.get_for_user(user_id, transaction_id)
            if transaction is None:
                raise TransactionNotFoundError(
                    f"Transaction with ID {transaction_id} not found."
                )
            return self._to_data(transaction)

    def create(
        self,
        user_id: int,
        amount: str,
        category_id: int,
        description: str,
        transaction_type: TransactionType,
        transaction_date: date,
    ) -> TransactionData:
        """
        Create a new transaction.

        Raises:
            ValidationError: If input fields are invalid.
            CategoryNotFoundError: If category does not exist or type mismatches.
        """
        parsed_amount = self._validate_fields(
            amount, category_id, description, transaction_type, transaction_date
        )

        with session_scope() as session:
            cat_repo = CategoryRepository(session)
            category = cat_repo.get_by_id(category_id)
            if category is None:
                raise CategoryNotFoundError("Selected category does not exist.")
            self._validate_category_type(category.type, transaction_type)

            tx_repo = TransactionRepository(session)
            transaction = tx_repo.create(
                user_id=user_id,
                amount=parsed_amount,
                category_id=category_id,
                description=description.strip(),
                transaction_type=transaction_type,
                transaction_date=transaction_date,
            )
            # Reload with category relationship
            transaction = tx_repo.get_for_user(user_id, transaction.id)

        logger.info(
            "Transaction created: id=%d user=%d amount=%s",
            transaction.id, user_id, parsed_amount,
        )
        return self._to_data(transaction)

    def update(
        self,
        user_id: int,
        transaction_id: int,
        amount: str,
        category_id: int,
        description: str,
        transaction_type: TransactionType,
        transaction_date: date,
    ) -> TransactionData:
        """
        Update an existing transaction.

        Raises:
            ValidationError: If input fields are invalid.
            TransactionNotFoundError: If transaction does not exist.
            CategoryNotFoundError: If category does not exist or type mismatches.
        """
        parsed_amount = self._validate_fields(
            amount, category_id, description, transaction_type, transaction_date
        )

        with session_scope() as session:
            tx_repo = TransactionRepository(session)
            transaction = tx_repo.get_for_user(user_id, transaction_id)
            if transaction is None:
                raise TransactionNotFoundError(
                    f"Transaction with ID {transaction_id} not found."
                )

            cat_repo = CategoryRepository(session)
            category = cat_repo.get_by_id(category_id)
            if category is None:
                raise CategoryNotFoundError("Selected category does not exist.")
            self._validate_category_type(category.type, transaction_type)

            transaction.amount = parsed_amount
            transaction.category_id = category_id
            transaction.description = description.strip()
            transaction.transaction_type = transaction_type
            transaction.transaction_date = transaction_date
            tx_repo.update(transaction)
            transaction = tx_repo.get_for_user(user_id, transaction_id)

        logger.info("Transaction updated: id=%d", transaction_id)
        return self._to_data(transaction)

    def delete(self, user_id: int, transaction_id: int) -> str:
        """
        Delete a transaction.

        Returns:
            Success message string.

        Raises:
            TransactionNotFoundError: If transaction does not exist.
        """
        with session_scope() as session:
            tx_repo = TransactionRepository(session)
            transaction = tx_repo.get_for_user(user_id, transaction_id)
            if transaction is None:
                raise TransactionNotFoundError(
                    f"Transaction with ID {transaction_id} not found."
                )
            desc = transaction.description or transaction.category.name
            tx_repo.delete(transaction)

        logger.info("Transaction deleted: id=%d user=%d", transaction_id, user_id)
        return f"Transaction '{desc}' deleted successfully."

    def _validate_fields(
        self,
        amount: str,
        category_id: int,
        description: str,
        transaction_type: TransactionType,
        transaction_date: date,
    ) -> Decimal:
        """Validate all transaction fields and return parsed amount."""
        errors: dict[str, str] = {}

        parsed_amount = self._parse_amount(amount, errors)
        if not category_id:
            errors["category"] = "Please select a category."
        if len(description.strip()) > 500:
            errors["description"] = "Description must not exceed 500 characters."
        if transaction_date is None:
            errors["transaction_date"] = "Please select a valid date."

        if errors:
            raise ValidationError("Please fix the errors below.", errors)

        return parsed_amount

    @staticmethod
    def _parse_amount(amount: str, errors: dict[str, str]) -> Decimal:
        """Parse and validate the amount field."""
        amount = amount.strip()
        if not amount:
            errors["amount"] = "Amount is required."
            return Decimal("0")

        try:
            value = Decimal(amount)
        except (InvalidOperation, ValueError):
            errors["amount"] = "Please enter a valid numeric amount."
            return Decimal("0")

        if value <= 0:
            errors["amount"] = "Amount must be greater than zero."

        if value > Decimal("9999999999.99"):
            errors["amount"] = "Amount exceeds the maximum allowed value."

        return value.quantize(Decimal("0.01"))

    @staticmethod
    def _validate_category_type(
        category_type: CategoryType,
        transaction_type: TransactionType,
    ) -> None:
        """Ensure category type matches the transaction type."""
        expected = (
            CategoryType.INCOME
            if transaction_type == TransactionType.INCOME
            else CategoryType.EXPENSE
        )
        if category_type != expected:
            raise ValidationError(
                f"Category type must match transaction type ({transaction_type.value}).",
                {"category": "Category type does not match transaction type."},
            )

    @staticmethod
    def _to_data(transaction) -> TransactionData:
        """Convert ORM Transaction to TransactionData DTO."""
        return TransactionData(
            id=transaction.id,
            amount=transaction.amount,
            category_id=transaction.category_id,
            category_name=transaction.category.name if transaction.category else "—",
            description=transaction.description,
            transaction_type=transaction.transaction_type,
            transaction_date=transaction.transaction_date,
            created_at=transaction.created_at,
        )

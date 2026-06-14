"""
Formatting utilities for currency and percentage display.
"""

from decimal import Decimal


CURRENCY_SYMBOL = "₹"


def set_currency_symbol(symbol: str) -> None:
    """Update the global currency symbol from user settings."""
    global CURRENCY_SYMBOL
    CURRENCY_SYMBOL = symbol


def get_currency_symbol() -> str:
    """Return the active currency symbol."""
    return CURRENCY_SYMBOL


def format_currency(amount: Decimal | float | int, *, symbol: str | None = None) -> str:
    """
    Format a numeric amount as currency using the active symbol.

    Args:
        amount: The monetary value.
        symbol: Currency symbol prefix (defaults to active setting).

    Returns:
        Formatted string e.g. '₹12,500.00'.
    """
    sym = symbol if symbol is not None else CURRENCY_SYMBOL
    value = Decimal(str(amount))
    sign = "-" if value < 0 else ""
    abs_value = abs(value)
    formatted = f"{abs_value:,.2f}"
    return f"{sign}{sym}{formatted}"


def format_percentage(value: float, *, decimals: int = 1) -> str:
    """Format a float as a percentage string."""
    return f"{value:.{decimals}f}%"

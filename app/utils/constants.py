"""
Application-wide constants and theme color definitions.

Centralizes magic strings and the dark theme palette used across the UI.
"""


class Colors:
    """Theme color palette for ExpenseIQ (updated dynamically on theme switch)."""

    PRIMARY = "#3B82F6"
    BACKGROUND = "#0F172A"
    SIDEBAR = "#111827"
    CARD = "#1E293B"
    SUCCESS = "#22C55E"
    WARNING = "#F59E0B"
    DANGER = "#EF4444"
    TEXT = "#F8FAFC"
    TEXT_MUTED = "#94A3B8"
    BORDER = "#334155"
    HOVER = "#1E3A5F"
    SIDEBAR_ACTIVE = "#1D4ED8"


THEME_PALETTES = {
    "dark": {
        "PRIMARY": "#3B82F6",
        "BACKGROUND": "#0F172A",
        "SIDEBAR": "#111827",
        "CARD": "#1E293B",
        "SUCCESS": "#22C55E",
        "WARNING": "#F59E0B",
        "DANGER": "#EF4444",
        "TEXT": "#F8FAFC",
        "TEXT_MUTED": "#94A3B8",
        "BORDER": "#334155",
        "HOVER": "#1E3A5F",
        "SIDEBAR_ACTIVE": "#1D4ED8",
    },
    "light": {
        "PRIMARY": "#2563EB",
        "BACKGROUND": "#F8FAFC",
        "SIDEBAR": "#FFFFFF",
        "CARD": "#FFFFFF",
        "SUCCESS": "#16A34A",
        "WARNING": "#D97706",
        "DANGER": "#DC2626",
        "TEXT": "#0F172A",
        "TEXT_MUTED": "#64748B",
        "BORDER": "#E2E8F0",
        "HOVER": "#EFF6FF",
        "SIDEBAR_ACTIVE": "#1D4ED8",
    },
}


def apply_color_palette(theme: str) -> None:
    """Update Colors class attributes for the selected theme."""
    palette = THEME_PALETTES.get(theme, THEME_PALETTES["dark"])
    for key, value in palette.items():
        setattr(Colors, key, value)


class AppConstants:
    """General application configuration constants."""

    APP_NAME = "ExpenseIQ"
    APP_VERSION = "1.0.0"
    APP_TAGLINE = "AI-Powered Personal Finance Management"
    WINDOW_MIN_WIDTH = 1200
    WINDOW_MIN_HEIGHT = 700
    SIDEBAR_WIDTH = 240
    TOP_BAR_HEIGHT = 64

    # Navigation items: (label, icon_key, view_key)
    NAV_ITEMS = [
        ("Dashboard", "dashboard", "dashboard"),
        ("Transactions", "transactions", "transactions"),
        ("Categories", "categories", "categories"),
        ("Budgets", "budgets", "budgets"),
        ("Goals", "goals", "goals"),
        ("Analytics", "analytics", "analytics"),
        ("AI Assistant", "ai", "ai_assistant"),
        ("Reports", "reports", "reports"),
        ("Settings", "settings", "settings"),
    ]

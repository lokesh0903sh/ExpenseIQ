"""
Application theme manager.

Supports dark and light themes with global QSS styling.
"""

from PySide2.QtWidgets import QApplication
from PySide2.QtGui import QPalette, QColor

from app.utils.constants import Colors, apply_color_palette


class ThemeManager:
    """
    Manages application-wide theme styling.

    Provides both QPalette configuration and comprehensive QSS stylesheets
    for consistent visual appearance across all widgets.
    """

    @staticmethod
    def apply_theme(app: QApplication, theme: str = "dark") -> None:
        """
        Apply the selected theme to the entire application.

        Args:
            app: The QApplication instance to style.
            theme: 'dark' or 'light'.
        """
        apply_color_palette(theme)
        ThemeManager._set_palette(app)
        app.setStyleSheet(ThemeManager.get_stylesheet())

    @staticmethod
    def apply_dark_theme(app: QApplication) -> None:
        """Apply the dark theme (backward-compatible alias)."""
        ThemeManager.apply_theme(app, "dark")

    @staticmethod
    def _set_palette(app: QApplication) -> None:
        """Configure the application color palette."""
        palette = QPalette()
        palette.setColor(QPalette.Window, QColor(Colors.BACKGROUND))
        palette.setColor(QPalette.WindowText, QColor(Colors.TEXT))
        palette.setColor(QPalette.Base, QColor(Colors.CARD))
        palette.setColor(QPalette.AlternateBase, QColor(Colors.SIDEBAR))
        palette.setColor(QPalette.Text, QColor(Colors.TEXT))
        palette.setColor(QPalette.Button, QColor(Colors.CARD))
        palette.setColor(QPalette.ButtonText, QColor(Colors.TEXT))
        palette.setColor(QPalette.Highlight, QColor(Colors.PRIMARY))
        palette.setColor(QPalette.HighlightedText, QColor(Colors.TEXT))
        palette.setColor(QPalette.Link, QColor(Colors.PRIMARY))
        palette.setColor(QPalette.ToolTipBase, QColor(Colors.CARD))
        palette.setColor(QPalette.ToolTipText, QColor(Colors.TEXT))
        app.setPalette(palette)

    @staticmethod
    def get_stylesheet() -> str:
        """Return the global QSS stylesheet for the active theme."""
        c = Colors
        return f"""
            /* Global */
            QWidget {{
                background-color: {c.BACKGROUND};
                color: {c.TEXT};
                font-family: 'Segoe UI', 'Inter', 'Roboto', sans-serif;
                font-size: 14px;
            }}

            QMainWindow {{
                background-color: {c.BACKGROUND};
            }}

            /* Scrollbars */
            QScrollBar:vertical {{
                background: {c.SIDEBAR};
                width: 8px;
                border-radius: 4px;
            }}
            QScrollBar::handle:vertical {{
                background: {c.BORDER};
                border-radius: 4px;
                min-height: 30px;
            }}
            QScrollBar::handle:vertical:hover {{
                background: {c.TEXT_MUTED};
            }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
                height: 0;
            }}

            QScrollBar:horizontal {{
                background: {c.SIDEBAR};
                height: 8px;
                border-radius: 4px;
            }}
            QScrollBar::handle:horizontal {{
                background: {c.BORDER};
                border-radius: 4px;
                min-width: 30px;
            }}

            /* Input fields */
            QLineEdit, QTextEdit, QPlainTextEdit, QComboBox {{
                background-color: {c.CARD};
                border: 1px solid {c.BORDER};
                border-radius: 8px;
                padding: 8px 12px;
                color: {c.TEXT};
                selection-background-color: {c.PRIMARY};
            }}
            QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus {{
                border: 1px solid {c.PRIMARY};
            }}
            QLineEdit::placeholder {{
                color: {c.TEXT_MUTED};
            }}

            /* Buttons */
            QPushButton {{
                background-color: {c.CARD};
                border: 1px solid {c.BORDER};
                border-radius: 8px;
                padding: 8px 16px;
                color: {c.TEXT};
                font-weight: 500;
            }}
            QPushButton:hover {{
                background-color: {c.HOVER};
                border-color: {c.PRIMARY};
            }}
            QPushButton:pressed {{
                background-color: {c.SIDEBAR_ACTIVE};
            }}
            QPushButton#primaryButton {{
                background-color: {c.PRIMARY};
                border: none;
                color: {c.TEXT};
            }}
            QPushButton#primaryButton:hover {{
                background-color: {c.SIDEBAR_ACTIVE};
            }}

            /* Tooltips */
            QToolTip {{
                background-color: {c.CARD};
                color: {c.TEXT};
                border: 1px solid {c.BORDER};
                border-radius: 4px;
                padding: 4px 8px;
            }}

            /* Labels */
            QLabel#mutedLabel {{
                color: {c.TEXT_MUTED};
            }}
            QLabel#titleLabel {{
                font-size: 24px;
                font-weight: 700;
                color: {c.TEXT};
            }}
            QLabel#subtitleLabel {{
                font-size: 14px;
                color: {c.TEXT_MUTED};
            }}

            /* Cards */
            QFrame#card {{
                background-color: {c.CARD};
                border: 1px solid {c.BORDER};
                border-radius: 12px;
            }}
        """

    @staticmethod
    def card_style() -> str:
        """Return inline style for card widgets."""
        return (
            f"background-color: {Colors.CARD}; "
            f"border: 1px solid {Colors.BORDER}; "
            f"border-radius: 12px;"
        )

    @staticmethod
    def sidebar_style() -> str:
        """Return inline style for the sidebar panel."""
        return f"background-color: {Colors.SIDEBAR};"

    @staticmethod
    def top_bar_style() -> str:
        """Return inline style for the top navigation bar."""
        return (
            f"background-color: {Colors.SIDEBAR}; "
            f"border-bottom: 1px solid {Colors.BORDER};"
        )

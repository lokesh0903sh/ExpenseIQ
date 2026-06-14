"""
Sidebar navigation panel widget.

Displays the application logo and navigation buttons for all main views.
"""

from PySide2.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QFrame, QSpacerItem, QSizePolicy,
)
from PySide2.QtCore import Signal, Qt

from app.utils.constants import Colors, AppConstants
from app.widgets.nav_button import NavButton
from app.ui.theme import ThemeManager


# Unicode icons for navigation items (no external assets required in Phase 1)
NAV_ICONS = {
    "dashboard": "◈",
    "transactions": "⇄",
    "categories": "▦",
    "budgets": "◎",
    "goals": "★",
    "analytics": "▤",
    "ai": "✦",
    "reports": "▣",
    "settings": "⚙",
}


class Sidebar(QFrame):
    """
    Left sidebar with application branding and navigation links.

    Signals:
        navigation_changed: Emitted with the view key when navigation occurs.
    """

    navigation_changed = Signal(str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("sidebar")
        self.setFixedWidth(AppConstants.SIDEBAR_WIDTH)
        self.setStyleSheet(ThemeManager.sidebar_style())

        self._nav_buttons: dict[str, NavButton] = {}
        self._active_view = "dashboard"

        self._setup_ui()

    def _setup_ui(self) -> None:
        """Build the sidebar layout with logo and navigation buttons."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 24, 16, 24)
        layout.setSpacing(4)

        # Application branding
        logo_label = QLabel(AppConstants.APP_NAME)
        logo_label.setStyleSheet(f"""
            font-size: 22px;
            font-weight: 800;
            color: {Colors.PRIMARY};
            padding: 0 8px 4px 8px;
        """)
        layout.addWidget(logo_label)

        tagline = QLabel("Finance Manager")
        tagline.setStyleSheet(f"""
            font-size: 11px;
            color: {Colors.TEXT_MUTED};
            padding: 0 8px 20px 8px;
        """)
        layout.addWidget(tagline)

        # Navigation buttons
        for label, icon_key, view_key in AppConstants.NAV_ITEMS:
            icon_char = NAV_ICONS.get(icon_key, "•")
            btn = NavButton(label, view_key, icon_char)
            btn.navigated.connect(self._on_nav_clicked)
            self._nav_buttons[view_key] = btn
            layout.addWidget(btn)

        layout.addSpacerItem(
            QSpacerItem(20, 40, QSizePolicy.Minimum, QSizePolicy.Expanding)
        )

        # Version footer
        version_label = QLabel(f"v{AppConstants.APP_VERSION}")
        version_label.setAlignment(Qt.AlignCenter)
        version_label.setStyleSheet(f"color: {Colors.TEXT_MUTED}; font-size: 11px;")
        layout.addWidget(version_label)

        # Set initial active state
        self.set_active_view("dashboard")

    def _on_nav_clicked(self, view_key: str) -> None:
        """Handle navigation button click and update active states."""
        self.set_active_view(view_key)
        self.navigation_changed.emit(view_key)

    def set_active_view(self, view_key: str) -> None:
        """Highlight the navigation button for the given view."""
        self._active_view = view_key
        for key, btn in self._nav_buttons.items():
            btn.set_active(key == view_key)

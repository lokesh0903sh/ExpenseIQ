"""
Top navigation bar widget.

Provides global search, notification access, user profile, and logout.
"""

from PySide2.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QLineEdit, QPushButton, QWidget, QMenu,
)
from PySide2.QtCore import Signal, Qt

from app.services.session_manager import AuthUser
from app.utils.constants import Colors, AppConstants
from app.ui.theme import ThemeManager


class TopBar(QFrame):
    """
    Horizontal top bar spanning the main content area.

    Contains a search field, notification bell, user profile, and logout.

    Signals:
        logout_requested: Emitted when the user chooses to sign out.
        notifications_clicked: Emitted when the notification bell is clicked.
    """

    logout_requested = Signal()
    notifications_clicked = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("topBar")
        self.setFixedHeight(AppConstants.TOP_BAR_HEIGHT)
        self.setStyleSheet(ThemeManager.top_bar_style())
        self._user: AuthUser | None = None
        self._name_label: QLabel | None = None
        self._avatar_label: QLabel | None = None
        self._notif_btn: QPushButton | None = None
        self._badge_label: QLabel | None = None
        self._setup_ui()

    def _setup_ui(self) -> None:
        """Build the top bar layout."""
        layout = QHBoxLayout(self)
        layout.setContentsMargins(24, 0, 24, 0)
        layout.setSpacing(16)

        # Page title (updated dynamically by MainWindow)
        self._page_title = QLabel("Dashboard")
        self._page_title.setObjectName("titleLabel")
        self._page_title.setStyleSheet(f"""
            font-size: 20px;
            font-weight: 700;
            color: {Colors.TEXT};
        """)
        layout.addWidget(self._page_title)

        layout.addStretch()

        # Global search
        self._search_input = QLineEdit()
        self._search_input.setPlaceholderText("Search transactions...")
        self._search_input.setFixedWidth(280)
        self._search_input.setStyleSheet(f"""
            QLineEdit {{
                background-color: {Colors.CARD};
                border: 1px solid {Colors.BORDER};
                border-radius: 20px;
                padding: 8px 16px;
                color: {Colors.TEXT};
            }}
            QLineEdit:focus {{
                border-color: {Colors.PRIMARY};
            }}
        """)
        layout.addWidget(self._search_input)

        # Notification button with unread badge
        notif_container = QWidget()
        notif_layout = QHBoxLayout(notif_container)
        notif_layout.setContentsMargins(0, 0, 0, 0)

        self._notif_btn = QPushButton("🔔")
        self._notif_btn.setFixedSize(40, 40)
        self._notif_btn.setToolTip("Notifications")
        self._notif_btn.setCursor(Qt.PointingHandCursor)
        self._notif_btn.setStyleSheet(self._icon_button_style())
        self._notif_btn.clicked.connect(self.notifications_clicked.emit)
        notif_layout.addWidget(self._notif_btn)

        self._badge_label = QLabel("")
        self._badge_label.setParent(self._notif_btn)
        self._badge_label.setFixedSize(18, 18)
        self._badge_label.setAlignment(Qt.AlignCenter)
        self._badge_label.move(24, 2)
        self._badge_label.setStyleSheet(f"""
            background-color: {Colors.DANGER};
            color: {Colors.TEXT};
            border-radius: 9px;
            font-size: 10px;
            font-weight: 700;
        """)
        self._badge_label.hide()
        layout.addWidget(notif_container)

        # User profile section
        self._profile_widget = self._create_profile_widget()
        layout.addWidget(self._profile_widget)

    def _create_profile_widget(self) -> QWidget:
        """Create the user profile display with logout menu."""
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        self._avatar_label = QLabel("?")
        self._avatar_label.setFixedSize(36, 36)
        self._avatar_label.setAlignment(Qt.AlignCenter)
        self._avatar_label.setStyleSheet(f"""
            background-color: {Colors.PRIMARY};
            border-radius: 18px;
            font-weight: 700;
            font-size: 13px;
            color: {Colors.TEXT};
        """)
        layout.addWidget(self._avatar_label)

        self._name_label = QLabel("Guest")
        self._name_label.setStyleSheet(f"font-weight: 600; color: {Colors.TEXT};")
        layout.addWidget(self._name_label)

        # Profile menu button
        menu_btn = QPushButton("▾")
        menu_btn.setFixedSize(28, 28)
        menu_btn.setCursor(Qt.PointingHandCursor)
        menu_btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent;
                border: none;
                color: {Colors.TEXT_MUTED};
                font-size: 12px;
            }}
            QPushButton:hover {{
                color: {Colors.TEXT};
            }}
        """)

        menu = QMenu(menu_btn)
        menu.setStyleSheet(f"""
            QMenu {{
                background-color: {Colors.CARD};
                border: 1px solid {Colors.BORDER};
                border-radius: 8px;
                padding: 4px;
            }}
            QMenu::item {{
                padding: 8px 24px;
                color: {Colors.TEXT};
            }}
            QMenu::item:selected {{
                background-color: {Colors.HOVER};
            }}
        """)
        logout_action = menu.addAction("Sign Out")
        logout_action.triggered.connect(self.logout_requested.emit)
        menu_btn.setMenu(menu)
        layout.addWidget(menu_btn)

        return widget

    def set_user(self, user: AuthUser) -> None:
        """Update the profile display for the authenticated user."""
        self._user = user
        if self._name_label:
            self._name_label.setText(user.username)
        if self._avatar_label:
            self._avatar_label.setText(user.initials)

    def set_page_title(self, title: str) -> None:
        """Update the page title displayed in the top bar."""
        self._page_title.setText(title)

    def set_unread_count(self, count: int) -> None:
        """Update the notification badge on the bell icon."""
        if self._badge_label is None:
            return
        if count <= 0:
            self._badge_label.hide()
            return
        display = str(count) if count < 100 else "99+"
        self._badge_label.setText(display)
        self._badge_label.show()

    @property
    def notification_button(self) -> QPushButton | None:
        """Return the notification bell button for popup positioning."""
        return self._notif_btn

    @staticmethod
    def _icon_button_style() -> str:
        """Return stylesheet for circular icon buttons."""
        return f"""
            QPushButton {{
                background-color: {Colors.CARD};
                border: 1px solid {Colors.BORDER};
                border-radius: 20px;
                font-size: 16px;
            }}
            QPushButton:hover {{
                background-color: {Colors.HOVER};
                border-color: {Colors.PRIMARY};
            }}
        """

"""
Centered authentication card container.

Wraps login and registration forms in a styled card layout.
"""

from PySide2.QtWidgets import QFrame, QVBoxLayout, QLabel, QWidget
from PySide2.QtCore import Qt

from app.utils.constants import Colors, AppConstants
from app.ui.theme import ThemeManager


class AuthCard(QFrame):
    """
    Styled card container for authentication screens.

    Provides a branded header and a content area for form widgets.
    """

    def __init__(self, title: str, subtitle: str = "", parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("authCard")
        self.setFixedWidth(420)
        self.setStyleSheet(f"""
            QFrame#authCard {{
                background-color: {Colors.CARD};
                border: 1px solid {Colors.BORDER};
                border-radius: 16px;
            }}
        """)
        self._content_layout: QVBoxLayout
        self._setup_ui(title, subtitle)

    def _setup_ui(self, title: str, subtitle: str) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(36, 36, 36, 36)
        outer.setSpacing(20)

        # Brand
        brand = QLabel(AppConstants.APP_NAME)
        brand.setAlignment(Qt.AlignCenter)
        brand.setStyleSheet(f"""
            font-size: 26px;
            font-weight: 800;
            color: {Colors.PRIMARY};
        """)
        outer.addWidget(brand)

        # Title
        title_label = QLabel(title)
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet(f"""
            font-size: 20px;
            font-weight: 700;
            color: {Colors.TEXT};
        """)
        outer.addWidget(title_label)

        if subtitle:
            sub = QLabel(subtitle)
            sub.setAlignment(Qt.AlignCenter)
            sub.setWordWrap(True)
            sub.setStyleSheet(f"color: {Colors.TEXT_MUTED}; font-size: 13px;")
            outer.addWidget(sub)

        # Content area for form fields
        self._content_layout = QVBoxLayout()
        self._content_layout.setSpacing(14)
        outer.addLayout(self._content_layout)

    def add_widget(self, widget: QWidget) -> None:
        """Add a widget to the card content area."""
        self._content_layout.addWidget(widget)

    def add_layout(self, layout: QVBoxLayout) -> None:
        """Add a layout to the card content area."""
        self._content_layout.addLayout(layout)

    def add_stretch(self) -> None:
        """Add vertical stretch to the content area."""
        self._content_layout.addStretch()

"""
Sidebar navigation button widget.

A styled push button used in the sidebar for view navigation.
"""

from PySide2.QtWidgets import QPushButton
from PySide2.QtCore import Qt, Signal

from app.utils.constants import Colors


class NavButton(QPushButton):
    """
    Custom navigation button for the sidebar.

    Signals:
        navigated: Emitted with the view key when the button is clicked.
    """

    navigated = Signal(str)

    def __init__(
        self,
        label: str,
        view_key: str,
        icon_char: str = "",
        parent=None,
    ) -> None:
        display_text = f"  {icon_char}  {label}" if icon_char else f"  {label}"
        super().__init__(display_text, parent)
        self._view_key = view_key
        self._is_active = False

        self.setObjectName("navButton")
        self.setCursor(Qt.PointingHandCursor)
        self.setCheckable(True)
        self.clicked.connect(self._on_clicked)
        self._apply_style(active=False)

    @property
    def view_key(self) -> str:
        """Return the view identifier associated with this button."""
        return self._view_key

    def set_active(self, active: bool) -> None:
        """Set the active (selected) state of this navigation button."""
        self._is_active = active
        self.setChecked(active)
        self._apply_style(active=active)

    def _on_clicked(self) -> None:
        """Emit the navigated signal with the view key."""
        self.navigated.emit(self._view_key)

    def _apply_style(self, active: bool) -> None:
        """Apply visual styling based on active state."""
        c = Colors
        if active:
            self.setStyleSheet(f"""
                QPushButton#navButton {{
                    background-color: {c.SIDEBAR_ACTIVE};
                    color: {c.TEXT};
                    border: none;
                    border-radius: 8px;
                    padding: 12px 16px;
                    text-align: left;
                    font-weight: 600;
                    font-size: 14px;
                }}
            """)
        else:
            self.setStyleSheet(f"""
                QPushButton#navButton {{
                    background-color: transparent;
                    color: {c.TEXT_MUTED};
                    border: none;
                    border-radius: 8px;
                    padding: 12px 16px;
                    text-align: left;
                    font-weight: 500;
                    font-size: 14px;
                }}
                QPushButton#navButton:hover {{
                    background-color: {c.HOVER};
                    color: {c.TEXT};
                }}
            """)

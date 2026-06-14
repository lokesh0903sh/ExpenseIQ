"""
Reusable base window class.

Provides common window configuration shared by all top-level windows
in the application (title, sizing, centering, icon setup).
"""

from PySide2.QtWidgets import QMainWindow, QApplication
from PySide2.QtCore import Qt

from app.utils.constants import AppConstants


class BaseWindow(QMainWindow):
    """
    Abstract base window with standard ExpenseIQ configuration.

    Subclasses should override _setup_ui() to define their layout.
    """

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._configure_window()
        self._setup_ui()

    def _configure_window(self) -> None:
        """Apply standard window properties (title, size, position)."""
        self.setWindowTitle(AppConstants.APP_NAME)
        self.setMinimumSize(
            AppConstants.WINDOW_MIN_WIDTH,
            AppConstants.WINDOW_MIN_HEIGHT,
        )
        self.resize(1280, 800)
        self._center_on_screen()

    def _setup_ui(self) -> None:
        """
        Build the window UI. Override in subclasses.

        Raises:
            NotImplementedError: If not overridden by a subclass.
        """
        raise NotImplementedError("Subclasses must implement _setup_ui()")

    def _center_on_screen(self) -> None:
        """Center the window on the primary display."""
        screen = QApplication.primaryScreen()
        if screen is None:
            return
        screen_geometry = screen.availableGeometry()
        window_geometry = self.frameGeometry()
        center_point = screen_geometry.center()
        window_geometry.moveCenter(center_point)
        self.move(window_geometry.topLeft())

"""
Reusable chat input bar widget.

Multi-line input with send button for the AI assistant.
"""

from PySide2.QtWidgets import QFrame, QHBoxLayout, QTextEdit, QPushButton
from PySide2.QtCore import Signal, Qt
from PySide2.QtGui import QKeyEvent

from app.utils.constants import Colors


class ChatInputBar(QFrame):
    """
    Reusable chat input area with send button.

    Signals:
        send_requested: Emitted with message text when user submits.
    """

    send_requested = Signal(str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._setup_ui()

    def _setup_ui(self) -> None:
        self.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.CARD};
                border-top: 1px solid {Colors.BORDER};
            }}
        """)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(20, 14, 20, 14)
        layout.setSpacing(12)

        self._input = QTextEdit()
        self._input.setPlaceholderText("Ask about your finances...")
        self._input.setFixedHeight(52)
        self._input.setStyleSheet(f"""
            QTextEdit {{
                background-color: {Colors.BACKGROUND};
                border: 1px solid {Colors.BORDER};
                border-radius: 12px;
                padding: 10px 14px;
                color: {Colors.TEXT};
                font-size: 13px;
            }}
            QTextEdit:focus {{
                border-color: {Colors.PRIMARY};
            }}
        """)
        layout.addWidget(self._input, stretch=1)

        self._send_btn = QPushButton("Send")
        self._send_btn.setFixedSize(80, 44)
        self._send_btn.setCursor(Qt.PointingHandCursor)
        self._send_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {Colors.PRIMARY};
                border: none;
                border-radius: 10px;
                color: {Colors.TEXT};
                font-weight: 700;
                font-size: 13px;
            }}
            QPushButton:hover {{ background-color: {Colors.SIDEBAR_ACTIVE}; }}
            QPushButton:disabled {{
                background-color: {Colors.BORDER};
                color: {Colors.TEXT_MUTED};
            }}
        """)
        self._send_btn.clicked.connect(self._on_send)
        layout.addWidget(self._send_btn)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if (
            event.key() in (Qt.Key_Return, Qt.Key_Enter)
            and event.modifiers() == Qt.ControlModifier
        ):
            self._on_send()
            return
        super().keyPressEvent(event)

    def _on_send(self) -> None:
        text = self._input.toPlainText().strip()
        if not text:
            return
        self.send_requested.emit(text)
        self._input.clear()

    def set_enabled(self, enabled: bool) -> None:
        self._input.setEnabled(enabled)
        self._send_btn.setEnabled(enabled)

    def set_text(self, text: str) -> None:
        self._input.setPlainText(text)

"""
Reusable chat message bubble widget.

Displays user or assistant messages in a ChatGPT-style layout.
"""

from PySide2.QtWidgets import QFrame, QHBoxLayout, QVBoxLayout, QLabel
from PySide2.QtCore import Qt

from app.services.ai_assistant_service import ChatMessageData
from app.utils.constants import Colors


class ChatBubble(QFrame):
    """
    Reusable chat bubble for user and assistant messages.

    Renders aligned left (assistant) or right (user) with distinct styling.
    """

    def __init__(self, message: ChatMessageData, parent=None) -> None:
        super().__init__(parent)
        self._message = message
        self._setup_ui()

    def _setup_ui(self) -> None:
        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 4, 0, 4)

        if self._message.is_user:
            outer.addStretch()

        bubble = QFrame()
        is_user = self._message.is_user
        bg = Colors.PRIMARY if is_user else Colors.CARD
        text_color = Colors.TEXT
        border = Colors.SIDEBAR_ACTIVE if is_user else Colors.BORDER
        align = Qt.AlignRight if is_user else Qt.AlignLeft

        bubble.setStyleSheet(f"""
            QFrame {{
                background-color: {bg};
                border: 1px solid {border};
                border-radius: 14px;
            }}
        """)
        bubble.setMaximumWidth(640)

        layout = QVBoxLayout(bubble)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(4)

        role_lbl = QLabel("You" if is_user else "ExpenseIQ AI")
        role_lbl.setStyleSheet(f"""
            color: {Colors.TEXT_MUTED if not is_user else 'rgba(255,255,255,0.7)'};
            font-size: 11px;
            font-weight: 700;
        """)
        layout.addWidget(role_lbl)

        content = QLabel(self._format_content(self._message.content))
        content.setWordWrap(True)
        content.setTextFormat(Qt.RichText)
        content.setOpenExternalLinks(True)
        content.setStyleSheet(f"""
            color: {text_color};
            font-size: 13px;
            line-height: 1.5;
        """)
        content.setTextInteractionFlags(Qt.TextSelectableByMouse)
        layout.addWidget(content)

        time_lbl = QLabel(self._message.created_at.strftime("%H:%M"))
        time_lbl.setStyleSheet(f"""
            color: {Colors.TEXT_MUTED if not is_user else 'rgba(255,255,255,0.5)'};
            font-size: 10px;
        """)
        time_lbl.setAlignment(align)
        layout.addWidget(time_lbl)

        outer.addWidget(bubble)
        if not is_user:
            outer.addStretch()

    @staticmethod
    def _format_content(text: str) -> str:
        """Convert lightweight markdown to HTML for display."""
        import html

        escaped = html.escape(text)
        lines = escaped.split("\n")
        formatted = []
        for line in lines:
            if line.startswith("**") and line.endswith("**"):
                formatted.append(f"<b>{line[2:-2]}</b>")
            elif "**" in line:
                parts = line.split("**")
                rebuilt = []
                for i, part in enumerate(parts):
                    if i % 2 == 1:
                        rebuilt.append(f"<b>{part}</b>")
                    else:
                        rebuilt.append(part)
                formatted.append("".join(rebuilt))
            elif line.startswith("  • ") or line.startswith("• "):
                formatted.append(f"&nbsp;&nbsp;{line}")
            else:
                formatted.append(line)
        return "<br>".join(formatted)

"""
AI Assistant view (View layer).

ChatGPT-style chat interface with conversation history sidebar.
"""

from PySide2.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QScrollArea,
    QFrame, QLabel, QSplitter,
)
from PySide2.QtCore import Qt

from app.controllers.ai_assistant_controller import AIAssistantController
from app.services.session_manager import AuthUser
from app.widgets.chat_bubble import ChatBubble
from app.widgets.chat_input import ChatInputBar
from app.widgets.message_banner import MessageBanner
from app.utils.constants import Colors


class AIAssistantView(QWidget):
    """
    AI-powered finance assistant with ChatGPT-style interface.

    Features conversation history, suggested prompts, and context-aware chat.
    """

    def __init__(
        self,
        user: AuthUser,
        controller: AIAssistantController | None = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._user = user
        self._controller = controller or AIAssistantController(user)
        self._bubbles: list[ChatBubble] = []
        self._conv_buttons: list[QPushButton] = []
        self._typing_label: QLabel | None = None
        self._setup_ui()
        self._connect_signals()
        self._load_conversations()

    def _setup_ui(self) -> None:
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        splitter = QSplitter(Qt.Horizontal)
        splitter.setStyleSheet(f"QSplitter::handle {{ background: {Colors.BORDER}; width: 1px; }}")

        splitter.addWidget(self._build_sidebar())
        splitter.addWidget(self._build_chat_area())
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([280, 800])

        root.addWidget(splitter)

    def _build_sidebar(self) -> QFrame:
        sidebar = QFrame()
        sidebar.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.SIDEBAR};
                border-right: 1px solid {Colors.BORDER};
            }}
        """)
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(16, 20, 16, 16)
        layout.setSpacing(12)

        header = QLabel("Conversations")
        header.setStyleSheet(f"color: {Colors.TEXT}; font-size: 15px; font-weight: 700;")
        layout.addWidget(header)

        new_btn = QPushButton("+ New Chat")
        new_btn.setFixedHeight(40)
        new_btn.setCursor(Qt.PointingHandCursor)
        new_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {Colors.PRIMARY};
                border: none;
                border-radius: 8px;
                color: {Colors.TEXT};
                font-weight: 700;
            }}
            QPushButton:hover {{ background-color: {Colors.SIDEBAR_ACTIVE}; }}
        """)
        new_btn.clicked.connect(self._on_new_chat)
        layout.addWidget(new_btn)

        self._ai_status = QLabel()
        self._update_ai_status()
        layout.addWidget(self._ai_status)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setStyleSheet("border: none; background: transparent;")

        self._conv_container = QWidget()
        self._conv_layout = QVBoxLayout(self._conv_container)
        self._conv_layout.setContentsMargins(0, 0, 0, 0)
        self._conv_layout.setSpacing(6)
        self._conv_layout.addStretch()

        scroll.setWidget(self._conv_container)
        layout.addWidget(scroll, stretch=1)

        return sidebar

    def _build_chat_area(self) -> QFrame:
        panel = QFrame()
        panel.setStyleSheet(f"background-color: {Colors.BACKGROUND};")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        header = QFrame()
        header.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.CARD};
                border-bottom: 1px solid {Colors.BORDER};
            }}
        """)
        header_layout = QVBoxLayout(header)
        header_layout.setContentsMargins(24, 16, 24, 16)

        title = QLabel("AI Assistant")
        title.setStyleSheet(f"color: {Colors.TEXT}; font-size: 18px; font-weight: 700;")
        header_layout.addWidget(title)

        subtitle = QLabel(
            "Ask about spending, categories, savings tips, and budget recommendations"
        )
        subtitle.setStyleSheet(f"color: {Colors.TEXT_MUTED}; font-size: 12px;")
        header_layout.addWidget(subtitle)

        self._banner = MessageBanner()
        header_layout.addWidget(self._banner)
        layout.addWidget(header)

        self._messages_scroll = QScrollArea()
        self._messages_scroll.setWidgetResizable(True)
        self._messages_scroll.setFrameShape(QFrame.NoFrame)
        self._messages_scroll.setStyleSheet(
            f"border: none; background: {Colors.BACKGROUND};"
        )

        self._messages_container = QWidget()
        self._messages_container.setStyleSheet(f"background: {Colors.BACKGROUND};")
        self._messages_layout = QVBoxLayout(self._messages_container)
        self._messages_layout.setContentsMargins(24, 20, 24, 20)
        self._messages_layout.setSpacing(8)
        self._messages_layout.addStretch()

        self._messages_scroll.setWidget(self._messages_container)
        layout.addWidget(self._messages_scroll, stretch=1)

        self._prompts_frame = self._build_suggested_prompts()
        layout.addWidget(self._prompts_frame)

        self._input_bar = ChatInputBar()
        self._input_bar.send_requested.connect(self._on_send_message)
        layout.addWidget(self._input_bar)

        return panel

    def _build_suggested_prompts(self) -> QFrame:
        frame = QFrame()
        frame.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.BACKGROUND};
                border-top: 1px solid {Colors.BORDER};
            }}
        """)
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(24, 12, 24, 0)
        layout.setSpacing(8)

        label = QLabel("Suggested questions:")
        label.setStyleSheet(f"color: {Colors.TEXT_MUTED}; font-size: 12px; font-weight: 600;")
        layout.addWidget(label)

        row = QHBoxLayout()
        row.setSpacing(8)
        for prompt in self._controller.suggested_prompts:
            btn = QPushButton(prompt)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: {Colors.CARD};
                    border: 1px solid {Colors.BORDER};
                    border-radius: 16px;
                    color: {Colors.TEXT};
                    font-size: 12px;
                    padding: 6px 14px;
                }}
                QPushButton:hover {{
                    border-color: {Colors.PRIMARY};
                    background-color: {Colors.HOVER};
                }}
            """)
            btn.clicked.connect(lambda checked=False, p=prompt: self._on_prompt_clicked(p))
            row.addWidget(btn)
        row.addStretch()
        layout.addLayout(row)
        return frame

    def _connect_signals(self) -> None:
        self._controller.conversations_changed.connect(self._load_conversations)
        self._controller.messages_changed.connect(self._load_messages)
        self._controller.response_received.connect(self._on_response_received)
        self._controller.error_occurred.connect(self._on_error)

    def _update_ai_status(self) -> None:
        if self._controller.is_ai_available:
            text = f"● {self._controller.ai_provider_label} connected"
            color = Colors.SUCCESS
        else:
            text = "● Local insights mode"
            color = Colors.WARNING
        self._ai_status.setText(text)
        self._ai_status.setStyleSheet(f"color: {color}; font-size: 11px; font-weight: 600;")

    def _load_conversations(self) -> None:
        for btn in self._conv_buttons:
            btn.deleteLater()
        self._conv_buttons.clear()

        while self._conv_layout.count() > 1:
            item = self._conv_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        conversations = self._controller.list_conversations()
        if not conversations:
            empty = QLabel("No conversations yet")
            empty.setStyleSheet(f"color: {Colors.TEXT_MUTED}; font-size: 12px; padding: 8px;")
            self._conv_layout.insertWidget(0, empty)
            return

        for conv in conversations:
            btn = QPushButton(conv.title)
            btn.setCursor(Qt.PointingHandCursor)
            is_active = conv.id == self._controller.active_conversation_id
            btn.setStyleSheet(self._conv_btn_style(is_active))
            btn.clicked.connect(lambda checked=False, cid=conv.id: self._select_conversation(cid))
            self._conv_buttons.append(btn)
            self._conv_layout.insertWidget(self._conv_layout.count() - 1, btn)

    def _load_messages(self) -> None:
        for bubble in self._bubbles:
            bubble.deleteLater()
        self._bubbles.clear()
        self._remove_typing_indicator()

        while self._messages_layout.count() > 1:
            item = self._messages_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        conv_id = self._controller.active_conversation_id
        if conv_id is None:
            self._show_welcome()
            self._prompts_frame.setVisible(True)
            return

        messages = self._controller.get_messages(conv_id)
        if not messages:
            self._show_welcome()
            self._prompts_frame.setVisible(True)
            return

        self._prompts_frame.setVisible(False)
        for msg in messages:
            bubble = ChatBubble(msg)
            self._bubbles.append(bubble)
            self._messages_layout.insertWidget(
                self._messages_layout.count() - 1, bubble
            )
        self._scroll_to_bottom()

    def _show_welcome(self) -> None:
        welcome = QLabel(
            "👋 Hi! I'm your ExpenseIQ AI assistant.\n\n"
            "I can analyze your transactions, identify spending patterns, "
            "suggest savings strategies, and recommend budgets — all based on "
            "your real financial data.\n\n"
            "Ask a question or pick a suggestion below to get started."
        )
        welcome.setWordWrap(True)
        welcome.setAlignment(Qt.AlignCenter)
        welcome.setStyleSheet(f"""
            color: {Colors.TEXT_MUTED};
            font-size: 14px;
            padding: 48px 32px;
            line-height: 1.6;
        """)
        self._messages_layout.insertWidget(0, welcome)

    def _on_new_chat(self) -> None:
        self._controller.start_new_conversation()
        self._banner.hide_message()

    def _select_conversation(self, conversation_id: int) -> None:
        self._controller.select_conversation(conversation_id)
        self._load_conversations()

    def _on_prompt_clicked(self, prompt: str) -> None:
        self._on_send_message(prompt)

    def _on_send_message(self, text: str) -> None:
        self._banner.hide_message()
        self._prompts_frame.setVisible(False)
        self._input_bar.set_enabled(False)

        from datetime import datetime, timezone
        from app.models.chat_message import MessageRole
        from app.services.ai_assistant_service import ChatMessageData

        conv_id = self._controller.ensure_active_conversation()
        temp_msg = ChatMessageData(
            id=0,
            conversation_id=conv_id,
            role=MessageRole.USER,
            content=text,
            created_at=datetime.now(timezone.utc),
        )
        bubble = ChatBubble(temp_msg)
        self._bubbles.append(bubble)
        self._messages_layout.insertWidget(
            self._messages_layout.count() - 1, bubble
        )
        self._show_typing_indicator()
        self._scroll_to_bottom()
        self._controller.send_message(text)

    def _on_response_received(self, response) -> None:
        self._input_bar.set_enabled(True)
        self._remove_typing_indicator()
        self._load_messages()
        if not response.used_ai_provider:
            self._banner.show_info(
                "Using local insights. Set OPENAI_API_KEY in .env for AI-powered responses."
            )

    def _on_error(self, message: str) -> None:
        self._input_bar.set_enabled(True)
        self._remove_typing_indicator()
        self._banner.show_error(message)

    def _show_typing_indicator(self) -> None:
        self._remove_typing_indicator()
        self._typing_label = QLabel("ExpenseIQ AI is thinking...")
        self._typing_label.setStyleSheet(f"""
            color: {Colors.TEXT_MUTED};
            font-size: 12px;
            font-style: italic;
            padding: 8px 0;
        """)
        self._messages_layout.insertWidget(
            self._messages_layout.count() - 1, self._typing_label
        )
        self._scroll_to_bottom()

    def _remove_typing_indicator(self) -> None:
        if self._typing_label:
            self._typing_label.deleteLater()
            self._typing_label = None

    def _scroll_to_bottom(self) -> None:
        bar = self._messages_scroll.verticalScrollBar()
        bar.setValue(bar.maximum())

    def refresh(self) -> None:
        """Refresh AI status when view is shown or data changes."""
        self._update_ai_status()
        self._controller.refresh_context()

    @staticmethod
    def _conv_btn_style(active: bool) -> str:
        bg = Colors.SIDEBAR_ACTIVE if active else "transparent"
        border = Colors.PRIMARY if active else Colors.BORDER
        return f"""
            QPushButton {{
                background-color: {bg};
                border: 1px solid {border};
                border-radius: 8px;
                color: {Colors.TEXT};
                font-size: 12px;
                text-align: left;
                padding: 10px 12px;
            }}
            QPushButton:hover {{
                background-color: {Colors.HOVER};
                border-color: {Colors.PRIMARY};
            }}
        """

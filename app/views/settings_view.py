"""
Settings module view (View layer).

Professional settings UI for appearance, AI, currency, and data management.
"""

from PySide2.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QComboBox, QPushButton,
    QScrollArea, QFrame, QLabel, QFileDialog, QMessageBox,
)
from PySide2.QtCore import Qt

from app.controllers.settings_controller import SettingsController
from app.services.settings_service import AppTheme
from app.widgets.section_header import SectionHeader
from app.widgets.message_banner import MessageBanner
from app.widgets.form_input import FormInput
from app.utils.constants import Colors


class SettingsView(QWidget):
    """
    Application settings screen.

    Manages theme, currency, AI credentials, and database backup/restore.
    """

    def __init__(
        self,
        controller: SettingsController | None = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._controller = controller or SettingsController()
        self._setup_ui()
        self.refresh()

    def _setup_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setStyleSheet(f"border: none; background: {Colors.BACKGROUND};")

        container = QWidget()
        container.setStyleSheet(f"background: {Colors.BACKGROUND};")
        layout = QVBoxLayout(container)
        layout.setContentsMargins(32, 24, 32, 32)
        layout.setSpacing(20)

        layout.addWidget(SectionHeader(
            "Settings",
            "Customize appearance, AI integration, currency, and data management",
        ))

        self._banner = MessageBanner()
        layout.addWidget(self._banner)

        layout.addWidget(self._build_appearance_card())
        layout.addWidget(self._build_currency_card())
        layout.addWidget(self._build_ai_card())
        layout.addWidget(self._build_data_card())

        scroll.setWidget(container)
        outer.addWidget(scroll)

    def _build_appearance_card(self) -> QFrame:
        card, body = self._section_card("Appearance", "Choose your preferred color theme")

        row = QHBoxLayout()
        row.addWidget(self._field_label("Theme"))
        self._theme_combo = QComboBox()
        for theme in AppTheme:
            self._theme_combo.addItem(theme.label, theme.value)
        self._theme_combo.setFixedHeight(40)
        self._theme_combo.setStyleSheet(self._input_style())
        row.addWidget(self._theme_combo, stretch=1)

        save_btn = QPushButton("Apply Theme")
        save_btn.setFixedHeight(40)
        save_btn.setStyleSheet(self._primary_btn_style())
        save_btn.clicked.connect(self._on_save_theme)
        row.addWidget(save_btn)
        body.addLayout(row)
        return card

    def _build_currency_card(self) -> QFrame:
        card, body = self._section_card(
            "Currency",
            "Set the currency symbol used across the application",
        )

        row = QHBoxLayout()
        row.addWidget(self._field_label("Currency"))
        self._currency_combo = QComboBox()
        for option in self._controller.currency_options:
            self._currency_combo.addItem(option.label, option.code)
        self._currency_combo.setFixedHeight(40)
        self._currency_combo.setStyleSheet(self._input_style())
        row.addWidget(self._currency_combo, stretch=1)

        save_btn = QPushButton("Save Currency")
        save_btn.setFixedHeight(40)
        save_btn.setStyleSheet(self._primary_btn_style())
        save_btn.clicked.connect(self._on_save_currency)
        row.addWidget(save_btn)
        body.addLayout(row)
        return card

    def _build_ai_card(self) -> QFrame:
        card, body = self._section_card(
            "AI Configuration",
            "Manage Google Gemini credentials for the AI Assistant",
        )

        self._gemini_key_input = FormInput(
            "Gemini API Key",
            "AIza...",
            password=True,
        )
        body.addWidget(self._gemini_key_input)

        self._gemini_key_status = QLabel()
        self._gemini_key_status.setStyleSheet(f"color: {Colors.TEXT_MUTED}; font-size: 12px;")
        body.addWidget(self._gemini_key_status)

        self._model_input = FormInput("Gemini Model", "gemini-2.0-flash")
        body.addWidget(self._model_input)

        btn_row = QHBoxLayout()
        save_ai = QPushButton("Save AI Settings")
        save_ai.setFixedHeight(40)
        save_ai.setStyleSheet(self._primary_btn_style())
        save_ai.clicked.connect(self._on_save_ai)
        btn_row.addWidget(save_ai)

        clear_gemini = QPushButton("Clear API Key")
        clear_gemini.setFixedHeight(40)
        clear_gemini.setStyleSheet(self._secondary_btn_style())
        clear_gemini.clicked.connect(lambda: self._on_save_ai(clear_gemini=True))
        btn_row.addWidget(clear_gemini)

        btn_row.addStretch()
        body.addLayout(btn_row)
        return card

    def _build_data_card(self) -> QFrame:
        card, body = self._section_card(
            "Data Management",
            "Backup and restore your ExpenseIQ database",
        )

        info = QLabel(
            "Create a local backup of your financial data or restore from "
            "a previous backup file. Restoring will replace all current data."
        )
        info.setWordWrap(True)
        info.setStyleSheet(f"color: {Colors.TEXT_MUTED}; font-size: 12px;")
        body.addWidget(info)

        row = QHBoxLayout()
        backup_btn = QPushButton("Backup Database")
        backup_btn.setFixedHeight(44)
        backup_btn.setStyleSheet(self._primary_btn_style())
        backup_btn.clicked.connect(self._on_backup)
        row.addWidget(backup_btn)

        restore_btn = QPushButton("Restore Database")
        restore_btn.setFixedHeight(44)
        restore_btn.setStyleSheet(self._danger_btn_style())
        restore_btn.clicked.connect(self._on_restore)
        row.addWidget(restore_btn)
        row.addStretch()
        body.addLayout(row)
        return card

    def _section_card(self, title: str, subtitle: str) -> tuple[QFrame, QVBoxLayout]:
        card = QFrame()
        card.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.CARD};
                border: 1px solid {Colors.BORDER};
                border-radius: 14px;
            }}
        """)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)

        header = QLabel(title)
        header.setStyleSheet(f"color: {Colors.TEXT}; font-size: 16px; font-weight: 700;")
        layout.addWidget(header)

        sub = QLabel(subtitle)
        sub.setStyleSheet(f"color: {Colors.TEXT_MUTED}; font-size: 12px;")
        layout.addWidget(sub)

        body = QVBoxLayout()
        body.setSpacing(12)
        layout.addLayout(body)
        return card, body

    def refresh(self) -> None:
        """Load current settings into the form."""
        settings = self._controller.get_settings()

        theme_index = self._theme_combo.findData(settings.theme)
        if theme_index >= 0:
            self._theme_combo.setCurrentIndex(theme_index)

        currency_index = self._currency_combo.findData(settings.currency_code)
        if currency_index >= 0:
            self._currency_combo.setCurrentIndex(currency_index)

        self._model_input.set_text(settings.gemini_model)
        self._gemini_key_input.set_text("")
        self._gemini_key_status.setText(
            f"Stored key: {settings.masked_gemini_key()}" if settings.gemini_api_key
            else "No Gemini API key stored."
        )

    def _on_save_theme(self) -> None:
        try:
            theme = self._theme_combo.currentData()
            self._controller.save_theme(theme)
            self._banner.show_success(f"{self._theme_combo.currentText()} theme applied.")
        except Exception as exc:
            self._banner.show_error(str(exc))

    def _on_save_currency(self) -> None:
        try:
            code = self._currency_combo.currentData()
            self._controller.save_currency(code)
            self._banner.show_success(
                f"Currency updated to {self._currency_combo.currentText()}."
            )
        except Exception as exc:
            self._banner.show_error(getattr(exc, "message", str(exc)))

    def _on_save_ai(
        self,
        *,
        clear_gemini: bool = False,
    ) -> None:
        try:
            self._controller.save_ai_settings(
                gemini_api_key=self._gemini_key_input.text().strip(),
                gemini_model=self._model_input.text().strip(),
                clear_gemini_key=clear_gemini,
            )
            self.refresh()
            if clear_gemini:
                self._banner.show_success("API key cleared.")
            else:
                self._banner.show_success("AI settings saved successfully.")
        except Exception as exc:
            self._banner.show_error(getattr(exc, "message", str(exc)))

    def _on_backup(self) -> None:
        default_name = "expenseiq_backup.db"
        filepath, _ = QFileDialog.getSaveFileName(
            self,
            "Backup Database",
            default_name,
            "Database Files (*.db)",
        )
        if not filepath:
            return
        try:
            saved = self._controller.backup_database(filepath)
            self._banner.show_success(f"Database backed up to: {saved}")
        except Exception as exc:
            self._banner.show_error(getattr(exc, "message", str(exc)))

    def _on_restore(self) -> None:
        reply = QMessageBox.warning(
            self,
            "Restore Database",
            "Restoring will replace all current data with the backup.\n\n"
            "Are you sure you want to continue?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return

        filepath, _ = QFileDialog.getOpenFileName(
            self,
            "Restore Database",
            "",
            "Database Files (*.db)",
        )
        if not filepath:
            return

        try:
            self._controller.restore_database(filepath)
            self._banner.show_success(
                "Database restored successfully. Views will refresh automatically."
            )
        except Exception as exc:
            self._banner.show_error(getattr(exc, "message", str(exc)))

    @staticmethod
    def _field_label(text: str) -> QLabel:
        label = QLabel(text)
        label.setFixedWidth(100)
        label.setStyleSheet(f"color: {Colors.TEXT_MUTED}; font-weight: 600;")
        return label

    @staticmethod
    def _input_style() -> str:
        return f"""
            QComboBox {{
                background-color: {Colors.BACKGROUND};
                border: 1px solid {Colors.BORDER};
                border-radius: 8px;
                padding: 8px 14px;
                color: {Colors.TEXT};
            }}
            QComboBox:focus {{ border-color: {Colors.PRIMARY}; }}
        """

    @staticmethod
    def _primary_btn_style() -> str:
        return f"""
            QPushButton {{
                background-color: {Colors.PRIMARY};
                border: none;
                border-radius: 8px;
                color: {Colors.TEXT};
                font-weight: 600;
                padding: 0 18px;
            }}
            QPushButton:hover {{ background-color: {Colors.SIDEBAR_ACTIVE}; }}
        """

    @staticmethod
    def _secondary_btn_style() -> str:
        return f"""
            QPushButton {{
                background-color: {Colors.BACKGROUND};
                border: 1px solid {Colors.BORDER};
                border-radius: 8px;
                color: {Colors.TEXT};
                font-weight: 600;
                padding: 0 14px;
            }}
            QPushButton:hover {{
                border-color: {Colors.PRIMARY};
                background-color: {Colors.HOVER};
            }}
        """

    @staticmethod
    def _danger_btn_style() -> str:
        return f"""
            QPushButton {{
                background-color: {Colors.DANGER};
                border: none;
                border-radius: 8px;
                color: {Colors.TEXT};
                font-weight: 700;
                padding: 0 18px;
            }}
            QPushButton:hover {{ background-color: #B91C1C; }}
        """

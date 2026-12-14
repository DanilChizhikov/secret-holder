from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QLayout,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from secret_holder.ui.ui_context import UiContext
from secret_holder.ui.widgets.factory import WidgetFactory

DIALOG_WIDTH = 420
DIALOG_ICON_SIZE = 38
DIALOG_GLYPH_SIZE = 18


class DialogFrame(QDialog):
    def __init__(self, context: UiContext, window_title: str, parent: QWidget | None = None, width: int = DIALOG_WIDTH) -> None:
        super().__init__(parent)
        self._context = context
        self.factory = WidgetFactory(context)
        self.setWindowTitle(window_title)
        self.setModal(True)
        self.setFixedWidth(width)
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.setSpacing(0)
        outer_layout.setSizeConstraint(QLayout.SizeConstraint.SetFixedSize)
        body = QWidget()
        self.body_layout = QVBoxLayout(body)
        self.body_layout.setContentsMargins(22, 22, 22, 18)
        self.body_layout.setSpacing(0)
        actions_bar = QWidget()
        actions_bar.setObjectName("dialogActions")
        actions_bar.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.actions_layout = QHBoxLayout(actions_bar)
        self.actions_layout.setContentsMargins(18, 13, 18, 13)
        self.actions_layout.setSpacing(8)
        self.actions_layout.addStretch(1)
        outer_layout.addWidget(body)
        outer_layout.addWidget(actions_bar)

    def add_header(self, icon_name: str, title: str, tone: str = "") -> None:
        colors = self._context.colors
        glyph_color = colors.red if tone == "danger" else colors.accent_text
        icon_badge = self.factory.icon_badge(icon_name, "dialogIcon", tone, DIALOG_ICON_SIZE, DIALOG_GLYPH_SIZE, glyph_color)
        icon_badge.setProperty("tone", tone)
        title_label = self.factory.label(title, "dialogTitle", word_wrap=True)
        self.body_layout.addWidget(icon_badge)
        self.body_layout.addSpacing(14)
        self.body_layout.addWidget(title_label)

    def add_text(self, text: str) -> QLabel:
        text_label = self.factory.label(text, "dialogText", word_wrap=True)
        text_label.setTextFormat(Qt.TextFormat.RichText)
        self.body_layout.addSpacing(10)
        self.body_layout.addWidget(text_label)
        return text_label

    def add_action(self, text: str, variant: str = "", is_default: bool = False) -> QPushButton:
        button = self.factory.button(text, variant)
        button.setAutoDefault(False)
        button.setDefault(is_default)
        self.actions_layout.addWidget(button)
        return button

    def add_cancel_action(self, text: str = "Отмена") -> QPushButton:
        button = self.add_action(text, "quiet")
        button.clicked.connect(self.reject)
        return button

    def add_leading_action(self, text: str, variant: str, icon_name: str) -> QPushButton:
        button = self.factory.button(text, variant, icon_name)
        button.setAutoDefault(False)
        self.actions_layout.insertWidget(0, button)
        return button

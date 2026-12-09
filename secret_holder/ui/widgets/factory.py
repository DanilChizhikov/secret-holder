from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import QLabel, QPushButton, QSizePolicy, QToolButton, QWidget

from secret_holder.ui.ui_context import UiContext

BUTTON_ICON_SIZE = 14
ICON_BUTTON_SIZE = 30
ICON_BUTTON_GLYPH = 16


class WidgetFactory:
    def __init__(self, context: UiContext) -> None:
        self._context = context

    def button(self, text: str, variant: str = "", icon_name: str | None = None) -> QPushButton:
        button = QPushButton(text)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        if variant:
            button.setProperty("variant", variant)
        if icon_name:
            self.set_button_icon(button, icon_name, variant)
        return button

    def set_button_icon(self, button: QPushButton, icon_name: str, variant: str) -> None:
        color = self._button_icon_color(variant)
        icon = self._context.icons.icon(icon_name, color, BUTTON_ICON_SIZE)
        icon_size = QSize(BUTTON_ICON_SIZE, BUTTON_ICON_SIZE)
        button.setIcon(icon)
        button.setIconSize(icon_size)

    def icon_button(self, icon_name: str, tooltip: str) -> QToolButton:
        button = QToolButton()
        button.setObjectName("iconButton")
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setFixedSize(ICON_BUTTON_SIZE, ICON_BUTTON_SIZE)
        button.setToolTip(tooltip)
        self.set_icon_button_glyph(button, icon_name)
        return button

    def set_icon_button_glyph(self, button: QToolButton, icon_name: str) -> None:
        icon = self._context.icons.icon(icon_name, self._context.colors.muted, ICON_BUTTON_GLYPH)
        icon_size = QSize(ICON_BUTTON_GLYPH, ICON_BUTTON_GLYPH)
        button.setIcon(icon)
        button.setIconSize(icon_size)

    def label(self, text: str, object_name: str, word_wrap: bool = False) -> QLabel:
        label = QLabel(text)
        label.setObjectName(object_name)
        label.setWordWrap(word_wrap)
        return label

    def icon_badge(self, icon_name: str, object_name: str, kind: str, size: int, glyph_size: int, color: str) -> QLabel:
        badge = QLabel()
        badge.setObjectName(object_name)
        badge.setProperty("kind", kind)
        badge.setFixedSize(size, size)
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        pixmap = self._context.icons.pixmap(icon_name, color, glyph_size)
        badge.setPixmap(pixmap)
        return badge

    def horizontal_spacer(self) -> QWidget:
        spacer = QWidget()
        spacer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        return spacer

    def _button_icon_color(self, variant: str) -> str:
        colors = self._context.colors
        variant_colors = {
            "primary": colors.accent_ink,
            "copied": colors.accent_text,
            "danger": colors.danger_ink,
            "destructive-link": colors.red,
        }
        return variant_colors.get(variant, colors.text_secondary)

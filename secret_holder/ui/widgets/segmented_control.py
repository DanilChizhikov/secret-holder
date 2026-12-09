from dataclasses import dataclass

from PySide6.QtCore import QSize, Signal
from PySide6.QtWidgets import QButtonGroup, QFrame, QHBoxLayout, QPushButton, QWidget

from secret_holder.ui.ui_context import UiContext

SEGMENT_ICON_SIZE = 14


@dataclass(frozen=True)
class SegmentOption:
    value: str
    label: str
    icon_name: str | None = None


class SegmentedControl(QFrame):
    value_changed = Signal(str)

    def __init__(self, context: UiContext, options: list[SegmentOption], selected_value: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("segmented")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(3, 3, 3, 3)
        layout.setSpacing(3)
        self._group = QButtonGroup(self)
        self._group.setExclusive(True)
        self._buttons: dict[str, QPushButton] = {}
        for option in options:
            button = self._create_button(context, option)
            button.setChecked(option.value == selected_value)
            self._group.addButton(button)
            layout.addWidget(button)
            self._buttons[option.value] = button
        self._group.buttonClicked.connect(self._emit_value)

    def value(self) -> str:
        for value, button in self._buttons.items():
            if button.isChecked():
                return value
        return ""

    def set_locked(self, locked: bool) -> None:
        for button in self._buttons.values():
            button.setEnabled(not locked)

    def _create_button(self, context: UiContext, option: SegmentOption) -> QPushButton:
        button = QPushButton(option.label)
        button.setObjectName("segment")
        button.setCheckable(True)
        if option.icon_name:
            icon = context.icons.icon(option.icon_name, context.colors.muted, SEGMENT_ICON_SIZE, context.colors.text)
            icon_size = QSize(SEGMENT_ICON_SIZE, SEGMENT_ICON_SIZE)
            button.setIcon(icon)
            button.setIconSize(icon_size)
        return button

    def _emit_value(self) -> None:
        current_value = self.value()
        self.value_changed.emit(current_value)

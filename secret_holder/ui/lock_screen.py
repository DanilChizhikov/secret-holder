from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QLineEdit, QVBoxLayout, QWidget

from secret_holder.security.pin_policy import MAXIMUM_PIN_LENGTH, MINIMUM_PIN_LENGTH
from secret_holder.ui.dialogs.form_fields import error_label, show_error
from secret_holder.ui.sidebar import WindowDragArea
from secret_holder.ui.ui_context import UiContext
from secret_holder.ui.widgets.factory import WidgetFactory

DRAG_AREA_HEIGHT = 40
LOCK_COLUMN_WIDTH = 280
LOCK_ICON_SIZE = 46
LOCK_GLYPH_SIZE = 22
SETUP_TITLE = "Придумайте PIN-код"
SETUP_TEXT = f"Он понадобится при запуске и после простоя. От {MINIMUM_PIN_LENGTH} до {MAXIMUM_PIN_LENGTH} цифр."
UNLOCK_TITLE = "Secret Holder заблокирован"
UNLOCK_TEXT = "Введите PIN-код, чтобы открыть записи."
UNLOCK_WITH_BIOMETRICS_TEXT = "Приложите палец к Touch ID или введите PIN-код."


class LockScreen(QWidget):
    pin_created = Signal(str, str)
    pin_entered = Signal(str)
    biometric_requested = Signal()

    def __init__(self, context: UiContext, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._factory = WidgetFactory(context)
        self._is_setup = False
        self.setObjectName("pageCanvas")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.setSpacing(0)
        drag_area = WindowDragArea()
        drag_area.setFixedHeight(DRAG_AREA_HEIGHT)
        column = self._build_column(context)
        outer_layout.addWidget(drag_area)
        outer_layout.addStretch(1)
        outer_layout.addWidget(column, 0, Qt.AlignmentFlag.AlignHCenter)
        outer_layout.addStretch(2)

    def show_setup(self) -> None:
        self._is_setup = True
        self._title_label.setText(SETUP_TITLE)
        self._text_label.setText(SETUP_TEXT)
        self._confirmation_input.show()
        self._submit_button.setText("Сохранить PIN-код")
        self._biometric_button.hide()
        self._reset_fields()

    def show_unlock(self, biometric_available: bool) -> None:
        self._is_setup = False
        self._title_label.setText(UNLOCK_TITLE)
        self._text_label.setText(UNLOCK_WITH_BIOMETRICS_TEXT if biometric_available else UNLOCK_TEXT)
        self._confirmation_input.hide()
        self._submit_button.setText("Разблокировать")
        self._biometric_button.setVisible(biometric_available)
        self._reset_fields()

    def show_error(self, message: str) -> None:
        show_error(self._error_label, message)
        self._pin_input.clear()
        self._confirmation_input.clear()
        self._pin_input.setFocus()

    def focus_pin(self) -> None:
        self._pin_input.setFocus()

    def _build_column(self, context: UiContext) -> QWidget:
        column = QWidget()
        column.setFixedWidth(LOCK_COLUMN_WIDTH)
        layout = QVBoxLayout(column)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        icon_badge = self._factory.icon_badge("lock", "emptyIcon", "", LOCK_ICON_SIZE, LOCK_GLYPH_SIZE, context.colors.accent_text)
        self._title_label = self._factory.label("", "emptyTitle")
        self._title_label.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        self._text_label = self._factory.label("", "emptyText", word_wrap=True)
        self._text_label.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        self._pin_input = self._pin_field("PIN-код")
        self._confirmation_input = self._pin_field("Повторите PIN-код")
        self._error_label = error_label(self._factory)
        self._error_label.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        self._submit_button = self._factory.button("", "primary")
        self._submit_button.clicked.connect(self._submit)
        self._biometric_button = self._factory.button("Использовать Touch ID", "quiet")
        self._biometric_button.clicked.connect(self.biometric_requested.emit)
        self._pin_input.returnPressed.connect(self._advance_from_pin)
        self._confirmation_input.returnPressed.connect(self._submit)
        layout.addWidget(icon_badge, 0, Qt.AlignmentFlag.AlignHCenter)
        layout.addSpacing(14)
        layout.addWidget(self._title_label)
        layout.addSpacing(6)
        layout.addWidget(self._text_label)
        layout.addSpacing(18)
        layout.addWidget(self._pin_input)
        layout.addSpacing(8)
        layout.addWidget(self._confirmation_input)
        layout.addSpacing(8)
        layout.addWidget(self._error_label)
        layout.addSpacing(10)
        layout.addWidget(self._submit_button)
        layout.addSpacing(6)
        layout.addWidget(self._biometric_button)
        return column

    @staticmethod
    def _pin_field(placeholder: str) -> QLineEdit:
        line_edit = QLineEdit()
        line_edit.setEchoMode(QLineEdit.EchoMode.Password)
        line_edit.setPlaceholderText(placeholder)
        line_edit.setMaxLength(MAXIMUM_PIN_LENGTH)
        line_edit.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        return line_edit

    def _reset_fields(self) -> None:
        self._pin_input.clear()
        self._confirmation_input.clear()
        show_error(self._error_label, "")
        self._pin_input.setFocus()

    def _advance_from_pin(self) -> None:
        if self._is_setup and not self._confirmation_input.text():
            self._confirmation_input.setFocus()
            return
        self._submit()

    def _submit(self) -> None:
        pin = self._pin_input.text()
        if self._is_setup:
            confirmation = self._confirmation_input.text()
            self.pin_created.emit(pin, confirmation)
            return
        self.pin_entered.emit(pin)

from collections.abc import Callable

from PySide6.QtWidgets import QLineEdit, QVBoxLayout, QWidget

from secret_holder.security.pin_policy import MAXIMUM_PIN_LENGTH, MINIMUM_PIN_LENGTH
from secret_holder.ui.dialogs.dialog_frame import DialogFrame
from secret_holder.ui.dialogs.form_fields import error_label, labeled_field, show_error
from secret_holder.ui.ui_context import UiContext

ChangePinHandler = Callable[[str, str], str | None]


class ChangePinDialog(DialogFrame):
    def __init__(self, context: UiContext, on_change: ChangePinHandler, parent: QWidget | None = None) -> None:
        super().__init__(context, "Смена PIN-кода", parent)
        self._on_change = on_change
        self.add_header("key", "Новый PIN-код")
        self.add_text("Старый PIN-код перестанет подходить сразу после сохранения. Touch ID продолжит работать.")
        form_layout = QVBoxLayout()
        form_layout.setContentsMargins(0, 16, 0, 0)
        form_layout.setSpacing(13)
        self._pin_input = self._pin_field()
        self._confirmation_input = self._pin_field()
        pin_hint = f"От {MINIMUM_PIN_LENGTH} до {MAXIMUM_PIN_LENGTH} цифр."
        pin_field = labeled_field(self.factory, "PIN-код", self._pin_input)
        confirmation_field = labeled_field(self.factory, "Повторите PIN-код", self._confirmation_input, pin_hint)
        self._error_label = error_label(self.factory)
        form_layout.addWidget(pin_field)
        form_layout.addWidget(confirmation_field)
        form_layout.addWidget(self._error_label)
        self.body_layout.addLayout(form_layout)
        self.add_cancel_action()
        save_button = self.add_action("Сохранить", "primary", is_default=True)
        save_button.clicked.connect(self._submit)
        self._pin_input.setFocus()

    @staticmethod
    def _pin_field() -> QLineEdit:
        line_edit = QLineEdit()
        line_edit.setEchoMode(QLineEdit.EchoMode.Password)
        line_edit.setMaxLength(MAXIMUM_PIN_LENGTH)
        return line_edit

    def _submit(self) -> None:
        pin = self._pin_input.text()
        confirmation = self._confirmation_input.text()
        error_message = self._on_change(pin, confirmation)
        if error_message is None:
            self.accept()
            return
        show_error(self._error_label, error_message)

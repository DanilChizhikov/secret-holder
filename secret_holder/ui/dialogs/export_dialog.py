from collections.abc import Callable

from PySide6.QtWidgets import QLineEdit, QVBoxLayout, QWidget

from secret_holder.transfer.password_policy import MINIMUM_PASSWORD_LENGTH
from secret_holder.ui.dialogs.dialog_frame import DialogFrame
from secret_holder.ui.dialogs.form_fields import error_label, labeled_field, show_error
from secret_holder.ui.plural import plural
from secret_holder.ui.ui_context import UiContext

ExportHandler = Callable[[str, str], str | None]


class ExportDialog(DialogFrame):
    def __init__(self, context: UiContext, entry_count: int, on_export: ExportHandler, parent: QWidget | None = None) -> None:
        super().__init__(context, "Экспорт записей", parent)
        self._on_export = on_export
        self.add_header("upload", "Экспорт записей")
        count_text = plural(entry_count, "запись", "записи", "записей")
        self.add_text(f"В файл попадут <b>{count_text}</b> вместе со значениями секретов. Файл шифруется паролем, без него его не открыть.")
        form_layout = QVBoxLayout()
        form_layout.setContentsMargins(0, 16, 0, 0)
        form_layout.setSpacing(13)
        self._password_input = self._password_field()
        self._confirmation_input = self._password_field()
        password_hint = f"Минимум {MINIMUM_PASSWORD_LENGTH} символов. Пароль нигде не сохраняется."
        password_field = labeled_field(self.factory, "Пароль для файла", self._password_input)
        confirmation_field = labeled_field(self.factory, "Повторите пароль", self._confirmation_input, password_hint)
        self._error_label = error_label(self.factory)
        form_layout.addWidget(password_field)
        form_layout.addWidget(confirmation_field)
        form_layout.addWidget(self._error_label)
        self.body_layout.addLayout(form_layout)
        self.add_cancel_action()
        export_button = self.add_action("Выбрать место и сохранить…", "primary", is_default=True)
        export_button.clicked.connect(self._submit)
        self._password_input.setFocus()

    @staticmethod
    def _password_field() -> QLineEdit:
        line_edit = QLineEdit()
        line_edit.setEchoMode(QLineEdit.EchoMode.Password)
        return line_edit

    def _submit(self) -> None:
        password = self._password_input.text()
        confirmation = self._confirmation_input.text()
        error_message = self._on_export(password, confirmation)
        if error_message is None:
            self.accept()
            return
        show_error(self._error_label, error_message)

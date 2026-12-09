from PySide6.QtWidgets import QWidget

from secret_holder.ui.dialogs.dialog_frame import DialogFrame
from secret_holder.ui.ui_context import UiContext


class ConfirmDialog(DialogFrame):
    def __init__(self, context: UiContext, title: str, text: str, confirm_text: str, keep_text: str = "Отмена", parent: QWidget | None = None) -> None:
        super().__init__(context, title, parent)
        self.add_header("trash", title, "danger")
        self.add_text(text)
        keep_button = self.add_cancel_action(keep_text)
        keep_button.setDefault(True)
        confirm_button = self.add_action(confirm_text, "danger")
        confirm_button.clicked.connect(self.accept)

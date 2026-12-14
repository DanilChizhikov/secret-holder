from PySide6.QtWidgets import QWidget

from secret_holder.security.pin_policy import PinPolicy
from secret_holder.security.pin_store import PinStore
from secret_holder.storage.errors import VaultError
from secret_holder.ui.dialogs.change_pin_dialog import ChangePinDialog
from secret_holder.ui.notifier import Notifier
from secret_holder.ui.ui_context import UiContext


class PinActions:
    def __init__(self, pin_store: PinStore, policy: PinPolicy, context: UiContext) -> None:
        self._pin_store = pin_store
        self._policy = policy
        self._context = context
        self._dialog_parent: QWidget | None = None
        self._notifier: Notifier | None = None

    def attach(self, dialog_parent: QWidget, notifier: Notifier) -> None:
        self._dialog_parent = dialog_parent
        self._notifier = notifier

    def change_pin(self) -> None:
        dialog = ChangePinDialog(self._context, self._save_new_pin, self._dialog_parent)
        if dialog.exec() == ChangePinDialog.DialogCode.Accepted and self._notifier is not None:
            self._notifier.show_message("PIN-код изменён")

    def _save_new_pin(self, pin: str, confirmation: str) -> str | None:
        error_message = self._policy.check_new_pin(pin, confirmation)
        if error_message:
            return error_message
        try:
            self._pin_store.save(pin)
        except VaultError as error:
            return str(error)
        return None

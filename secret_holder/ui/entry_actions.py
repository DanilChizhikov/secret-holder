from collections.abc import Callable

from PySide6.QtCore import QObject, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QWidget

from secret_holder.domain.entry import Entry, EntryKind
from secret_holder.domain.entry_builder import EntryBuilder
from secret_holder.domain.entry_form import EntryFormData
from secret_holder.domain.entry_form_validator import EntryFormValidator
from secret_holder.domain.tags import count_tags
from secret_holder.services.entry_copier import EntryCopier
from secret_holder.storage.errors import VaultError
from secret_holder.storage.vault import Vault
from secret_holder.ui.dialogs.confirm_dialog import ConfirmDialog
from secret_holder.ui.dialogs.entry_dialog import EntryDialog, EntrySuggestions
from secret_holder.ui.notifier import Notifier
from secret_holder.ui.ui_context import UiContext
from secret_holder.ui.vault_events import VaultEvents


class EntryActions(QObject):
    def __init__(
        self,
        vault: Vault,
        copier: EntryCopier,
        events: VaultEvents,
        context: UiContext,
        builder: EntryBuilder,
        validator: EntryFormValidator,
    ) -> None:
        super().__init__()
        self._vault = vault
        self._copier = copier
        self._events = events
        self._context = context
        self._builder = builder
        self._validator = validator
        self._notifier: Notifier | None = None
        self._dialog_parent: QWidget | None = None

    def attach(self, dialog_parent: QWidget, notifier: Notifier) -> None:
        self._dialog_parent = dialog_parent
        self._notifier = notifier

    def copy(self, entry_id: str) -> bool:
        try:
            entry = self._copier.copy(entry_id)
        except VaultError as error:
            self._notify(str(error), is_error=True)
            return False
        self._notify(f"Скопировано: {entry.title}")
        return True

    def read_secret(self, entry_id: str) -> str | None:
        try:
            return self._vault.read_secret(entry_id)
        except VaultError as error:
            self._notify(str(error), is_error=True)
            return None

    def open_link(self, entry_id: str) -> None:
        entry = self._vault.get_entry(entry_id)
        if entry is None or not entry.url:
            return
        url = QUrl(entry.url)
        QDesktopServices.openUrl(url)

    def copy_usage_name(self, name: str) -> None:
        self._copier.copy_usage_name(name)
        self._notify(f"Скопировано имя: {name}")

    def open_address(self, address: str) -> None:
        if not address:
            return
        url = QUrl(address)
        QDesktopServices.openUrl(url)

    def add_entry(self, default_kind: EntryKind) -> None:
        self._open_dialog(None, default_kind)

    def edit_entry(self, entry_id: str) -> None:
        entry = self._vault.get_entry(entry_id)
        if entry is not None:
            self._open_dialog(entry, entry.kind)

    def _open_dialog(self, existing: Entry | None, default_kind: EntryKind) -> None:
        entries = self._vault.list_entries()
        known_tags = [tag for tag, _ in count_tags(entries)]
        known_targets = sorted({usage.target for entry in entries for usage in entry.usages}, key=str.casefold)
        suggestions = EntrySuggestions(known_tags, known_targets)
        submit_handler = self._make_submit_handler(existing)
        delete_handler = self._make_delete_handler(existing) if existing else None
        dialog = EntryDialog(self._context, existing, default_kind, suggestions, submit_handler, delete_handler, self._dialog_parent)
        dialog.exec()
        if dialog.was_deleted and existing is not None:
            self._notify(f"Удалено: {existing.title}")

    def _make_submit_handler(self, existing: Entry | None) -> Callable[[EntryFormData], str | None]:
        def submit(form: EntryFormData) -> str | None:
            error_message = self._validator.validate(form, is_new=existing is None)
            if error_message:
                return error_message
            entry = self._builder.update(existing, form) if existing else self._builder.create(form)
            secret_value = form.secret_value.strip() or None
            try:
                self._vault.save(entry, secret_value)
            except VaultError as error:
                return str(error)
            self._events.changed.emit()
            message = f"Сохранено: {entry.title}" if existing else f"Добавлено: {entry.title}"
            self._notify(message)
            return None

        return submit

    def _make_delete_handler(self, entry: Entry) -> Callable[[], bool]:
        def delete() -> bool:
            if not self._confirm_delete(entry):
                return False
            try:
                self._vault.delete(entry.id)
            except VaultError as error:
                self._notify(str(error), is_error=True)
                return False
            self._events.changed.emit()
            return True

        return delete

    def _confirm_delete(self, entry: Entry) -> bool:
        if entry.is_secret:
            text = "Значение будет удалено из Связки ключей macOS. Если копии нет в резервном файле, восстановить его не получится."
        else:
            text = "Ссылка исчезнет из списка и из меню в строке меню."
        title = f"Удалить «{entry.title}»?"
        dialog = ConfirmDialog(self._context, title, text, "Удалить", "Оставить", self._dialog_parent)
        return dialog.exec() == ConfirmDialog.DialogCode.Accepted

    def _notify(self, text: str, is_error: bool = False) -> None:
        if self._notifier is not None:
            self._notifier.show_message(text, is_error)

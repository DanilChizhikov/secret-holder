from datetime import date
from pathlib import Path

from PySide6.QtCore import QObject
from PySide6.QtWidgets import QFileDialog, QWidget

from secret_holder.storage.errors import VaultError
from secret_holder.storage.vault import Vault
from secret_holder.transfer.backup_service import BackupService, ImportStrategy
from secret_holder.transfer.errors import BackupError, InvalidBackupPasswordError
from secret_holder.transfer.password_policy import BackupPasswordPolicy
from secret_holder.ui.dialogs.export_dialog import ExportDialog
from secret_holder.ui.dialogs.import_dialog import ImportDialog
from secret_holder.ui.notifier import Notifier
from secret_holder.ui.plural import plural
from secret_holder.ui.ui_context import UiContext
from secret_holder.ui.vault_events import VaultEvents

BACKUP_SUFFIX = ".shbackup"
BACKUP_FILE_FILTER = "Резервная копия Secret Holder (*.shbackup)"
KEEP_DIALOG_OPEN = ""


class BackupActions(QObject):
    def __init__(self, vault: Vault, service: BackupService, policy: BackupPasswordPolicy, events: VaultEvents, context: UiContext) -> None:
        super().__init__()
        self._vault = vault
        self._service = service
        self._policy = policy
        self._events = events
        self._context = context
        self._dialog_parent: QWidget | None = None
        self._notifier: Notifier | None = None

    def attach(self, dialog_parent: QWidget, notifier: Notifier) -> None:
        self._dialog_parent = dialog_parent
        self._notifier = notifier

    def export_entries(self) -> None:
        entries = self._vault.list_entries()
        if not entries:
            self._notify("Экспортировать пока нечего", is_error=True)
            return
        dialog = ExportDialog(self._context, len(entries), self._export, self._dialog_parent)
        dialog.exec()

    def import_entries(self) -> None:
        dialog = ImportDialog(self._context, self._import, self._dialog_parent)
        dialog.exec()

    def _export(self, password: str, confirmation: str) -> str | None:
        policy_error = self._policy.check_new_password(password, confirmation)
        if policy_error:
            return policy_error
        target_path = self._ask_export_path()
        if target_path is None:
            return KEEP_DIALOG_OPEN
        try:
            exported_count = self._service.export_to(target_path, password)
        except (VaultError, BackupError, OSError) as error:
            return f"Не удалось сохранить файл: {error}"
        count_text = plural(exported_count, "запись", "записи", "записей")
        self._notify(f"Экспортировано {count_text} в {target_path.name}")
        return None

    def _import(self, path: Path, password: str, strategy: ImportStrategy) -> str | None:
        try:
            result = self._service.import_from(path, password, strategy)
        except InvalidBackupPasswordError:
            return "Пароль не подходит к этому файлу. Проверьте раскладку и попробуйте снова."
        except (VaultError, BackupError, OSError) as error:
            return str(error)
        self._events.changed.emit()
        imported_text = plural(result.imported, "запись", "записи", "записей")
        self._notify(f"Импортировано {imported_text}, пропущено {result.skipped}")
        return None

    def _ask_export_path(self) -> Path | None:
        today_text = date.today().isoformat()
        default_path = Path.home() / f"secret-holder-{today_text}{BACKUP_SUFFIX}"
        default_path_text = str(default_path)
        file_name, _ = QFileDialog.getSaveFileName(self._dialog_parent, "Сохранить резервную копию", default_path_text, BACKUP_FILE_FILTER)
        if not file_name:
            return None
        chosen_path = Path(file_name)
        return chosen_path if chosen_path.suffix == BACKUP_SUFFIX else chosen_path.with_name(chosen_path.name + BACKUP_SUFFIX)

    def _notify(self, text: str, is_error: bool = False) -> None:
        if self._notifier is not None:
            self._notifier.show_message(text, is_error)

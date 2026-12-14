from secret_holder.domain.entry import Entry
from secret_holder.services.clipboard_writer import ClipboardWriter
from secret_holder.storage.errors import EntryNotFoundError
from secret_holder.storage.vault import Vault


class EntryCopier:
    def __init__(self, vault: Vault, clipboard_writer: ClipboardWriter) -> None:
        self._vault = vault
        self._clipboard_writer = clipboard_writer

    def copy(self, entry_id: str) -> Entry:
        entry = self._vault.get_entry(entry_id)
        if entry is None:
            raise EntryNotFoundError(f"Запись {entry_id} не найдена")
        text = self._vault.read_secret(entry_id) if entry.is_secret else entry.url
        self._clipboard_writer.write(text, entry.is_secret)
        return entry

    def copy_usage_name(self, name: str) -> None:
        self._clipboard_writer.write(name, False)

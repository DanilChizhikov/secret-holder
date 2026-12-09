from dataclasses import replace

from secret_holder.domain.entry import Entry
from secret_holder.domain.secret_mask import mask_secret
from secret_holder.storage.errors import (
    EntryNotFoundError,
    MissingSecretValueError,
    SecretNotFoundError,
    VaultError,
)
from secret_holder.storage.metadata_store import MetadataStore
from secret_holder.storage.secret_store import SecretStore


class LocalVault:
    def __init__(self, metadata_store: MetadataStore, secret_store: SecretStore) -> None:
        self._metadata_store = metadata_store
        self._secret_store = secret_store
        loaded_entries = metadata_store.load()
        self._entries = {entry.id: entry for entry in loaded_entries}

    def list_entries(self) -> list[Entry]:
        return sorted(self._entries.values(), key=lambda entry: entry.title.casefold())

    def get_entry(self, entry_id: str) -> Entry | None:
        return self._entries.get(entry_id)

    def save(self, entry: Entry, secret_value: str | None = None) -> None:
        previous_entry = self._entries.get(entry.id)
        if entry.is_secret:
            self._store_secret(entry, previous_entry, secret_value)
            secret_hint = self._resolve_secret_hint(previous_entry, secret_value)
            entry = replace(entry, secret_hint=secret_hint)
        elif previous_entry is not None and previous_entry.is_secret:
            self._secret_store.delete(entry.id)
        updated_entries = dict(self._entries)
        updated_entries[entry.id] = entry
        self._persist(updated_entries)

    def read_secret(self, entry_id: str) -> str:
        entry = self._require_entry(entry_id)
        if not entry.is_secret:
            raise VaultError(f"«{entry.title}» не является секретом")
        secret_value = self._secret_store.read(entry_id)
        if secret_value is None:
            raise SecretNotFoundError(f"Значение «{entry.title}» не найдено в Связке ключей")
        return secret_value

    def delete(self, entry_id: str) -> None:
        entry = self._require_entry(entry_id)
        if entry.is_secret:
            self._secret_store.delete(entry_id)
        updated_entries = dict(self._entries)
        del updated_entries[entry_id]
        self._persist(updated_entries)

    def _store_secret(self, entry: Entry, previous_entry: Entry | None, secret_value: str | None) -> None:
        if secret_value is not None:
            self._secret_store.write(entry.id, secret_value)
            return
        if previous_entry is None or not previous_entry.is_secret:
            raise MissingSecretValueError(f"Для «{entry.title}» нужно значение секрета")

    @staticmethod
    def _resolve_secret_hint(previous_entry: Entry | None, secret_value: str | None) -> str:
        if secret_value is not None:
            return mask_secret(secret_value)
        return previous_entry.secret_hint if previous_entry is not None else ""

    def _require_entry(self, entry_id: str) -> Entry:
        entry = self._entries.get(entry_id)
        if entry is None:
            raise EntryNotFoundError(f"Запись {entry_id} не найдена")
        return entry

    def _persist(self, entries: dict[str, Entry]) -> None:
        entry_list = list(entries.values())
        self._metadata_store.save(entry_list)
        self._entries = entries

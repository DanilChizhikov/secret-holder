from datetime import datetime, timezone
from pathlib import Path

from secret_holder.domain.entry import Entry, EntryKind
from secret_holder.domain.entry_serializer import EntrySerializer
from secret_holder.storage.atomic_file_writer import AtomicFileWriter
from secret_holder.storage.errors import SecretAccessError
from secret_holder.storage.local_vault import LocalVault
from secret_holder.storage.metadata_store import MetadataStore

FIXED_MOMENT = datetime(2026, 12, 9, 12, 0, tzinfo=timezone.utc)


class InMemorySecretStore:
    def __init__(self) -> None:
        self.values: dict[str, str] = {}
        self.is_locked = False

    def read(self, key: str) -> str | None:
        self._ensure_unlocked()
        return self.values.get(key)

    def write(self, key: str, value: str) -> None:
        self._ensure_unlocked()
        self.values[key] = value

    def delete(self, key: str) -> None:
        self._ensure_unlocked()
        self.values.pop(key, None)

    def _ensure_unlocked(self) -> None:
        if self.is_locked:
            raise SecretAccessError("locked")


class RecordingClipboardWriter:
    def __init__(self) -> None:
        self.writes: list[tuple[str, bool]] = []

    def write(self, text: str, concealed: bool) -> None:
        self.writes.append((text, concealed))


def make_secret(entry_id: str = "gh", title: str = "GitHub", tags: tuple[str, ...] = ("git",), username: str = "dev") -> Entry:
    return Entry(id=entry_id, kind=EntryKind.SECRET, title=title, created_at=FIXED_MOMENT, updated_at=FIXED_MOMENT, tags=tags, username=username)


def make_link(entry_id: str = "pulls", title: str = "Pull requests", url: str = "https://github.com/pulls", tags: tuple[str, ...] = ("git",)) -> Entry:
    return Entry(id=entry_id, kind=EntryKind.LINK, title=title, created_at=FIXED_MOMENT, updated_at=FIXED_MOMENT, tags=tags, url=url)


def make_metadata_store(directory: Path) -> MetadataStore:
    serializer = EntrySerializer()
    file_writer = AtomicFileWriter()
    entries_file = directory / "entries.json"
    return MetadataStore(entries_file, serializer, file_writer)


def make_vault(directory: Path, secret_store: InMemorySecretStore) -> LocalVault:
    metadata_store = make_metadata_store(directory)
    return LocalVault(metadata_store, secret_store)

import json
from dataclasses import asdict, dataclass, replace
from enum import StrEnum
from pathlib import Path

from secret_holder.storage.atomic_file_writer import AtomicFileWriter


class StorageBackend(StrEnum):
    LOCAL = "local"
    REMOTE = "remote"


AUTO_LOCK_MINUTE_OPTIONS = (1, 5, 15, 60)
DEFAULT_AUTO_LOCK_MINUTES = 5


@dataclass(frozen=True)
class AppSettings:
    storage_backend: StorageBackend = StorageBackend.LOCAL
    auto_lock_minutes: int = DEFAULT_AUTO_LOCK_MINUTES


class SettingsStore:
    def __init__(self, file_path: Path, file_writer: AtomicFileWriter) -> None:
        self._file_path = file_path
        self._file_writer = file_writer

    def load(self) -> AppSettings:
        defaults = AppSettings()
        if not self._file_path.exists():
            return defaults
        try:
            raw_text = self._file_path.read_text(encoding="utf-8")
            document = json.loads(raw_text)
            storage_backend = StorageBackend(document.get("storage_backend", defaults.storage_backend))
            auto_lock_minutes = document.get("auto_lock_minutes", defaults.auto_lock_minutes)
        except (OSError, ValueError, AttributeError):
            return defaults
        if auto_lock_minutes not in AUTO_LOCK_MINUTE_OPTIONS or isinstance(auto_lock_minutes, bool):
            auto_lock_minutes = defaults.auto_lock_minutes
        return replace(defaults, storage_backend=storage_backend, auto_lock_minutes=auto_lock_minutes)

    def save(self, settings: AppSettings) -> None:
        document = asdict(settings)
        encoded_document = json.dumps(document, indent=2).encode("utf-8")
        self._file_writer.write(self._file_path, encoded_document)

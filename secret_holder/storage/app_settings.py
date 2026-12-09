import json
from dataclasses import asdict, dataclass, replace
from enum import StrEnum
from pathlib import Path

from secret_holder.storage.atomic_file_writer import AtomicFileWriter


class StorageBackend(StrEnum):
    LOCAL = "local"
    REMOTE = "remote"


@dataclass(frozen=True)
class AppSettings:
    storage_backend: StorageBackend = StorageBackend.LOCAL
    show_menu_bar_icon: bool = True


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
            show_menu_bar_icon = bool(document.get("show_menu_bar_icon", defaults.show_menu_bar_icon))
        except (OSError, ValueError, AttributeError):
            return defaults
        return replace(defaults, storage_backend=storage_backend, show_menu_bar_icon=show_menu_bar_icon)

    def save(self, settings: AppSettings) -> None:
        document = asdict(settings)
        encoded_document = json.dumps(document, indent=2).encode("utf-8")
        self._file_writer.write(self._file_path, encoded_document)

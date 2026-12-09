import json
from pathlib import Path

from secret_holder.domain.entry import Entry
from secret_holder.domain.entry_serializer import EntryFormatError, EntrySerializer
from secret_holder.storage.atomic_file_writer import AtomicFileWriter
from secret_holder.storage.errors import MetadataCorruptedError

FORMAT_VERSION = 1


class MetadataStore:
    def __init__(self, file_path: Path, serializer: EntrySerializer, file_writer: AtomicFileWriter) -> None:
        self._file_path = file_path
        self._serializer = serializer
        self._file_writer = file_writer

    def load(self) -> list[Entry]:
        if not self._file_path.exists():
            return []
        try:
            raw_text = self._file_path.read_text(encoding="utf-8")
            document = json.loads(raw_text)
            raw_entries = document["entries"]
            return [self._serializer.from_dict(raw_entry) for raw_entry in raw_entries]
        except (OSError, ValueError, KeyError, TypeError, EntryFormatError) as error:
            raise MetadataCorruptedError(f"Не удалось прочитать {self._file_path}: {error}") from error

    def save(self, entries: list[Entry]) -> None:
        serialized_entries = [self._serializer.to_dict(entry) for entry in entries]
        document = {"version": FORMAT_VERSION, "entries": serialized_entries}
        encoded_document = json.dumps(document, ensure_ascii=False, indent=2).encode("utf-8")
        self._file_writer.write(self._file_path, encoded_document)

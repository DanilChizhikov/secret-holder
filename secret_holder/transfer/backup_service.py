import json
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from typing import Any

from secret_holder.domain.entry import Entry
from secret_holder.domain.entry_serializer import EntryFormatError, EntrySerializer
from secret_holder.storage.atomic_file_writer import AtomicFileWriter
from secret_holder.storage.vault import Vault
from secret_holder.transfer.backup_cipher import BackupCipher
from secret_holder.transfer.errors import BackupFormatError

SECRET_FIELD = "secret"


class ImportStrategy(StrEnum):
    SKIP_EXISTING = "skip"
    REPLACE_EXISTING = "replace"


@dataclass(frozen=True)
class ImportResult:
    imported: int
    skipped: int


@dataclass(frozen=True)
class BackupRecord:
    entry: Entry
    secret_value: str | None


class BackupService:
    def __init__(self, vault: Vault, cipher: BackupCipher, serializer: EntrySerializer, file_writer: AtomicFileWriter) -> None:
        self._vault = vault
        self._cipher = cipher
        self._serializer = serializer
        self._file_writer = file_writer

    def export_to(self, path: Path, password: str) -> int:
        entries = self._vault.list_entries()
        records = [self._serialize_record(entry) for entry in entries]
        payload = json.dumps({"entries": records}, ensure_ascii=False).encode("utf-8")
        encrypted_payload = self._cipher.encrypt(payload, password)
        self._file_writer.write(path, encrypted_payload)
        return len(records)

    def import_from(self, path: Path, password: str, strategy: ImportStrategy) -> ImportResult:
        encrypted_payload = path.read_bytes()
        payload = self._cipher.decrypt(encrypted_payload, password)
        records = self._parse_records(payload)
        imported = 0
        skipped = 0
        for record in records:
            already_exists = self._vault.get_entry(record.entry.id) is not None
            if already_exists and strategy is ImportStrategy.SKIP_EXISTING:
                skipped += 1
                continue
            self._vault.save(record.entry, record.secret_value)
            imported += 1
        return ImportResult(imported, skipped)

    def _serialize_record(self, entry: Entry) -> dict[str, Any]:
        record = self._serializer.to_dict(entry)
        record[SECRET_FIELD] = self._vault.read_secret(entry.id) if entry.is_secret else None
        return record

    def _parse_records(self, payload: bytes) -> list[BackupRecord]:
        try:
            document = json.loads(payload)
            raw_records = document["entries"]
            return [self._parse_record(raw_record) for raw_record in raw_records]
        except (ValueError, KeyError, TypeError, EntryFormatError) as error:
            raise BackupFormatError(f"Содержимое резервной копии повреждено: {error}") from error

    def _parse_record(self, raw_record: dict[str, Any]) -> BackupRecord:
        entry = self._serializer.from_dict(raw_record)
        secret_value = raw_record.get(SECRET_FIELD)
        if entry.is_secret and not isinstance(secret_value, str):
            raise ValueError(f"у секрета «{entry.title}» нет значения")
        return BackupRecord(entry, secret_value if entry.is_secret else None)

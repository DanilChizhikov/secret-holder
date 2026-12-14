from datetime import date, datetime
from typing import Any

from secret_holder.domain.entry import Entry, EntryKind
from secret_holder.domain.secret_usage import SecretUsage, UsageKind


class EntryFormatError(ValueError):
    pass


class EntrySerializer:
    def to_dict(self, entry: Entry) -> dict[str, Any]:
        expires_on = entry.expires_on.isoformat() if entry.expires_on else None
        created_at = entry.created_at.isoformat()
        updated_at = entry.updated_at.isoformat()
        usages = [self._usage_to_dict(usage) for usage in entry.usages]
        return {
            "id": entry.id,
            "kind": entry.kind.value,
            "title": entry.title,
            "tags": list(entry.tags),
            "username": entry.username,
            "url": entry.url,
            "note": entry.note,
            "expires_on": expires_on,
            "secret_hint": entry.secret_hint,
            "usages": usages,
            "created_at": created_at,
            "updated_at": updated_at,
        }

    def from_dict(self, data: Any) -> Entry:
        if not isinstance(data, dict):
            raise EntryFormatError("Запись должна быть объектом")
        try:
            return self._build_entry(data)
        except (KeyError, TypeError, ValueError) as error:
            raise EntryFormatError(f"Некорректная запись: {error}") from error

    def _build_entry(self, data: dict[str, Any]) -> Entry:
        entry_id = self._require_text(data, "id")
        title = self._require_text(data, "title")
        kind = EntryKind(data["kind"])
        tags = tuple(str(tag) for tag in data.get("tags", []))
        raw_expires_on = data.get("expires_on")
        expires_on = date.fromisoformat(raw_expires_on) if raw_expires_on else None
        created_at = datetime.fromisoformat(data["created_at"])
        updated_at = datetime.fromisoformat(data["updated_at"])
        username = str(data.get("username", ""))
        url = str(data.get("url", ""))
        note = str(data.get("note", ""))
        secret_hint = str(data.get("secret_hint", ""))
        raw_usages = data.get("usages", [])
        usages = self._build_usages(raw_usages)
        return Entry(
            id=entry_id,
            kind=kind,
            title=title,
            created_at=created_at,
            updated_at=updated_at,
            tags=tags,
            username=username,
            url=url,
            note=note,
            expires_on=expires_on,
            secret_hint=secret_hint,
            usages=usages,
        )

    def _build_usages(self, raw_usages: Any) -> tuple[SecretUsage, ...]:
        if not isinstance(raw_usages, list):
            raise ValueError("поле usages должно быть списком")
        return tuple(self._build_usage(raw_usage) for raw_usage in raw_usages)

    def _build_usage(self, raw_usage: Any) -> SecretUsage:
        if not isinstance(raw_usage, dict):
            raise ValueError("место использования должно быть объектом")
        kind = UsageKind(raw_usage["kind"])
        target = self._require_text(raw_usage, "target")
        name = self._require_text(raw_usage, "name")
        return SecretUsage(kind=kind, target=target, name=name)

    @staticmethod
    def _usage_to_dict(usage: SecretUsage) -> dict[str, str]:
        return {"kind": usage.kind.value, "target": usage.target, "name": usage.name}

    @staticmethod
    def _require_text(data: dict[str, Any], key: str) -> str:
        value = data[key]
        if not isinstance(value, str) or not value:
            raise ValueError(f"поле {key} пустое")
        return value

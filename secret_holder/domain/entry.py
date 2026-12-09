from dataclasses import dataclass
from datetime import date, datetime
from enum import StrEnum


class EntryKind(StrEnum):
    SECRET = "secret"
    LINK = "link"


@dataclass(frozen=True)
class Entry:
    id: str
    kind: EntryKind
    title: str
    created_at: datetime
    updated_at: datetime
    tags: tuple[str, ...] = ()
    username: str = ""
    url: str = ""
    note: str = ""
    expires_on: date | None = None
    secret_hint: str = ""

    @property
    def is_secret(self) -> bool:
        return self.kind is EntryKind.SECRET

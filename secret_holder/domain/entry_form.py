from dataclasses import dataclass
from datetime import date

from secret_holder.domain.entry import EntryKind
from secret_holder.domain.secret_usage import SecretUsage


@dataclass(frozen=True)
class EntryFormData:
    kind: EntryKind
    title: str
    secret_value: str = ""
    username: str = ""
    url: str = ""
    tags_text: str = ""
    note: str = ""
    expires_on: date | None = None
    usages: tuple[SecretUsage, ...] = ()

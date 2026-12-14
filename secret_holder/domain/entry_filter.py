from collections.abc import Iterable
from dataclasses import dataclass

from secret_holder.domain.entry import Entry, EntryKind


@dataclass(frozen=True)
class EntryQuery:
    text: str = ""
    kind: EntryKind | None = None
    tag: str | None = None


class EntryFilter:
    def apply(self, entries: Iterable[Entry], query: EntryQuery) -> list[Entry]:
        return [entry for entry in entries if self.matches(entry, query)]

    def matches(self, entry: Entry, query: EntryQuery) -> bool:
        if query.kind is not None and entry.kind is not query.kind:
            return False
        if query.tag is not None and query.tag not in entry.tags:
            return False
        return self._matches_text(entry, query.text)

    def _matches_text(self, entry: Entry, text: str) -> bool:
        needle = text.strip().casefold()
        if not needle:
            return True
        usage_values = [value for usage in entry.usages for value in (usage.target, usage.name)]
        searchable_values = (entry.title, entry.username, entry.url, *entry.tags, *usage_values)
        return any(needle in value.casefold() for value in searchable_values)

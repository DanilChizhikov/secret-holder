from collections import Counter
from collections.abc import Iterable

from secret_holder.domain.entry import Entry


def parse_tags(text: str) -> tuple[str, ...]:
    unique_tags: list[str] = []
    for raw_tag in text.split(","):
        tag = raw_tag.strip().casefold()
        if tag and tag not in unique_tags:
            unique_tags.append(tag)
    return tuple(unique_tags)


def count_tags(entries: Iterable[Entry]) -> list[tuple[str, int]]:
    counter: Counter[str] = Counter()
    for entry in entries:
        counter.update(entry.tags)
    return sorted(counter.items(), key=lambda item: (-item[1], item[0]))

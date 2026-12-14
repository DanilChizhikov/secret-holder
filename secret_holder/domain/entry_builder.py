import uuid
from collections.abc import Callable
from dataclasses import replace
from datetime import datetime

from secret_holder.domain.entry import Entry, EntryKind
from secret_holder.domain.entry_form import EntryFormData
from secret_holder.domain.secret_usage import SecretUsage
from secret_holder.domain.tags import parse_tags


class EntryBuilder:
    def __init__(self, clock: Callable[[], datetime], id_factory: Callable[[], str] | None = None) -> None:
        self._clock = clock
        self._id_factory = id_factory or self._random_id

    def create(self, form: EntryFormData) -> Entry:
        now = self._clock()
        entry_id = self._id_factory()
        tags = parse_tags(form.tags_text)
        is_secret = form.kind is EntryKind.SECRET
        title = form.title.strip()
        username = form.username.strip() if is_secret else ""
        url = "" if is_secret else form.url.strip()
        note = form.note.strip()
        expires_on = form.expires_on if is_secret else None
        usages = self._clean_usages(form.usages) if is_secret else ()
        return Entry(
            id=entry_id,
            kind=form.kind,
            title=title,
            created_at=now,
            updated_at=now,
            tags=tags,
            username=username,
            url=url,
            note=note,
            expires_on=expires_on,
            usages=usages,
        )

    def update(self, existing: Entry, form: EntryFormData) -> Entry:
        rebuilt = self.create(form)
        return replace(rebuilt, id=existing.id, kind=existing.kind, created_at=existing.created_at)

    @staticmethod
    def _clean_usages(usages: tuple[SecretUsage, ...]) -> tuple[SecretUsage, ...]:
        cleaned_usages: list[SecretUsage] = []
        seen_keys: set[tuple[str, str]] = set()
        for usage in usages:
            target = usage.target.strip()
            name = usage.name.strip()
            if not target and not name:
                continue
            cleaned_usage = SecretUsage(kind=usage.kind, target=target, name=name)
            usage_key = (cleaned_usage.target_key, name)
            if usage_key in seen_keys:
                continue
            seen_keys.add(usage_key)
            cleaned_usages.append(cleaned_usage)
        return tuple(cleaned_usages)

    @staticmethod
    def _random_id() -> str:
        return uuid.uuid4().hex

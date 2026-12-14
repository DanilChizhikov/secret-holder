from urllib.parse import urlparse

from secret_holder.domain.entry import EntryKind
from secret_holder.domain.entry_form import EntryFormData

ALLOWED_URL_SCHEMES = ("http", "https")


class EntryFormValidator:
    def validate(self, form: EntryFormData, is_new: bool) -> str | None:
        if not form.title.strip():
            return "Введите название."
        if form.kind is EntryKind.SECRET:
            return self._validate_secret(form, is_new)
        return self._validate_link(form)

    def _validate_secret(self, form: EntryFormData, is_new: bool) -> str | None:
        if is_new and not form.secret_value.strip():
            return "Вставьте значение секрета."
        for usage in form.usages:
            has_target = bool(usage.target.strip())
            has_name = bool(usage.name.strip())
            if has_target != has_name:
                return "Для каждого места укажите и адрес, и имя, под которым там лежит секрет."
        return None

    def _validate_link(self, form: EntryFormData) -> str | None:
        parsed_url = urlparse(form.url.strip())
        if parsed_url.scheme not in ALLOWED_URL_SCHEMES or not parsed_url.netloc:
            return "Адрес должен начинаться с http:// или https://"
        return None

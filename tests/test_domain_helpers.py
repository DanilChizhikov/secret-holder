from dataclasses import replace
from datetime import date, datetime, timezone

from secret_holder.domain.entry import EntryKind
from secret_holder.domain.entry_builder import EntryBuilder
from secret_holder.domain.entry_form import EntryFormData
from secret_holder.domain.entry_form_validator import EntryFormValidator
from secret_holder.domain.expiry import ExpiryLevel, evaluate_expiry
from secret_holder.domain.secret_mask import MASK, mask_secret
from secret_holder.domain.tags import count_tags, parse_tags
from tests.fakes import make_link, make_secret

TODAY = date(2026, 12, 9)


def test_parse_tags_normalizes_and_deduplicates():
    assert parse_tags(" Git, work ,, git,CI ") == ("git", "work", "ci")


def test_count_tags_sorts_by_frequency_then_name():
    first = make_secret("a", tags=("git", "work"))
    second = make_secret("b", tags=("git", "cloud"))

    assert count_tags([first, second]) == [("git", 2), ("cloud", 1), ("work", 1)]


def test_mask_keeps_known_prefix_and_last_four_characters():
    assert mask_secret("ghp_abcdefghijklmnop3f2a") == f"ghp_{MASK}3f2a"
    assert mask_secret("AKIAEXAMPLE00000QX4D") == f"AKIA{MASK}QX4D"


def test_mask_hides_short_values_completely():
    assert mask_secret("hunter2") == MASK


def test_expiry_levels():
    secret = make_secret()
    expiring = replace(secret, expires_on=date(2026, 12, 15))
    expired = replace(secret, expires_on=date(2026, 12, 7))
    distant = replace(secret, expires_on=date(2027, 3, 1))

    assert evaluate_expiry(expiring, TODAY).level is ExpiryLevel.EXPIRING
    assert evaluate_expiry(expiring, TODAY).days == 6
    assert evaluate_expiry(expired, TODAY).level is ExpiryLevel.EXPIRED
    assert evaluate_expiry(expired, TODAY).text == "истёк 2 дн. назад"
    assert evaluate_expiry(distant, TODAY) is None
    assert evaluate_expiry(make_link(), TODAY) is None


def test_validator_requires_title_secret_value_and_http_url():
    validator = EntryFormValidator()
    untitled = EntryFormData(EntryKind.SECRET, " ", secret_value="x")
    empty_secret = EntryFormData(EntryKind.SECRET, "GitHub")
    bad_link = EntryFormData(EntryKind.LINK, "Site", url="github.com")
    good_link = EntryFormData(EntryKind.LINK, "Site", url="https://github.com/pulls")

    assert validator.validate(untitled, is_new=True) == "Введите название."
    assert validator.validate(empty_secret, is_new=True) == "Вставьте значение секрета."
    assert validator.validate(empty_secret, is_new=False) is None
    assert validator.validate(bad_link, is_new=True) is not None
    assert validator.validate(good_link, is_new=True) is None


def test_builder_creates_and_updates_entries():
    moments = iter([datetime(2026, 12, 1, tzinfo=timezone.utc), datetime(2026, 12, 9, tzinfo=timezone.utc)])
    builder = EntryBuilder(clock=lambda: next(moments), id_factory=lambda: "new-id")
    form = EntryFormData(EntryKind.SECRET, " GitHub ", secret_value="v", username=" octo ", url="ignored", tags_text="Git, work")

    created = builder.create(form)
    edited_form = replace(form, title="GitHub personal")
    updated = builder.update(created, edited_form)

    assert created.id == "new-id"
    assert created.title == "GitHub"
    assert created.username == "octo"
    assert created.url == ""
    assert created.tags == ("git", "work")
    assert updated.id == "new-id"
    assert updated.title == "GitHub personal"
    assert updated.created_at == created.created_at
    assert updated.updated_at > created.updated_at

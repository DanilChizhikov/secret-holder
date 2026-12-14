from dataclasses import replace
from datetime import datetime, timezone

import pytest

from secret_holder.domain.entry import EntryKind
from secret_holder.domain.entry_builder import EntryBuilder
from secret_holder.domain.entry_form import EntryFormData
from secret_holder.domain.entry_form_validator import EntryFormValidator
from secret_holder.domain.entry_serializer import EntryFormatError, EntrySerializer
from secret_holder.domain.secret_usage import SecretUsage, UsageKind
from tests.fakes import make_secret

FIXED_CLOCK = datetime(2026, 12, 9, tzinfo=timezone.utc)


def test_repository_target_is_normalized_from_github_url():
    usage = SecretUsage(UsageKind.REPOSITORY, " https://github.com/Acme/Web-App.git/ ", "NPM_TOKEN")

    assert usage.display_target == "Acme/Web-App"
    assert usage.target_key == "repository:acme/web-app"
    assert usage.url == "https://github.com/Acme/Web-App"


def test_short_and_full_repository_targets_share_the_same_key():
    short_usage = SecretUsage(UsageKind.REPOSITORY, "acme/infra", "GH_PAT")
    full_usage = SecretUsage(UsageKind.REPOSITORY, "github.com/ACME/infra", "AWS_ACCESS_KEY_ID")

    assert short_usage.target_key == full_usage.target_key


def test_website_keeps_explicit_scheme_and_adds_https_otherwise():
    bare_site = SecretUsage(UsageKind.WEBSITE, "vercel.com/acme/web-app/", "SENTRY_AUTH_TOKEN")
    http_site = SecretUsage(UsageKind.WEBSITE, "http://intranet.local/ci", "TOKEN")

    assert bare_site.display_target == "vercel.com/acme/web-app"
    assert bare_site.url == "https://vercel.com/acme/web-app"
    assert http_site.url == "http://intranet.local/ci"


def test_application_has_no_url_and_keeps_its_name():
    usage = SecretUsage(UsageKind.APPLICATION, " Terraform Cloud ", "aws-staging")

    assert usage.display_target == "Terraform Cloud"
    assert usage.url == ""
    assert usage.target_key == "application:terraform cloud"


def test_builder_trims_drops_empty_and_duplicate_usages():
    builder = EntryBuilder(clock=lambda: FIXED_CLOCK, id_factory=lambda: "new-id")
    usages = (
        SecretUsage(UsageKind.REPOSITORY, " acme/infra ", " GH_PAT "),
        SecretUsage(UsageKind.REPOSITORY, "", " "),
        SecretUsage(UsageKind.REPOSITORY, "https://github.com/acme/infra", "GH_PAT"),
        SecretUsage(UsageKind.APPLICATION, "Terraform Cloud", "aws-staging"),
    )
    form = EntryFormData(EntryKind.SECRET, "GitHub", secret_value="v", usages=usages)

    created = builder.create(form)

    assert created.usages == (
        SecretUsage(UsageKind.REPOSITORY, "acme/infra", "GH_PAT"),
        SecretUsage(UsageKind.APPLICATION, "Terraform Cloud", "aws-staging"),
    )


def test_builder_ignores_usages_for_links():
    builder = EntryBuilder(clock=lambda: FIXED_CLOCK, id_factory=lambda: "new-id")
    usages = (SecretUsage(UsageKind.REPOSITORY, "acme/infra", "GH_PAT"),)
    form = EntryFormData(EntryKind.LINK, "Pulls", url="https://github.com/pulls", usages=usages)

    created = builder.create(form)

    assert created.usages == ()


def test_validator_rejects_usage_with_only_target_or_only_name():
    validator = EntryFormValidator()
    only_target = EntryFormData(EntryKind.SECRET, "GitHub", secret_value="v", usages=(SecretUsage(UsageKind.REPOSITORY, "acme/infra", " "),))
    only_name = EntryFormData(EntryKind.SECRET, "GitHub", secret_value="v", usages=(SecretUsage(UsageKind.WEBSITE, "", "TOKEN"),))
    blank_row = EntryFormData(EntryKind.SECRET, "GitHub", secret_value="v", usages=(SecretUsage(UsageKind.WEBSITE, "", ""),))
    complete = EntryFormData(EntryKind.SECRET, "GitHub", secret_value="v", usages=(SecretUsage(UsageKind.WEBSITE, "a.com", "TOKEN"),))

    assert validator.validate(only_target, is_new=True) is not None
    assert validator.validate(only_name, is_new=True) is not None
    assert validator.validate(blank_row, is_new=True) is None
    assert validator.validate(complete, is_new=True) is None


def test_serializer_roundtrip_keeps_usages():
    serializer = EntrySerializer()
    usages = (SecretUsage(UsageKind.REPOSITORY, "acme/infra", "GH_PAT"), SecretUsage(UsageKind.APPLICATION, "sentry-cli", "auth.token"))
    secret = replace(make_secret(), usages=usages)

    record = serializer.to_dict(secret)

    assert record["usages"] == [
        {"kind": "repository", "target": "acme/infra", "name": "GH_PAT"},
        {"kind": "application", "target": "sentry-cli", "name": "auth.token"},
    ]
    assert serializer.from_dict(record) == secret


def test_serializer_reads_records_without_usages():
    serializer = EntrySerializer()
    record = serializer.to_dict(make_secret())
    del record["usages"]

    assert serializer.from_dict(record).usages == ()


def test_serializer_rejects_malformed_usages():
    serializer = EntrySerializer()
    record = serializer.to_dict(make_secret())
    record["usages"] = [{"kind": "repository", "target": "", "name": "GH_PAT"}]
    unknown_kind = dict(record, usages=[{"kind": "server", "target": "x", "name": "y"}])

    with pytest.raises(EntryFormatError):
        serializer.from_dict(record)
    with pytest.raises(EntryFormatError):
        serializer.from_dict(unknown_kind)

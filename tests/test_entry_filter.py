from secret_holder.domain.entry import EntryKind
from secret_holder.domain.entry_filter import EntryFilter, EntryQuery
from tests.fakes import make_link, make_secret


def build_entries():
    github = make_secret("gh", "GitHub personal", ("git", "work"), "octo")
    aws = make_secret("aws", "AWS staging", ("cloud",), "deployer")
    pulls = make_link("pulls", "Pull requests", "https://github.com/pulls", ("git",))
    return [github, aws, pulls]


def test_empty_query_returns_everything():
    entries = build_entries()
    query = EntryQuery()

    result = EntryFilter().apply(entries, query)

    assert result == entries


def test_text_matches_title_username_url_and_tag_case_insensitively():
    entries = build_entries()
    entry_filter = EntryFilter()

    by_title = entry_filter.apply(entries, EntryQuery(text="aws"))
    by_username = entry_filter.apply(entries, EntryQuery(text="OCTO"))
    by_url = entry_filter.apply(entries, EntryQuery(text="github.com"))
    by_tag = entry_filter.apply(entries, EntryQuery(text="cloud"))

    assert [entry.id for entry in by_title] == ["aws"]
    assert [entry.id for entry in by_username] == ["gh"]
    assert [entry.id for entry in by_url] == ["pulls"]
    assert [entry.id for entry in by_tag] == ["aws"]


def test_kind_and_tag_are_combined():
    entries = build_entries()
    query = EntryQuery(kind=EntryKind.SECRET, tag="git")

    result = EntryFilter().apply(entries, query)

    assert [entry.id for entry in result] == ["gh"]

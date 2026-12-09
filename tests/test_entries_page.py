import os
from datetime import date

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from secret_holder.domain.entry import EntryKind
from secret_holder.domain.entry_builder import EntryBuilder
from secret_holder.domain.entry_form_validator import EntryFormValidator
from secret_holder.services.entry_copier import EntryCopier
from secret_holder.ui.entries_page import EntriesPage
from secret_holder.ui.entry_actions import EntryActions
from secret_holder.ui.icon_provider import IconProvider
from secret_holder.ui.theme import MIDNIGHT, build_stylesheet
from secret_holder.ui.ui_context import UiContext
from secret_holder.ui.vault_events import VaultEvents
from tests.fakes import (
    FIXED_MOMENT,
    InMemorySecretStore,
    RecordingClipboardWriter,
    make_link,
    make_secret,
    make_vault,
)


class RecordingNotifier:
    def __init__(self) -> None:
        self.messages: list[tuple[str, bool]] = []

    def show_message(self, text: str, is_error: bool = False) -> None:
        self.messages.append((text, is_error))


@pytest.fixture(scope="module")
def application():
    existing = QApplication.instance()
    instance = existing or QApplication([])
    stylesheet = build_stylesheet(MIDNIGHT)
    instance.setStyleSheet(stylesheet)
    return instance


@pytest.fixture
def page_setup(application, tmp_path):
    vault = make_vault(tmp_path, InMemorySecretStore())
    github = make_secret("gh", "GitHub", ("git",), "octo")
    aws = make_secret("aws", "AWS", ("cloud",), "deployer")
    pulls = make_link()
    vault.save(github, "ghp_abcdefghijklmnop3f2a")
    vault.save(aws, "AKIAEXAMPLE00000QX4D")
    vault.save(pulls)
    clipboard_writer = RecordingClipboardWriter()
    copier = EntryCopier(vault, clipboard_writer)
    context = UiContext(IconProvider(), MIDNIGHT)
    builder = EntryBuilder(lambda: FIXED_MOMENT)
    actions = EntryActions(vault, copier, VaultEvents(), context, builder, EntryFormValidator())
    notifier = RecordingNotifier()
    page = EntriesPage(vault, actions, context, lambda: date(2026, 12, 9))
    actions.attach(page, notifier)
    page.show_kind(None)
    return page, clipboard_writer, notifier


def test_lists_all_entries_and_filters_by_text_and_tag(page_setup):
    page, _, _ = page_setup

    all_ids = set(page._rows)
    page._search_input.setText("octo")
    text_filtered_ids = set(page._rows)
    page._search_input.clear()
    page._select_tag("cloud")
    tag_filtered_ids = set(page._rows)

    assert all_ids == {"gh", "aws", "pulls"}
    assert text_filtered_ids == {"gh"}
    assert tag_filtered_ids == {"aws"}


def test_secret_rows_show_masked_hint_and_reveal_on_demand(page_setup):
    page, _, _ = page_setup
    github_row = page._rows["gh"]

    masked_text = github_row._value_label.full_text()
    page._toggle_reveal("gh")
    revealed_text = page._rows["gh"]._value_label.full_text()
    page.conceal_all()
    concealed_text = page._rows["gh"]._value_label.full_text()

    assert masked_text == "ghp_••••••••3f2a"
    assert revealed_text == "ghp_abcdefghijklmnop3f2a"
    assert concealed_text == masked_text


def test_enter_in_search_copies_single_match(page_setup):
    page, clipboard_writer, notifier = page_setup

    page._search_input.setText("pull")
    page._copy_single_result()

    assert clipboard_writer.writes == [("https://github.com/pulls", False)]
    assert notifier.messages[-1] == ("Скопировано: Pull requests", False)


def test_kind_page_shows_only_that_kind(page_setup):
    page, _, _ = page_setup

    page.show_kind(EntryKind.LINK)

    assert set(page._rows) == {"pulls"}

import math
import os
from dataclasses import replace
from datetime import date

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QToolButton

from secret_holder.domain.dependency_graph import FocusKind, GraphFocus
from secret_holder.domain.entry_builder import EntryBuilder
from secret_holder.domain.entry_form_validator import EntryFormValidator
from secret_holder.domain.secret_usage import SecretUsage, UsageKind
from secret_holder.services.entry_copier import EntryCopier
from secret_holder.ui.entries_page import EntriesPage
from secret_holder.ui.entry_actions import EntryActions
from secret_holder.ui.graph_page import GraphPage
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

TODAY = date(2026, 12, 9)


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
def graph_setup(application, tmp_path):
    vault = make_vault(tmp_path, InMemorySecretStore())
    github_usages = (SecretUsage(UsageKind.REPOSITORY, "acme/infra", "GH_PAT"),)
    aws_usages = (SecretUsage(UsageKind.REPOSITORY, "acme/infra", "AWS_ACCESS_KEY_ID"), SecretUsage(UsageKind.APPLICATION, "Terraform Cloud", "aws-staging"))
    github = replace(make_secret("gh", "GitHub", ("git",), "octo"), usages=github_usages, expires_on=date(2026, 12, 15))
    aws = replace(make_secret("aws", "AWS", ("cloud",), "deployer"), usages=aws_usages)
    telegram = make_secret("tg", "Telegram", (), "")
    vault.save(github, "ghp_abcdefghijklmnop3f2a")
    vault.save(aws, "AKIAEXAMPLE00000QX4D")
    vault.save(telegram, "7000000000:token")
    vault.save(make_link())
    clipboard_writer = RecordingClipboardWriter()
    copier = EntryCopier(vault, clipboard_writer)
    context = UiContext(IconProvider(), MIDNIGHT)
    builder = EntryBuilder(lambda: FIXED_MOMENT)
    actions = EntryActions(vault, copier, VaultEvents(), context, builder, EntryFormValidator())
    notifier = RecordingNotifier()
    page = GraphPage(vault, actions, context, lambda: TODAY)
    page.resize(460, 900)
    actions.attach(page, notifier)
    page.refresh()
    return page, vault, actions, context, clipboard_writer, notifier


def test_graph_page_lays_out_secrets_targets_and_names(graph_setup):
    page, *_ = graph_setup
    geometry = page._graph_view.geometry_snapshot

    assert set(geometry.secret_rects) == {"gh", "aws"}
    assert set(geometry.card_rects) == {"repository:acme/infra", "application:terraform cloud"}
    assert [alias.edge.name for alias in geometry.aliases] == ["AWS_ACCESS_KEY_ID", "GH_PAT", "aws-staging"]
    assert page._graph_view.height() == math.ceil(geometry.height)
    assert "2 секрета используются в 2 местах, 3 связи" in page._subtitle_label.text()


def test_secret_nodes_never_overlap_and_follow_their_targets(graph_setup):
    page, *_ = graph_setup
    geometry = page._graph_view.geometry_snapshot
    rects = sorted(geometry.secret_rects.values(), key=lambda rect: rect.top())

    for upper, lower in zip(rects, rects[1:]):
        assert lower.top() >= upper.bottom()


def test_clicking_nodes_toggles_focus(graph_setup):
    page, *_ = graph_setup

    page._graph_view.secret_clicked.emit("gh")
    secret_focus = page.focus
    page._graph_view.target_clicked.emit("repository:acme/infra")
    target_focus = page.focus
    page._graph_view.target_clicked.emit("repository:acme/infra")

    assert secret_focus == GraphFocus(FocusKind.SECRET, "gh")
    assert target_focus == GraphFocus(FocusKind.TARGET, "repository:acme/infra")
    assert page.focus is None


def test_kind_filter_and_search_limit_the_graph(graph_setup):
    page, *_ = graph_setup

    page._select_kind(UsageKind.APPLICATION)
    application_targets = set(page._graph_view.geometry_snapshot.card_rects)
    page._select_kind(None)
    page._search_input.setText("gh_pat")
    searched_secrets = set(page._graph_view.geometry_snapshot.secret_rects)

    assert application_targets == {"application:terraform cloud"}
    assert searched_secrets == {"gh"}


def test_focus_is_dropped_when_filter_hides_it(graph_setup):
    page, *_ = graph_setup

    page.focus_secret("gh")
    page._select_kind(UsageKind.APPLICATION)

    assert page.focus is None


def test_detail_panel_copies_usage_name(graph_setup):
    page, _, actions, _, clipboard_writer, notifier = graph_setup

    page.focus_secret("aws")
    actions.copy_usage_name("AWS_ACCESS_KEY_ID")

    assert page.focus == GraphFocus(FocusKind.SECRET, "aws")
    assert clipboard_writer.writes == [("AWS_ACCESS_KEY_ID", False)]
    assert notifier.messages[-1] == ("Скопировано имя: AWS_ACCESS_KEY_ID", False)


def test_entry_row_requests_graph_for_secret_with_usages(graph_setup):
    _, vault, actions, context, _, _ = graph_setup
    entries_page = EntriesPage(vault, actions, context, lambda: TODAY)
    entries_page.show_kind(None)
    requested_ids: list[str] = []
    entries_page.graph_requested.connect(requested_ids.append)

    github_counter = entries_page._rows["gh"].findChild(QToolButton, "usageCount")
    telegram_counter = entries_page._rows["tg"].findChild(QToolButton, "usageCount")
    github_counter.click()

    assert github_counter.text() == "1"
    assert telegram_counter is None
    assert requested_ids == ["gh"]


def test_empty_graph_shows_empty_state(application, tmp_path):
    vault = make_vault(tmp_path, InMemorySecretStore())
    vault.save(make_secret(), "value")
    context = UiContext(IconProvider(), MIDNIGHT)
    copier = EntryCopier(vault, RecordingClipboardWriter())
    builder = EntryBuilder(lambda: FIXED_MOMENT)
    actions = EntryActions(vault, copier, VaultEvents(), context, builder, EntryFormValidator())
    page = GraphPage(vault, actions, context, lambda: TODAY)

    page.refresh()

    assert page._graph_block.isHidden()
    assert page._filters.isHidden()

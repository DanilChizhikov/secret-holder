from dataclasses import replace

from secret_holder.domain.dependency_graph import (
    DependencyGraphBuilder,
    FocusKind,
    GraphEdge,
    GraphFocus,
    GraphQuery,
)
from secret_holder.domain.secret_usage import SecretUsage, UsageKind
from tests.fakes import make_link, make_secret


def repo(target, name):
    return SecretUsage(UsageKind.REPOSITORY, target, name)


def build_entries():
    github = replace(make_secret("gh", "GitHub"), usages=(repo("acme/infra", "GH_PAT"), repo("acme/release-bot", "RELEASE_TOKEN")))
    npm = replace(make_secret("npm", "npm"), usages=(repo("acme/ui-kit", "NPM_TOKEN"), repo("https://github.com/acme/web-app", "NPM_TOKEN")))
    sentry_usages = (
        repo("acme/web-app", "SENTRY_AUTH_TOKEN"),
        SecretUsage(UsageKind.WEBSITE, "vercel.com/acme/web-app", "SENTRY_AUTH_TOKEN"),
        SecretUsage(UsageKind.APPLICATION, "sentry-cli", "auth.token"),
    )
    sentry = replace(make_secret("sentry", "Sentry"), usages=sentry_usages)
    telegram = make_secret("tg", "Telegram")
    pulls = make_link()
    return [github, npm, sentry, telegram, pulls]


def test_graph_merges_targets_and_keeps_names_per_secret():
    graph = DependencyGraphBuilder().build(build_entries(), GraphQuery())
    web_app = graph.target("repository:acme/web-app")

    assert [secret.id for secret in graph.secrets] == ["gh", "npm", "sentry"]
    assert len(graph.targets) == 6
    assert web_app.title == "acme/web-app"
    assert web_app.url == "https://github.com/acme/web-app"
    assert web_app.edges == (
        GraphEdge("npm", "repository:acme/web-app", "NPM_TOKEN"),
        GraphEdge("sentry", "repository:acme/web-app", "SENTRY_AUTH_TOKEN"),
    )


def test_graph_groups_targets_by_kind_and_orders_them_by_connected_secrets():
    graph = DependencyGraphBuilder().build(build_entries(), GraphQuery())

    assert [target.title for target in graph.targets] == [
        "acme/infra",
        "acme/release-bot",
        "acme/ui-kit",
        "acme/web-app",
        "vercel.com/acme/web-app",
        "sentry-cli",
    ]
    assert graph.target_counts() == {UsageKind.REPOSITORY: 4, UsageKind.WEBSITE: 1, UsageKind.APPLICATION: 1}


def test_graph_lists_secrets_without_usages_as_unlinked():
    graph = DependencyGraphBuilder().build(build_entries(), GraphQuery())

    assert [secret.id for secret in graph.unlinked] == ["tg"]


def test_graph_filters_by_kind_and_text():
    builder = DependencyGraphBuilder()
    entries = build_entries()

    websites = builder.build(entries, GraphQuery(kind=UsageKind.WEBSITE))
    by_name = builder.build(entries, GraphQuery(text="npm_token"))
    by_secret = builder.build(entries, GraphQuery(text="github"))

    assert [target.title for target in websites.targets] == ["vercel.com/acme/web-app"]
    assert [secret.id for secret in websites.secrets] == ["sentry"]
    assert {edge.secret_id for edge in by_name.edges} == {"npm"}
    assert [target.title for target in by_secret.targets] == ["acme/infra", "acme/release-bot"]


def test_highlighted_edges_follow_secret_and_target_focus():
    graph = DependencyGraphBuilder().build(build_entries(), GraphQuery())

    secret_edges = graph.highlighted_edges(GraphFocus(FocusKind.SECRET, "gh"))
    target_edges = graph.highlighted_edges(GraphFocus(FocusKind.TARGET, "repository:acme/web-app"))
    missing_edges = graph.highlighted_edges(GraphFocus(FocusKind.SECRET, "tg"))

    assert {edge.name for edge in secret_edges} == {"GH_PAT", "RELEASE_TOKEN"}
    assert {edge.secret_id for edge in target_edges} == {"npm", "sentry"}
    assert missing_edges == frozenset()
    assert graph.highlighted_edges(None) == frozenset()


def test_graph_is_empty_without_usages():
    entries = [make_secret("gh"), make_link()]

    graph = DependencyGraphBuilder().build(entries, GraphQuery())

    assert graph.secrets == ()
    assert graph.targets == ()
    assert [secret.id for secret in graph.unlinked] == ["gh"]

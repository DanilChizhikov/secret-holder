from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from enum import StrEnum

from secret_holder.domain.entry import Entry
from secret_holder.domain.secret_usage import SecretUsage, UsageKind

USAGE_KIND_ORDER = tuple(UsageKind)


class FocusKind(StrEnum):
    SECRET = "secret"
    TARGET = "target"


@dataclass(frozen=True)
class GraphFocus:
    kind: FocusKind
    key: str


@dataclass(frozen=True)
class GraphQuery:
    text: str = ""
    kind: UsageKind | None = None


@dataclass(frozen=True)
class GraphEdge:
    secret_id: str
    target_key: str
    name: str


@dataclass(frozen=True)
class GraphTarget:
    key: str
    kind: UsageKind
    title: str
    url: str
    edges: tuple[GraphEdge, ...]


@dataclass(frozen=True)
class DependencyGraph:
    secrets: tuple[Entry, ...]
    targets: tuple[GraphTarget, ...]
    unlinked: tuple[Entry, ...]

    @property
    def edges(self) -> tuple[GraphEdge, ...]:
        return tuple(edge for target in self.targets for edge in target.edges)

    def secret(self, secret_id: str) -> Entry | None:
        return next((secret for secret in self.secrets if secret.id == secret_id), None)

    def target(self, target_key: str) -> GraphTarget | None:
        return next((target for target in self.targets if target.key == target_key), None)

    def target_counts(self) -> dict[UsageKind, int]:
        counter = Counter(target.kind for target in self.targets)
        return dict(counter)

    def highlighted_edges(self, focus: GraphFocus | None) -> frozenset[GraphEdge]:
        if focus is None:
            return frozenset()
        if focus.kind is FocusKind.SECRET:
            return frozenset(edge for edge in self.edges if edge.secret_id == focus.key)
        return frozenset(edge for edge in self.edges if edge.target_key == focus.key)


@dataclass(frozen=True)
class _MatchedUsage:
    secret: Entry
    usage: SecretUsage


class DependencyGraphBuilder:
    def build(self, entries: Iterable[Entry], query: GraphQuery) -> DependencyGraph:
        secrets = [entry for entry in entries if entry.is_secret]
        needle = query.text.strip().casefold()
        matches = [
            _MatchedUsage(secret, usage)
            for secret in secrets
            for usage in secret.usages
            if self._matches(secret, usage, query.kind, needle)
        ]
        linked_ids = {match.secret.id for match in matches}
        title_ordered_secrets = [secret for secret in secrets if secret.id in linked_ids]
        title_positions = self._positions(title_ordered_secrets)
        draft_targets = self._build_targets(matches, title_positions)
        linked_secrets = self._order_secrets_by_targets(title_ordered_secrets, draft_targets)
        secret_positions = self._positions(linked_secrets)
        targets = self._build_targets(matches, secret_positions)
        unlinked_secrets = tuple(secret for secret in secrets if not secret.usages)
        ordered_secrets = tuple(linked_secrets)
        return DependencyGraph(ordered_secrets, targets, unlinked_secrets)

    @staticmethod
    def _positions(secrets: list[Entry]) -> dict[str, int]:
        return {secret.id: position for position, secret in enumerate(secrets)}

    @staticmethod
    def _order_secrets_by_targets(secrets: list[Entry], targets: tuple[GraphTarget, ...]) -> list[Entry]:
        row_positions: dict[str, list[int]] = {}
        all_edges = [edge for target in targets for edge in target.edges]
        for row_position, edge in enumerate(all_edges):
            row_positions.setdefault(edge.secret_id, []).append(row_position)

        def mean_row_position(secret: Entry) -> float:
            positions = row_positions[secret.id]
            return sum(positions) / len(positions)

        return sorted(secrets, key=mean_row_position)

    def _build_targets(self, matches: list[_MatchedUsage], secret_positions: dict[str, int]) -> tuple[GraphTarget, ...]:
        first_usages: dict[str, SecretUsage] = {}
        edges_by_target: dict[str, list[GraphEdge]] = {}
        for match in matches:
            target_key = match.usage.target_key
            first_usages.setdefault(target_key, match.usage)
            edge = GraphEdge(match.secret.id, target_key, match.usage.name)
            edges_by_target.setdefault(target_key, []).append(edge)
        targets: list[GraphTarget] = []
        for target_key, edges in edges_by_target.items():
            usage = first_usages[target_key]
            sorted_edges = sorted(edges, key=lambda edge: secret_positions[edge.secret_id])
            ordered_edges = tuple(sorted_edges)
            target = GraphTarget(target_key, usage.kind, usage.display_target, usage.url, ordered_edges)
            targets.append(target)
        targets.sort(key=lambda target: self._target_sort_key(target, secret_positions))
        return tuple(targets)

    @staticmethod
    def _target_sort_key(target: GraphTarget, secret_positions: dict[str, int]) -> tuple[int, float, str]:
        kind_position = USAGE_KIND_ORDER.index(target.kind)
        position_sum = sum(secret_positions[edge.secret_id] for edge in target.edges)
        mean_secret_position = position_sum / len(target.edges)
        return kind_position, mean_secret_position, target.title.casefold()

    @staticmethod
    def _matches(secret: Entry, usage: SecretUsage, kind: UsageKind | None, needle: str) -> bool:
        if kind is not None and usage.kind is not kind:
            return False
        if not needle:
            return True
        searchable_values = (secret.title, usage.display_target, usage.name)
        return any(needle in value.casefold() for value in searchable_values)

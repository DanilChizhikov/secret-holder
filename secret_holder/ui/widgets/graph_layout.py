from dataclasses import dataclass
from itertools import groupby

from PySide6.QtCore import QRectF

from secret_holder.domain.dependency_graph import DependencyGraph, GraphEdge, GraphTarget
from secret_holder.ui.usage_kind_looks import USAGE_KIND_LOOKS

PADDING = 12
COLUMN_GAP = 52
RIGHT_COLUMN_WEIGHT = 1.1
LABEL_HEIGHT = 16
LABEL_SPACING = 6
NODE_SPACING = 7
GROUP_SPACING = 10
SECRET_NODE_HEIGHT = 34
TARGET_HEAD_HEIGHT = 32
ALIAS_ROW_HEIGHT = 24
MINIMUM_WIDTH = 320


@dataclass(frozen=True)
class PlacedLabel:
    text: str
    icon_name: str
    count: int
    rect: QRectF


@dataclass(frozen=True)
class PlacedAlias:
    edge: GraphEdge
    rect: QRectF


@dataclass(frozen=True)
class GraphGeometry:
    labels: tuple[PlacedLabel, ...]
    secret_rects: dict[str, QRectF]
    card_rects: dict[str, QRectF]
    head_rects: dict[str, QRectF]
    aliases: tuple[PlacedAlias, ...]
    height: float


SECRET_STEP = SECRET_NODE_HEIGHT + NODE_SPACING


@dataclass(frozen=True)
class _SecretBlock:
    secret_ids: list[str]
    desired_tops: list[float]
    top: float

    @property
    def bottom(self) -> float:
        return self.top + len(self.secret_ids) * SECRET_STEP - NODE_SPACING

    def overlaps(self, lower_block: "_SecretBlock") -> bool:
        return lower_block.top < self.bottom + NODE_SPACING

    def merged_with(self, lower_block: "_SecretBlock", minimum_top: float) -> "_SecretBlock":
        secret_ids = self.secret_ids + lower_block.secret_ids
        desired_tops = self.desired_tops + lower_block.desired_tops
        aligned_tops = [desired_top - index * SECRET_STEP for index, desired_top in enumerate(desired_tops)]
        mean_top = sum(aligned_tops) / len(aligned_tops)
        top = max(mean_top, minimum_top)
        return _SecretBlock(secret_ids, desired_tops, top)


@dataclass(frozen=True)
class _Columns:
    left_width: float
    right_x: float
    right_width: float


class GraphLayoutCalculator:
    def calculate(self, graph: DependencyGraph, width: float) -> GraphGeometry:
        layout_width = max(width, MINIMUM_WIDTH)
        columns = self._columns(layout_width)
        secrets_label_rect = QRectF(PADDING, PADDING, columns.left_width, LABEL_HEIGHT)
        secrets_label = PlacedLabel("СЕКРЕТЫ", "key", len(graph.secrets), secrets_label_rect)
        labels = [secrets_label]
        card_rects: dict[str, QRectF] = {}
        head_rects: dict[str, QRectF] = {}
        aliases: list[PlacedAlias] = []
        cursor_y = float(PADDING)
        target_groups = groupby(graph.targets, key=lambda target: target.kind)
        for group_index, (kind, kind_targets) in enumerate(target_groups):
            targets = list(kind_targets)
            if group_index > 0:
                cursor_y += GROUP_SPACING
            look = USAGE_KIND_LOOKS[kind]
            label_rect = QRectF(columns.right_x, cursor_y, columns.right_width, LABEL_HEIGHT)
            group_label = PlacedLabel(look.group_title, look.icon_name, len(targets), label_rect)
            labels.append(group_label)
            cursor_y += LABEL_HEIGHT + LABEL_SPACING
            for target in targets:
                cursor_y = self._place_target(target, columns, cursor_y, card_rects, head_rects, aliases)
        right_bottom = cursor_y - NODE_SPACING
        secret_rects = self._place_secrets(graph, columns, aliases)
        secret_bottoms = [rect.bottom() for rect in secret_rects.values()]
        label_bottom = secrets_label_rect.bottom()
        left_bottom = max(secret_bottoms, default=label_bottom)
        height = max(right_bottom, left_bottom) + PADDING
        placed_labels = tuple(labels)
        placed_aliases = tuple(aliases)
        return GraphGeometry(placed_labels, secret_rects, card_rects, head_rects, placed_aliases, height)

    @staticmethod
    def _columns(width: float) -> _Columns:
        inner_width = width - 2 * PADDING
        left_width = (inner_width - COLUMN_GAP) / (1 + RIGHT_COLUMN_WEIGHT)
        right_x = PADDING + left_width + COLUMN_GAP
        right_width = inner_width - left_width - COLUMN_GAP
        return _Columns(left_width, right_x, right_width)

    @staticmethod
    def _place_target(
        target: GraphTarget,
        columns: _Columns,
        top: float,
        card_rects: dict[str, QRectF],
        head_rects: dict[str, QRectF],
        aliases: list[PlacedAlias],
    ) -> float:
        card_height = TARGET_HEAD_HEIGHT + ALIAS_ROW_HEIGHT * len(target.edges)
        card_rects[target.key] = QRectF(columns.right_x, top, columns.right_width, card_height)
        head_rects[target.key] = QRectF(columns.right_x, top, columns.right_width, TARGET_HEAD_HEIGHT)
        row_top = top + TARGET_HEAD_HEIGHT
        for edge in target.edges:
            row_rect = QRectF(columns.right_x, row_top, columns.right_width, ALIAS_ROW_HEIGHT)
            placed_alias = PlacedAlias(edge, row_rect)
            aliases.append(placed_alias)
            row_top += ALIAS_ROW_HEIGHT
        return top + card_height + NODE_SPACING

    def _place_secrets(self, graph: DependencyGraph, columns: _Columns, aliases: list[PlacedAlias]) -> dict[str, QRectF]:
        minimum_top = PADDING + LABEL_HEIGHT + LABEL_SPACING
        blocks: list[_SecretBlock] = []
        for secret in graph.secrets:
            alias_centers = [alias.rect.center().y() for alias in aliases if alias.edge.secret_id == secret.id]
            desired_top = sum(alias_centers) / len(alias_centers) - SECRET_NODE_HEIGHT / 2
            block_top = max(desired_top, minimum_top)
            block = _SecretBlock([secret.id], [desired_top], block_top)
            blocks.append(block)
            while len(blocks) > 1 and blocks[-2].overlaps(blocks[-1]):
                upper_block = blocks.pop(-2)
                lower_block = blocks.pop()
                merged_block = upper_block.merged_with(lower_block, minimum_top)
                blocks.append(merged_block)
        secret_rects: dict[str, QRectF] = {}
        for block in blocks:
            for index, secret_id in enumerate(block.secret_ids):
                top = block.top + index * SECRET_STEP
                secret_rects[secret_id] = QRectF(PADDING, top, columns.left_width, SECRET_NODE_HEIGHT)
        return secret_rects

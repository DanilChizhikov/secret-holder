import math
from dataclasses import dataclass
from enum import Enum

from PySide6.QtCore import QEvent, QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QHelpEvent, QMouseEvent, QPainter, QPainterPath, QPaintEvent, QPen, QResizeEvent
from PySide6.QtWidgets import QSizePolicy, QToolTip, QWidget

from secret_holder.domain.dependency_graph import DependencyGraph, FocusKind, GraphEdge, GraphFocus
from secret_holder.domain.expiry import ExpiryLevel
from secret_holder.ui.ui_context import UiContext
from secret_holder.ui.usage_kind_looks import USAGE_KIND_LOOKS
from secret_holder.ui.widgets.graph_layout import GraphGeometry, GraphLayoutCalculator, PlacedAlias, PlacedLabel

CANVAS_RADIUS = 9
CARD_RADIUS = 8
BADGE_SIZE = 22
BADGE_RADIUS = 6
BADGE_GLYPH_SIZE = 12
LABEL_GLYPH_SIZE = 12
CARD_INNER_PADDING = 8
ALIAS_TEXT_PADDING = 10
EXPIRY_DOT_RADIUS = 3
PORT_RADIUS = 2.5
DOT_GRID_STEP = 14
DIM_OPACITY = 0.32
MINIMUM_BEND = 16
BEND_RATIO = 0.55
PLAIN_EDGE_ALPHA = 0.45
DIM_EDGE_ALPHA = 0.1
DIM_PORT_ALPHA = 0.35
PLAIN_EDGE_WIDTH = 1.4
LIT_EDGE_WIDTH = 2.0
MONOSPACE_FAMILY = "Menlo"


class NodeState(Enum):
    PLAIN = 0
    DIM = 1
    LIT = 2
    SELECTED = 3


@dataclass(frozen=True)
class GraphHit:
    focus: GraphFocus
    tooltip: str


class DependencyGraphView(QWidget):
    secret_clicked = Signal(str)
    target_clicked = Signal(str)

    def __init__(self, context: UiContext, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._context = context
        self._calculator = GraphLayoutCalculator()
        self._graph = DependencyGraph((), (), ())
        self._expiry_levels: dict[str, ExpiryLevel] = {}
        self._focus: GraphFocus | None = None
        self._highlighted: frozenset[GraphEdge] = frozenset()
        initial_width = self.width()
        self._geometry = self._calculator.calculate(self._graph, initial_width)
        self._title_font = self._make_font(11, QFont.Weight.DemiBold)
        self._label_font = self._make_font(9, QFont.Weight.DemiBold)
        self._label_font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 0.8)
        self._count_font = self._make_font(9, QFont.Weight.Normal)
        self._alias_font = QFont(MONOSPACE_FAMILY)
        self._alias_font.setPixelSize(10)
        self.setMouseTracking(True)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    @property
    def geometry_snapshot(self) -> GraphGeometry:
        return self._geometry

    def set_graph(self, graph: DependencyGraph, expiry_levels: dict[str, ExpiryLevel], focus: GraphFocus | None) -> None:
        self._graph = graph
        self._expiry_levels = expiry_levels
        self._focus = focus
        self._highlighted = graph.highlighted_edges(focus)
        self._relayout()
        self.update()

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._relayout()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        hit = self._hit_at(event.position())
        if event.button() != Qt.MouseButton.LeftButton or hit is None:
            super().mousePressEvent(event)
            return
        if hit.focus.kind is FocusKind.SECRET:
            self.secret_clicked.emit(hit.focus.key)
        else:
            self.target_clicked.emit(hit.focus.key)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        hit = self._hit_at(event.position())
        cursor_shape = Qt.CursorShape.PointingHandCursor if hit is not None else Qt.CursorShape.ArrowCursor
        self.setCursor(cursor_shape)
        super().mouseMoveEvent(event)

    def event(self, event: QEvent) -> bool:
        if event.type() == QEvent.Type.ToolTip and isinstance(event, QHelpEvent):
            event_position = event.pos()
            local_position = QPointF(event_position)
            hit = self._hit_at(local_position)
            if hit is None:
                QToolTip.hideText()
            else:
                global_position = event.globalPos()
                QToolTip.showText(global_position, hit.tooltip, self)
            return True
        return super().event(event)

    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        self._paint_canvas(painter)
        for label in self._geometry.labels:
            self._paint_label(painter, label)
        for secret in self._graph.secrets:
            self._paint_secret(painter, secret.id, secret.title)
        for target in self._graph.targets:
            self._paint_target(painter, target.key, target.title, USAGE_KIND_LOOKS[target.kind].icon_name)
        self._paint_edges(painter)
        painter.end()

    def _relayout(self) -> None:
        current_width = self.width()
        self._geometry = self._calculator.calculate(self._graph, current_width)
        height = math.ceil(self._geometry.height)
        if self.height() != height or self.minimumHeight() != height:
            self.setFixedHeight(height)

    def _hit_at(self, position: QPointF) -> GraphHit | None:
        for target_key, head_rect in self._geometry.head_rects.items():
            if head_rect.contains(position):
                target = self._graph.target(target_key)
                title = target.title if target is not None else target_key
                target_focus = GraphFocus(FocusKind.TARGET, target_key)
                return GraphHit(target_focus, title)
        for alias in self._geometry.aliases:
            if alias.rect.contains(position):
                secret = self._graph.secret(alias.edge.secret_id)
                secret_title = secret.title if secret is not None else alias.edge.secret_id
                alias_focus = GraphFocus(FocusKind.SECRET, alias.edge.secret_id)
                return GraphHit(alias_focus, f"{secret_title} → {alias.edge.name}")
        for secret_id, secret_rect in self._geometry.secret_rects.items():
            if secret_rect.contains(position):
                secret = self._graph.secret(secret_id)
                secret_title = secret.title if secret is not None else secret_id
                secret_focus = GraphFocus(FocusKind.SECRET, secret_id)
                return GraphHit(secret_focus, secret_title)
        return None

    def _secret_state(self, secret_id: str) -> NodeState:
        if not self._highlighted:
            return NodeState.PLAIN
        if self._focus == GraphFocus(FocusKind.SECRET, secret_id):
            return NodeState.SELECTED
        if any(edge.secret_id == secret_id for edge in self._highlighted):
            return NodeState.LIT
        return NodeState.DIM

    def _target_state(self, target_key: str) -> NodeState:
        if not self._highlighted:
            return NodeState.PLAIN
        if self._focus == GraphFocus(FocusKind.TARGET, target_key):
            return NodeState.SELECTED
        if any(edge.target_key == target_key for edge in self._highlighted):
            return NodeState.LIT
        return NodeState.DIM

    def _edge_state(self, edge: GraphEdge) -> NodeState:
        if not self._highlighted:
            return NodeState.PLAIN
        return NodeState.LIT if edge in self._highlighted else NodeState.DIM

    def _paint_canvas(self, painter: QPainter) -> None:
        colors = self._context.colors
        widget_rect = self.rect()
        canvas_rect = QRectF(widget_rect).adjusted(0.5, 0.5, -0.5, -0.5)
        canvas_path = QPainterPath()
        canvas_path.addRoundedRect(canvas_rect, CANVAS_RADIUS, CANVAS_RADIUS)
        field_color = QColor(colors.field)
        painter.fillPath(canvas_path, field_color)
        painter.save()
        painter.setClipPath(canvas_path)
        dot_color = QColor(colors.line_strong)
        dot_pen = QPen(dot_color, 1)
        painter.setPen(dot_pen)
        for x in range(DOT_GRID_STEP // 2, self.width(), DOT_GRID_STEP):
            for y in range(DOT_GRID_STEP // 2, self.height(), DOT_GRID_STEP):
                painter.drawPoint(x, y)
        painter.restore()
        border_color = QColor(colors.line)
        border_pen = QPen(border_color, 1)
        painter.setPen(border_pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(canvas_path)

    def _paint_label(self, painter: QPainter, label: PlacedLabel) -> None:
        colors = self._context.colors
        rect = label.rect
        icon_pixmap = self._context.icons.pixmap(label.icon_name, colors.faint, LABEL_GLYPH_SIZE)
        icon_top = rect.center().y() - LABEL_GLYPH_SIZE / 2
        icon_point = QPointF(rect.left(), icon_top)
        painter.drawPixmap(icon_point, icon_pixmap)
        text_left = rect.left() + LABEL_GLYPH_SIZE + 6
        label_metrics = QFontMetricsF(self._label_font)
        text_width = label_metrics.horizontalAdvance(label.text)
        text_rect = QRectF(text_left, rect.top(), text_width + 2, rect.height())
        self._draw_text(painter, text_rect, label.text, self._label_font, colors.faint)
        count_text = str(label.count)
        count_rect = QRectF(text_rect.right() + 4, rect.top(), rect.right() - text_rect.right() - 4, rect.height())
        self._draw_text(painter, count_rect, count_text, self._count_font, colors.dim)

    def _paint_secret(self, painter: QPainter, secret_id: str, title: str) -> None:
        colors = self._context.colors
        rect = self._geometry.secret_rects[secret_id]
        state = self._secret_state(secret_id)
        painter.save()
        if state is NodeState.DIM:
            painter.setOpacity(DIM_OPACITY)
        self._paint_card(painter, rect, state)
        badge_rect = QRectF(rect.left() + CARD_INNER_PADDING, rect.center().y() - BADGE_SIZE / 2, BADGE_SIZE, BADGE_SIZE)
        self._paint_badge(painter, badge_rect, "key", is_accent=True)
        text_right = rect.right() - CARD_INNER_PADDING
        expiry_level = self._expiry_levels.get(secret_id)
        if expiry_level is not None:
            dot_center = QPointF(rect.right() - CARD_INNER_PADDING - EXPIRY_DOT_RADIUS, rect.center().y())
            dot_color = self._expiry_color(expiry_level)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(dot_color)
            painter.drawEllipse(dot_center, EXPIRY_DOT_RADIUS, EXPIRY_DOT_RADIUS)
            text_right -= EXPIRY_DOT_RADIUS * 2 + CARD_INNER_PADDING
        text_left = badge_rect.right() + CARD_INNER_PADDING
        text_rect = QRectF(text_left, rect.top(), text_right - text_left, rect.height())
        self._draw_text(painter, text_rect, title, self._title_font, colors.text_secondary)
        painter.restore()

    def _paint_target(self, painter: QPainter, target_key: str, title: str, icon_name: str) -> None:
        colors = self._context.colors
        card_rect = self._geometry.card_rects[target_key]
        head_rect = self._geometry.head_rects[target_key]
        state = self._target_state(target_key)
        painter.save()
        if state is NodeState.DIM:
            painter.setOpacity(DIM_OPACITY)
        self._paint_card(painter, card_rect, state)
        badge_rect = QRectF(head_rect.left() + CARD_INNER_PADDING, head_rect.center().y() - BADGE_SIZE / 2, BADGE_SIZE, BADGE_SIZE)
        self._paint_badge(painter, badge_rect, icon_name, is_accent=False)
        text_left = badge_rect.right() + CARD_INNER_PADDING
        text_rect = QRectF(text_left, head_rect.top(), head_rect.right() - CARD_INNER_PADDING - text_left, head_rect.height())
        self._draw_text(painter, text_rect, title, self._title_font, colors.text_secondary)
        card_path = QPainterPath()
        card_path.addRoundedRect(card_rect.adjusted(1, 1, -1, -1), CARD_RADIUS - 1, CARD_RADIUS - 1)
        painter.setClipPath(card_path)
        is_card_dim = state is NodeState.DIM
        for alias in self._geometry.aliases:
            if alias.edge.target_key == target_key:
                self._paint_alias(painter, alias, is_card_dim)
        painter.restore()

    def _paint_alias(self, painter: QPainter, alias: PlacedAlias, is_card_dim: bool) -> None:
        colors = self._context.colors
        rect = alias.rect
        state = self._edge_state(alias.edge)
        painter.save()
        if state is NodeState.DIM and not is_card_dim:
            painter.setOpacity(DIM_OPACITY)
        if state is NodeState.LIT:
            lit_color = QColor(colors.accent_soft)
            painter.fillRect(rect, lit_color)
        line_color = QColor(colors.line)
        line_pen = QPen(line_color, 1)
        painter.setPen(line_pen)
        top_y = rect.top() + 0.5
        line_start = QPointF(rect.left(), top_y)
        line_end = QPointF(rect.right(), top_y)
        painter.drawLine(line_start, line_end)
        text_color = colors.accent_text if state is NodeState.LIT else colors.text_secondary
        text_rect = rect.adjusted(ALIAS_TEXT_PADDING, 0, -CARD_INNER_PADDING, 0)
        self._draw_text(painter, text_rect, alias.edge.name, self._alias_font, text_color)
        painter.restore()

    def _paint_edges(self, painter: QPainter) -> None:
        state_order = {NodeState.DIM: 0, NodeState.PLAIN: 1, NodeState.LIT: 2}
        ordered_aliases = sorted(self._geometry.aliases, key=lambda alias: state_order[self._edge_state(alias.edge)])
        for alias in ordered_aliases:
            self._paint_edge(painter, alias)
        for secret_id, secret_rect in self._geometry.secret_rects.items():
            secret_edges = [alias.edge for alias in self._geometry.aliases if alias.edge.secret_id == secret_id]
            lit_edges = [edge for edge in secret_edges if self._edge_state(edge) is NodeState.LIT]
            port_edge = lit_edges[0] if lit_edges else secret_edges[0]
            port_center = QPointF(secret_rect.right(), secret_rect.center().y())
            self._paint_port(painter, port_center, port_edge)

    def _paint_edge(self, painter: QPainter, alias: PlacedAlias) -> None:
        secret_rect = self._geometry.secret_rects[alias.edge.secret_id]
        start = QPointF(secret_rect.right(), secret_rect.center().y())
        end = QPointF(alias.rect.left(), alias.rect.center().y())
        bend = max(MINIMUM_BEND, (end.x() - start.x()) * BEND_RATIO)
        path = QPainterPath(start)
        first_control = QPointF(start.x() + bend, start.y())
        second_control = QPointF(end.x() - bend, end.y())
        path.cubicTo(first_control, second_control, end)
        state = self._edge_state(alias.edge)
        edge_color = self._edge_color(alias.edge.secret_id)
        alpha_by_state = {NodeState.PLAIN: PLAIN_EDGE_ALPHA, NodeState.LIT: 1.0, NodeState.DIM: DIM_EDGE_ALPHA}
        edge_color.setAlphaF(alpha_by_state[state])
        edge_width = LIT_EDGE_WIDTH if state is NodeState.LIT else PLAIN_EDGE_WIDTH
        edge_pen = QPen(edge_color, edge_width)
        painter.setPen(edge_pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(path)
        self._paint_port(painter, end, alias.edge)

    def _paint_port(self, painter: QPainter, center: QPointF, edge: GraphEdge) -> None:
        port_color = self._edge_color(edge.secret_id)
        if self._edge_state(edge) is NodeState.DIM:
            port_color.setAlphaF(DIM_PORT_ALPHA)
        port_pen = QPen(port_color, PLAIN_EDGE_WIDTH)
        port_fill = QColor(self._context.colors.raised)
        painter.setPen(port_pen)
        painter.setBrush(port_fill)
        painter.drawEllipse(center, PORT_RADIUS, PORT_RADIUS)

    def _paint_card(self, painter: QPainter, rect: QRectF, state: NodeState) -> None:
        colors = self._context.colors
        border_colors = {NodeState.SELECTED: colors.accent, NodeState.LIT: colors.accent_line}
        border_color = QColor(border_colors.get(state, colors.line_strong))
        border_pen = QPen(border_color, 1)
        fill_color = QColor(colors.raised)
        painter.setPen(border_pen)
        painter.setBrush(fill_color)
        card_rect = rect.adjusted(0.5, 0.5, -0.5, -0.5)
        painter.drawRoundedRect(card_rect, CARD_RADIUS, CARD_RADIUS)

    def _paint_badge(self, painter: QPainter, rect: QRectF, icon_name: str, is_accent: bool) -> None:
        colors = self._context.colors
        fill_color = QColor(colors.accent_soft if is_accent else colors.neutral_soft)
        border_color = QColor(colors.accent_line if is_accent else colors.neutral_line)
        glyph_color = colors.accent_text if is_accent else colors.neutral_icon
        border_pen = QPen(border_color, 1)
        painter.setPen(border_pen)
        painter.setBrush(fill_color)
        badge_rect = rect.adjusted(0.5, 0.5, -0.5, -0.5)
        painter.drawRoundedRect(badge_rect, BADGE_RADIUS, BADGE_RADIUS)
        glyph_pixmap = self._context.icons.pixmap(icon_name, glyph_color, BADGE_GLYPH_SIZE)
        glyph_offset = (BADGE_SIZE - BADGE_GLYPH_SIZE) / 2
        glyph_point = QPointF(rect.left() + glyph_offset, rect.top() + glyph_offset)
        painter.drawPixmap(glyph_point, glyph_pixmap)

    def _draw_text(self, painter: QPainter, rect: QRectF, text: str, font: QFont, color: str) -> None:
        metrics = QFontMetricsF(font)
        available_width = max(rect.width(), 0)
        elided_text = metrics.elidedText(text, Qt.TextElideMode.ElideRight, available_width)
        text_color = QColor(color)
        text_pen = QPen(text_color)
        painter.setFont(font)
        painter.setPen(text_pen)
        alignment = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        painter.drawText(rect, alignment, elided_text)

    def _edge_color(self, secret_id: str) -> QColor:
        expiry_level = self._expiry_levels.get(secret_id)
        if expiry_level is None:
            return QColor(self._context.colors.accent_text)
        return self._expiry_color(expiry_level)

    def _expiry_color(self, expiry_level: ExpiryLevel) -> QColor:
        colors = self._context.colors
        color_text = colors.red if expiry_level is ExpiryLevel.EXPIRED else colors.amber
        return QColor(color_text)

    def _make_font(self, pixel_size: int, weight: QFont.Weight) -> QFont:
        base_font = self.font()
        font = QFont(base_font)
        font.setPixelSize(pixel_size)
        font.setWeight(weight)
        return font

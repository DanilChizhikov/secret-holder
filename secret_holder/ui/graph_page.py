from collections.abc import Callable
from datetime import date

from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from secret_holder.domain.dependency_graph import (
    DependencyGraph,
    DependencyGraphBuilder,
    FocusKind,
    GraphFocus,
    GraphQuery,
)
from secret_holder.domain.entry import Entry, EntryKind
from secret_holder.domain.expiry import ExpiryLevel, evaluate_expiry
from secret_holder.domain.secret_usage import UsageKind
from secret_holder.storage.vault import Vault
from secret_holder.ui.entry_actions import EntryActions
from secret_holder.ui.graph_detail_panel import GraphDetailPanelBuilder
from secret_holder.ui.plural import plural
from secret_holder.ui.ui_context import UiContext
from secret_holder.ui.usage_kind_looks import USAGE_KIND_LOOKS
from secret_holder.ui.widgets.dependency_graph_view import DependencyGraphView
from secret_holder.ui.widgets.factory import WidgetFactory
from secret_holder.ui.widgets.flow_layout import FlowLayout

PAGE_TITLE = "Граф зависимостей"
EMPTY_SUBTITLE = "Где используется каждый секрет и как он там называется."
SEARCH_ICON_SIZE = 14
CHIP_ICON_SIZE = 12
EMPTY_ICON_SIZE = 46
EMPTY_GLYPH_SIZE = 22
HINT_ICON_SIZE = 13
LEGEND_LINE_WIDTH = 16
LEGEND_LINE_HEIGHT = 2
LEGEND_ITEMS = (("ok", "действует"), ("amber", "скоро истекает"), ("red", "истёк"))
HINT_TEXT = (
    "Нажмите на секрет, чтобы увидеть, где он используется, или на репозиторий, сайт, приложение — чтобы увидеть, "
    "какие секреты там лежат. Перед заменой истекающего токена здесь видно все места, где его нужно обновить."
)


class GraphPage(QWidget):
    def __init__(self, vault: Vault, actions: EntryActions, context: UiContext, today_provider: Callable[[], date], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._vault = vault
        self._actions = actions
        self._context = context
        self._factory = WidgetFactory(context)
        self._today_provider = today_provider
        self._graph_builder = DependencyGraphBuilder()
        self._detail_builder = GraphDetailPanelBuilder(context, actions)
        self._kind_filter: UsageKind | None = None
        self._focus: GraphFocus | None = None
        self._build_layout()

    @property
    def focus(self) -> GraphFocus | None:
        return self._focus

    def refresh(self) -> None:
        entries = self._vault.list_entries()
        full_graph = self._graph_builder.build(entries, GraphQuery())
        self._clear_sections()
        self._update_subtitle(full_graph)
        has_links = bool(full_graph.targets)
        self._filters.setVisible(has_links)
        if not has_links:
            self._focus = None
            self._graph_block.hide()
            empty_state = self._build_empty_state(entries)
            self._sections_layout.addWidget(empty_state)
            return
        self._rebuild_chips(full_graph)
        search_text = self._search_input.text()
        query = GraphQuery(text=search_text, kind=self._kind_filter)
        graph = self._graph_builder.build(entries, query)
        if not graph.targets:
            self._graph_block.hide()
            no_results = self._build_no_results_state()
            self._sections_layout.addWidget(no_results)
            return
        if not graph.highlighted_edges(self._focus):
            self._focus = None
        expiry_levels = self._expiry_levels(entries)
        self._graph_view.set_graph(graph, expiry_levels, self._focus)
        self._graph_block.show()
        self._add_detail_section(full_graph, expiry_levels)
        self._add_unlinked_section(full_graph)

    def focus_secret(self, entry_id: str) -> None:
        self._kind_filter = None
        self._focus = GraphFocus(FocusKind.SECRET, entry_id)
        self._clear_search()
        self.refresh()
        self._scroll_area.verticalScrollBar().setValue(0)

    def focus_search(self) -> None:
        self._search_input.setFocus()
        self._search_input.selectAll()

    def _build_layout(self) -> None:
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        self._scroll_area = QScrollArea()
        self._scroll_area.setWidgetResizable(True)
        self._scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        canvas = QWidget()
        canvas.setObjectName("pageCanvas")
        layout = QVBoxLayout(canvas)
        layout.setContentsMargins(18, 20, 18, 20)
        layout.setSpacing(0)
        title_label = self._factory.label(PAGE_TITLE, "pageTitle")
        self._subtitle_label = self._factory.label(EMPTY_SUBTITLE, "pageSubtitle", word_wrap=True)
        self._filters = self._build_filters()
        self._graph_block = self._build_graph_block()
        sections = QWidget()
        self._sections_layout = QVBoxLayout(sections)
        self._sections_layout.setContentsMargins(0, 0, 0, 0)
        self._sections_layout.setSpacing(0)
        layout.addWidget(title_label)
        layout.addSpacing(5)
        layout.addWidget(self._subtitle_label)
        layout.addSpacing(16)
        layout.addWidget(self._filters)
        layout.addWidget(self._graph_block)
        layout.addWidget(sections)
        layout.addStretch(1)
        self._scroll_area.setWidget(canvas)
        outer_layout.addWidget(self._scroll_area)

    def _build_filters(self) -> QWidget:
        filters = QWidget()
        layout = QVBoxLayout(filters)
        layout.setContentsMargins(0, 0, 0, 12)
        layout.setSpacing(9)
        self._search_input = QLineEdit()
        self._search_input.setObjectName("searchField")
        self._search_input.setPlaceholderText("Найти секрет, репозиторий или имя")
        self._search_input.setClearButtonEnabled(True)
        search_icon = self._context.icons.icon("search", self._context.colors.faint, SEARCH_ICON_SIZE)
        self._search_input.addAction(search_icon, QLineEdit.ActionPosition.LeadingPosition)
        self._search_input.textChanged.connect(self.refresh)
        chips_container = QWidget()
        self._chips_layout = FlowLayout(chips_container, spacing=5)
        layout.addWidget(self._search_input)
        layout.addWidget(chips_container)
        return filters

    def _build_graph_block(self) -> QWidget:
        block = QWidget()
        layout = QVBoxLayout(block)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        self._graph_view = DependencyGraphView(self._context)
        self._graph_view.secret_clicked.connect(self._toggle_secret_focus)
        self._graph_view.target_clicked.connect(self._toggle_target_focus)
        legend = self._build_legend()
        layout.addWidget(self._graph_view)
        layout.addWidget(legend)
        return block

    def _build_legend(self) -> QWidget:
        legend = QWidget()
        layout = QHBoxLayout(legend)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(14)
        for tone, text in LEGEND_ITEMS:
            item = self._build_legend_item(tone, text)
            layout.addLayout(item)
        layout.addStretch(1)
        return legend

    def _build_legend_item(self, tone: str, text: str) -> QHBoxLayout:
        item = QHBoxLayout()
        item.setSpacing(6)
        line = QFrame()
        line.setObjectName("legendLine")
        line.setProperty("tone", tone)
        line.setFixedSize(LEGEND_LINE_WIDTH, LEGEND_LINE_HEIGHT)
        text_label = self._factory.label(text, "legendText")
        item.addWidget(line, 0, Qt.AlignmentFlag.AlignVCenter)
        item.addWidget(text_label)
        return item

    def _update_subtitle(self, full_graph: DependencyGraph) -> None:
        if not full_graph.targets:
            self._subtitle_label.setText(EMPTY_SUBTITLE)
            return
        secrets_text = plural(len(full_graph.secrets), "секрет используется", "секрета используются", "секретов используются")
        places_text = plural(len(full_graph.targets), "месте", "местах", "местах")
        links_text = plural(len(full_graph.edges), "связь", "связи", "связей")
        subtitle = f"{secrets_text} в {places_text}, {links_text}. Нажмите на узел, чтобы подсветить его связи."
        self._subtitle_label.setText(subtitle)

    def _rebuild_chips(self, full_graph: DependencyGraph) -> None:
        while self._chips_layout.count():
            item = self._chips_layout.takeAt(0)
            item.widget().deleteLater()
        target_counts = full_graph.target_counts()
        total_count = len(full_graph.targets)
        all_chip = self._create_chip("Все", total_count, None)
        self._chips_layout.addWidget(all_chip)
        for kind, look in USAGE_KIND_LOOKS.items():
            kind_count = target_counts.get(kind, 0)
            if kind_count:
                chip = self._create_chip(look.chip_title, kind_count, kind)
                self._chips_layout.addWidget(chip)
        self._chips_layout.invalidate()

    def _create_chip(self, text: str, count: int, kind: UsageKind | None) -> QPushButton:
        chip = QPushButton(f"{text}  {count}")
        chip.setObjectName("chip")
        chip.setCheckable(True)
        chip.setChecked(self._kind_filter is kind)
        chip.setCursor(Qt.CursorShape.PointingHandCursor)
        if kind is not None:
            colors = self._context.colors
            icon_name = USAGE_KIND_LOOKS[kind].icon_name
            icon = self._context.icons.icon(icon_name, colors.muted, CHIP_ICON_SIZE, colors.accent_text)
            icon_size = QSize(CHIP_ICON_SIZE, CHIP_ICON_SIZE)
            chip.setIcon(icon)
            chip.setIconSize(icon_size)
        chip.clicked.connect(lambda: self._select_kind(kind))
        return chip

    def _select_kind(self, kind: UsageKind | None) -> None:
        self._kind_filter = kind
        self.refresh()

    def _toggle_secret_focus(self, secret_id: str) -> None:
        secret_focus = GraphFocus(FocusKind.SECRET, secret_id)
        self._toggle_focus(secret_focus)

    def _toggle_target_focus(self, target_key: str) -> None:
        target_focus = GraphFocus(FocusKind.TARGET, target_key)
        self._toggle_focus(target_focus)

    def _toggle_focus(self, focus: GraphFocus) -> None:
        self._focus = None if self._focus == focus else focus
        self.refresh()

    def _clear_focus(self) -> None:
        self._focus = None
        self.refresh()

    def _expiry_levels(self, entries: list[Entry]) -> dict[str, ExpiryLevel]:
        today = self._today_provider()
        expiry_levels: dict[str, ExpiryLevel] = {}
        for entry in entries:
            expiry_notice = evaluate_expiry(entry, today)
            if expiry_notice is not None:
                expiry_levels[entry.id] = expiry_notice.level
        return expiry_levels

    def _add_detail_section(self, full_graph: DependencyGraph, expiry_levels: dict[str, ExpiryLevel]) -> None:
        detail_panel = self._build_detail_panel(full_graph, expiry_levels)
        if detail_panel is None:
            hint_row = self._build_hint()
            self._sections_layout.addWidget(hint_row)
            return
        clear_button = self._factory.button("Снять выделение", "quiet")
        clear_button.clicked.connect(self._clear_focus)
        section_header = self._build_section_header("ВЫБРАНО", None, clear_button)
        self._sections_layout.addWidget(section_header)
        self._sections_layout.addWidget(detail_panel)

    def _build_detail_panel(self, full_graph: DependencyGraph, expiry_levels: dict[str, ExpiryLevel]) -> QFrame | None:
        if self._focus is None:
            return None
        if self._focus.kind is FocusKind.SECRET:
            secret = self._vault.get_entry(self._focus.key)
            if secret is None:
                return None
            today = self._today_provider()
            expiry_notice = evaluate_expiry(secret, today)
            return self._detail_builder.build_secret_panel(secret, expiry_notice)
        target = full_graph.target(self._focus.key)
        if target is None:
            return None
        secrets_by_id = {secret.id: secret for secret in full_graph.secrets}
        return self._detail_builder.build_target_panel(target, secrets_by_id, expiry_levels)

    def _add_unlinked_section(self, full_graph: DependencyGraph) -> None:
        if not full_graph.unlinked:
            return
        unlinked_count = len(full_graph.unlinked)
        section_header = self._build_section_header("НЕ ПРИВЯЗАНЫ", unlinked_count, None)
        chips_container = QWidget()
        chips_layout = FlowLayout(chips_container, spacing=5)
        for secret in full_graph.unlinked:
            chip = self._create_unlinked_chip(secret)
            chips_layout.addWidget(chip)
        self._sections_layout.addWidget(section_header)
        self._sections_layout.addWidget(chips_container)

    def _create_unlinked_chip(self, secret: Entry) -> QPushButton:
        chip = QPushButton(secret.title)
        chip.setObjectName("chip")
        chip.setToolTip("Указать, где используется")
        chip.setCursor(Qt.CursorShape.PointingHandCursor)
        colors = self._context.colors
        icon = self._context.icons.icon("key", colors.muted, CHIP_ICON_SIZE)
        icon_size = QSize(CHIP_ICON_SIZE, CHIP_ICON_SIZE)
        chip.setIcon(icon)
        chip.setIconSize(icon_size)
        chip.clicked.connect(lambda: self._actions.edit_entry(secret.id))
        return chip

    def _build_section_header(self, title: str, count: int | None, trailing_widget: QWidget | None) -> QWidget:
        header = QWidget()
        layout = QHBoxLayout(header)
        layout.setContentsMargins(0, 18, 0, 9)
        layout.setSpacing(8)
        title_label = self._factory.label(title, "sectionLabel")
        layout.addWidget(title_label)
        if count is not None:
            count_text = str(count)
            count_label = self._factory.label(count_text, "sectionCount")
            layout.addWidget(count_label)
        layout.addStretch(1)
        if trailing_widget is not None:
            layout.addWidget(trailing_widget)
        return header

    def _build_hint(self) -> QWidget:
        hint_row = QWidget()
        layout = QHBoxLayout(hint_row)
        layout.setContentsMargins(0, 14, 0, 0)
        layout.setSpacing(8)
        icon_label = self._factory.label("", "hint")
        icon_pixmap = self._context.icons.pixmap("info", self._context.colors.faint, HINT_ICON_SIZE)
        icon_label.setPixmap(icon_pixmap)
        text_label = self._factory.label(HINT_TEXT, "hint", word_wrap=True)
        layout.addWidget(icon_label, 0, Qt.AlignmentFlag.AlignTop)
        layout.addWidget(text_label, 1)
        return hint_row

    def _build_empty_state(self, entries: list[Entry]) -> QFrame:
        frame = QFrame()
        frame.setObjectName("entryList")
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(20, 38, 20, 38)
        layout.setSpacing(12)
        icon_badge = self._factory.icon_badge("graph", "emptyIcon", "", EMPTY_ICON_SIZE, EMPTY_GLYPH_SIZE, self._context.colors.accent_text)
        title_label = self._factory.label("Связей пока нет", "emptyTitle")
        empty_text = "Откройте секрет и добавьте, где он используется: репозиторий GitHub, сайт или приложение, и под каким именем он там лежит."
        text_label = self._factory.label(empty_text, "emptyText", word_wrap=True)
        text_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        action_button = self._build_empty_action(entries)
        layout.addWidget(icon_badge, 0, Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(title_label, 0, Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(text_label)
        layout.addWidget(action_button, 0, Qt.AlignmentFlag.AlignHCenter)
        return frame

    def _build_empty_action(self, entries: list[Entry]) -> QPushButton:
        first_secret = next((entry for entry in entries if entry.is_secret), None)
        if first_secret is None:
            add_button = self._factory.button("Добавить секрет", "primary", "plus")
            add_button.clicked.connect(lambda: self._actions.add_entry(EntryKind.SECRET))
            return add_button
        edit_button = self._factory.button(f"Указать, где используется «{first_secret.title}»", "primary", "plus")
        edit_button.clicked.connect(lambda: self._actions.edit_entry(first_secret.id))
        return edit_button

    def _build_no_results_state(self) -> QFrame:
        frame = QFrame()
        frame.setObjectName("entryList")
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(20, 30, 20, 30)
        layout.setSpacing(12)
        search_text = self._search_input.text().strip()
        message = "Ничего не найдено"
        if search_text:
            message += f" по запросу «{search_text}»"
        text_label = self._factory.label(f"{message}.", "emptyText", word_wrap=True)
        text_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        reset_button = self._factory.button("Сбросить фильтры", "quiet")
        reset_button.clicked.connect(self._reset_filters)
        layout.addWidget(text_label)
        layout.addWidget(reset_button, 0, Qt.AlignmentFlag.AlignHCenter)
        return frame

    def _reset_filters(self) -> None:
        self._kind_filter = None
        self._clear_search()
        self.refresh()

    def _clear_search(self) -> None:
        self._search_input.blockSignals(True)
        self._search_input.clear()
        self._search_input.blockSignals(False)

    def _clear_sections(self) -> None:
        while self._sections_layout.count():
            item = self._sections_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.hide()
                widget.deleteLater()

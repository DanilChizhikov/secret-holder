from collections.abc import Callable
from datetime import date

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from secret_holder.domain.entry import Entry, EntryKind
from secret_holder.domain.entry_filter import EntryFilter, EntryQuery
from secret_holder.domain.expiry import evaluate_expiry
from secret_holder.domain.tags import count_tags
from secret_holder.storage.vault import Vault
from secret_holder.ui.entry_actions import EntryActions
from secret_holder.ui.entry_row import EntryRow
from secret_holder.ui.ui_context import UiContext
from secret_holder.ui.widgets.factory import WidgetFactory
from secret_holder.ui.widgets.flow_layout import FlowLayout

PAGE_TEXTS = {
    None: ("Все записи", "Секреты и ссылки в одном месте. «Копировать» кладёт значение в буфер.", "Добавить"),
    EntryKind.SECRET: ("Секреты", "Токены и ключи. Значения хранятся в Связке ключей macOS.", "Добавить секрет"),
    EntryKind.LINK: ("Ссылки", "Сайты, которые нужны под рукой. Скопируйте адрес или откройте в браузере.", "Добавить ссылку"),
}
SECTION_TITLES = {EntryKind.SECRET: "СЕКРЕТЫ", EntryKind.LINK: "ССЫЛКИ"}
SEARCH_ICON_SIZE = 14
EMPTY_ICON_SIZE = 46
EMPTY_GLYPH_SIZE = 22
HINT_ICON_SIZE = 13


class EntriesPage(QWidget):
    import_requested = Signal()
    graph_requested = Signal(str)

    def __init__(self, vault: Vault, actions: EntryActions, context: UiContext, today_provider: Callable[[], date], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._vault = vault
        self._actions = actions
        self._context = context
        self._factory = WidgetFactory(context)
        self._today_provider = today_provider
        self._entry_filter = EntryFilter()
        self._kind: EntryKind | None = None
        self._active_tag: str | None = None
        self._revealed_values: dict[str, str] = {}
        self._rows: dict[str, EntryRow] = {}
        self._build_layout()

    def show_kind(self, kind: EntryKind | None) -> None:
        self._kind = kind
        self._active_tag = None
        title, subtitle, add_text = PAGE_TEXTS[kind]
        self._title_label.setText(title)
        self._subtitle_label.setText(subtitle)
        self._add_button.setText(add_text)
        self.refresh()

    def focus_search(self) -> None:
        self._search_input.setFocus()
        self._search_input.selectAll()

    def conceal_all(self) -> None:
        for entry_id in list(self._revealed_values):
            row = self._rows.get(entry_id)
            if row is not None:
                row.set_revealed_value(None)
        self._revealed_values.clear()

    def refresh(self) -> None:
        all_entries = self._vault.list_entries()
        scoped_entries = [entry for entry in all_entries if self._kind is None or entry.kind is self._kind]
        existing_ids = {entry.id for entry in all_entries}
        self._revealed_values = {key: value for key, value in self._revealed_values.items() if key in existing_ids}
        known_tags = {tag for entry in scoped_entries for tag in entry.tags}
        if self._active_tag not in known_tags:
            self._active_tag = None
        self._clear_results()
        has_entries = bool(all_entries)
        self._filters.setVisible(has_entries)
        self._hint_row.setVisible(has_entries)
        if not has_entries:
            empty_state = self._build_empty_vault_state()
            self._results_layout.addWidget(empty_state)
            return
        self._rebuild_tags(scoped_entries)
        query_text = self._search_input.text()
        query = EntryQuery(text=query_text, kind=self._kind, tag=self._active_tag)
        visible_entries = self._entry_filter.apply(all_entries, query)
        if not visible_entries:
            no_results = self._build_no_results_state()
            self._results_layout.addWidget(no_results)
            return
        self._add_entry_sections(visible_entries)

    def _build_layout(self) -> None:
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        canvas = QWidget()
        canvas.setObjectName("pageCanvas")
        layout = QVBoxLayout(canvas)
        layout.setContentsMargins(18, 20, 18, 20)
        layout.setSpacing(0)
        header = self._build_header()
        self._filters = self._build_filters()
        results = QWidget()
        self._results_layout = QVBoxLayout(results)
        self._results_layout.setContentsMargins(0, 0, 0, 0)
        self._results_layout.setSpacing(0)
        self._hint_row = self._build_hint()
        layout.addWidget(header)
        layout.addSpacing(16)
        layout.addWidget(self._filters)
        layout.addWidget(results)
        layout.addWidget(self._hint_row)
        layout.addStretch(1)
        scroll_area.setWidget(canvas)
        outer_layout.addWidget(scroll_area)

    def _build_header(self) -> QWidget:
        header = QWidget()
        layout = QHBoxLayout(header)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        text_column = QVBoxLayout()
        text_column.setSpacing(5)
        self._title_label = self._factory.label("", "pageTitle")
        self._subtitle_label = self._factory.label("", "pageSubtitle", word_wrap=True)
        text_column.addWidget(self._title_label)
        text_column.addWidget(self._subtitle_label)
        self._add_button = self._factory.button("Добавить", "primary", "plus")
        self._add_button.clicked.connect(self._request_add)
        layout.addLayout(text_column, 1)
        layout.addWidget(self._add_button, 0, Qt.AlignmentFlag.AlignTop)
        return header

    def _build_filters(self) -> QWidget:
        filters = QWidget()
        layout = QVBoxLayout(filters)
        layout.setContentsMargins(0, 0, 0, 12)
        layout.setSpacing(9)
        self._search_input = QLineEdit()
        self._search_input.setObjectName("searchField")
        self._search_input.setPlaceholderText("Найти по названию, логину, адресу, тегу")
        self._search_input.setClearButtonEnabled(True)
        search_icon = self._context.icons.icon("search", self._context.colors.faint, SEARCH_ICON_SIZE)
        self._search_input.addAction(search_icon, QLineEdit.ActionPosition.LeadingPosition)
        self._search_input.textChanged.connect(self.refresh)
        self._search_input.returnPressed.connect(self._copy_single_result)
        tags_container = QWidget()
        self._tags_layout = FlowLayout(tags_container, spacing=5)
        layout.addWidget(self._search_input)
        layout.addWidget(tags_container)
        return filters

    def _build_hint(self) -> QWidget:
        hint_row = QWidget()
        layout = QHBoxLayout(hint_row)
        layout.setContentsMargins(0, 14, 0, 0)
        layout.setSpacing(8)
        icon_label = self._factory.label("", "hint")
        icon_pixmap = self._context.icons.pixmap("info", self._context.colors.faint, HINT_ICON_SIZE)
        icon_label.setPixmap(icon_pixmap)
        hint_text = "Секреты в буфере помечаются как скрытые, поэтому менеджеры буфера обмена их не сохраняют. Любую запись можно скопировать из меню в строке меню."
        text_label = self._factory.label(hint_text, "hint", word_wrap=True)
        layout.addWidget(icon_label, 0, Qt.AlignmentFlag.AlignTop)
        layout.addWidget(text_label, 1)
        return hint_row

    def _rebuild_tags(self, scoped_entries: list[Entry]) -> None:
        while self._tags_layout.count():
            item = self._tags_layout.takeAt(0)
            item.widget().deleteLater()
        scoped_count = len(scoped_entries)
        all_chip = self._create_chip("Все", scoped_count, None)
        self._tags_layout.addWidget(all_chip)
        for tag, count in count_tags(scoped_entries):
            chip = self._create_chip(tag, count, tag)
            self._tags_layout.addWidget(chip)
        self._tags_layout.invalidate()

    def _create_chip(self, text: str, count: int, tag: str | None) -> QPushButton:
        chip = QPushButton(f"{text}  {count}")
        chip.setObjectName("chip")
        chip.setCheckable(True)
        chip.setChecked(self._active_tag == tag)
        chip.setCursor(Qt.CursorShape.PointingHandCursor)
        chip.clicked.connect(lambda: self._select_tag(tag))
        return chip

    def _select_tag(self, tag: str | None) -> None:
        self._active_tag = tag
        self.refresh()

    def _add_entry_sections(self, visible_entries: list[Entry]) -> None:
        if self._kind is not None:
            entry_list = self._build_entry_list(visible_entries)
            self._results_layout.addWidget(entry_list)
            return
        for kind in (EntryKind.SECRET, EntryKind.LINK):
            kind_entries = [entry for entry in visible_entries if entry.kind is kind]
            if not kind_entries:
                continue
            section_count = len(kind_entries)
            is_first_section = self._results_layout.count() == 0
            section_header = self._build_section_header(SECTION_TITLES[kind], section_count, is_first_section)
            entry_list = self._build_entry_list(kind_entries)
            self._results_layout.addWidget(section_header)
            self._results_layout.addWidget(entry_list)

    def _build_section_header(self, title: str, count: int, is_first: bool) -> QWidget:
        header = QWidget()
        layout = QHBoxLayout(header)
        top_margin = 4 if is_first else 18
        layout.setContentsMargins(0, top_margin, 0, 9)
        layout.setSpacing(8)
        title_label = self._factory.label(title, "sectionLabel")
        count_text = str(count)
        count_label = self._factory.label(count_text, "sectionCount")
        layout.addWidget(title_label)
        layout.addWidget(count_label)
        layout.addStretch(1)
        return header

    def _build_entry_list(self, entries: list[Entry]) -> QFrame:
        entry_list = QFrame()
        entry_list.setObjectName("entryList")
        layout = QVBoxLayout(entry_list)
        layout.setContentsMargins(1, 1, 1, 1)
        layout.setSpacing(0)
        today = self._today_provider()
        for index, entry in enumerate(entries):
            expiry_notice = evaluate_expiry(entry, today)
            row = EntryRow(entry, self._context, index == 0, expiry_notice)
            self._connect_row(row)
            revealed_value = self._revealed_values.get(entry.id)
            if revealed_value is not None:
                row.set_revealed_value(revealed_value)
            layout.addWidget(row)
            self._rows[entry.id] = row
        return entry_list

    def _connect_row(self, row: EntryRow) -> None:
        row.copy_requested.connect(self._copy)
        row.reveal_requested.connect(self._toggle_reveal)
        row.open_requested.connect(self._actions.open_link)
        row.edit_requested.connect(self._actions.edit_entry)
        row.graph_requested.connect(self.graph_requested.emit)

    def _copy(self, entry_id: str) -> None:
        was_copied = self._actions.copy(entry_id)
        row = self._rows.get(entry_id)
        if was_copied and row is not None:
            row.show_copied()

    def _copy_single_result(self) -> None:
        if len(self._rows) == 1:
            only_entry_id = next(iter(self._rows))
            self._copy(only_entry_id)

    def _toggle_reveal(self, entry_id: str) -> None:
        row = self._rows.get(entry_id)
        if row is None:
            return
        if entry_id in self._revealed_values:
            del self._revealed_values[entry_id]
            row.set_revealed_value(None)
            return
        secret_value = self._actions.read_secret(entry_id)
        if secret_value is not None:
            self._revealed_values[entry_id] = secret_value
            row.set_revealed_value(secret_value)

    def _build_empty_vault_state(self) -> QFrame:
        frame = QFrame()
        frame.setObjectName("entryList")
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(20, 38, 20, 38)
        layout.setSpacing(12)
        layout.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        icon_badge = self._factory.icon_badge("vault", "emptyIcon", "", EMPTY_ICON_SIZE, EMPTY_GLYPH_SIZE, self._context.colors.accent_text)
        title_label = self._factory.label("Здесь пока пусто", "emptyTitle")
        text_label = self._factory.label("Добавьте первый токен или ссылку, либо импортируйте резервную копию.", "emptyText", word_wrap=True)
        text_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        buttons_row = QHBoxLayout()
        buttons_row.setSpacing(8)
        add_button = self._factory.button("Добавить запись", "primary", "plus")
        add_button.clicked.connect(self._request_add)
        import_button = self._factory.button("Импортировать", "quiet", "download")
        import_button.clicked.connect(self.import_requested.emit)
        buttons_row.addStretch(1)
        buttons_row.addWidget(add_button)
        buttons_row.addWidget(import_button)
        buttons_row.addStretch(1)
        layout.addWidget(icon_badge, 0, Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(title_label, 0, Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(text_label)
        layout.addLayout(buttons_row)
        return frame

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
        if self._active_tag:
            message += f" с тегом {self._active_tag}"
        text_label = self._factory.label(f"{message}.", "emptyText", word_wrap=True)
        text_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        reset_button = self._factory.button("Сбросить фильтры", "quiet")
        reset_button.clicked.connect(self._reset_filters)
        layout.addWidget(text_label)
        layout.addWidget(reset_button, 0, Qt.AlignmentFlag.AlignHCenter)
        return frame

    def _reset_filters(self) -> None:
        self._active_tag = None
        self._search_input.blockSignals(True)
        self._search_input.clear()
        self._search_input.blockSignals(False)
        self.refresh()

    def _request_add(self) -> None:
        default_kind = self._kind or EntryKind.SECRET
        self._actions.add_entry(default_kind)

    def _clear_results(self) -> None:
        self._rows.clear()
        while self._results_layout.count():
            item = self._results_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from secret_holder.domain.dependency_graph import GraphEdge, GraphTarget
from secret_holder.domain.entry import Entry
from secret_holder.domain.expiry import ExpiryLevel, ExpiryNotice
from secret_holder.domain.secret_usage import SecretUsage
from secret_holder.ui.entry_actions import EntryActions
from secret_holder.ui.plural import plural
from secret_holder.ui.ui_context import UiContext
from secret_holder.ui.usage_kind_looks import USAGE_KIND_LOOKS
from secret_holder.ui.widgets.elided_label import ElidedLabel
from secret_holder.ui.widgets.factory import WidgetFactory

HEAD_ICON_SIZE = 32
HEAD_GLYPH_SIZE = 16
ROW_BADGE_SIZE = 22
ROW_GLYPH_SIZE = 12
NOTE_GLYPH_SIZE = 13
EXPIRY_DOT_SIZE = 6
USAGE_NAME_MAX_WIDTH = 170


class GraphDetailPanelBuilder:
    def __init__(self, context: UiContext, actions: EntryActions) -> None:
        self._context = context
        self._actions = actions
        self._factory = WidgetFactory(context)

    def build_secret_panel(self, secret: Entry, expiry_notice: ExpiryNotice | None) -> QFrame:
        panel, layout = self._panel()
        places_text = plural(len(secret.usages), "месте", "местах", "местах")
        meta_text = f"Используется в {places_text}"
        if secret.username:
            meta_text += f" · {secret.username}"
        head = self._build_head("key", "secret", secret.title, meta_text, expiry_notice)
        copy_button = self._factory.button("Копировать", "primary", "copy")
        copy_button.clicked.connect(lambda: self._actions.copy(secret.id))
        edit_button = self._factory.icon_button("more", "Изменить")
        edit_button.clicked.connect(lambda: self._actions.edit_entry(secret.id))
        head.layout().addWidget(copy_button)
        head.layout().addWidget(edit_button)
        layout.addWidget(head)
        if expiry_notice is not None:
            note = self._build_expiry_note(expiry_notice)
            layout.addWidget(note)
        for usage in secret.usages:
            usage_row = self._build_usage_row(usage)
            layout.addWidget(usage_row)
        return panel

    def build_target_panel(self, target: GraphTarget, secrets: dict[str, Entry], expiry_levels: dict[str, ExpiryLevel]) -> QFrame:
        panel, layout = self._panel()
        look = USAGE_KIND_LOOKS[target.kind]
        secrets_text = plural(len(target.edges), "секрет", "секрета", "секретов")
        meta_text = f"{look.name} · {secrets_text}"
        head = self._build_head(look.icon_name, "neutral", target.title, meta_text, None)
        if target.url:
            open_button = self._build_open_button(target.url)
            head.layout().addWidget(open_button)
        layout.addWidget(head)
        for edge in target.edges:
            secret = secrets.get(edge.secret_id)
            if secret is None:
                continue
            expiry_level = expiry_levels.get(secret.id)
            secret_row = self._build_secret_row(secret, edge, expiry_level)
            layout.addWidget(secret_row)
        return panel

    def _panel(self) -> tuple[QFrame, QVBoxLayout]:
        panel = QFrame()
        panel.setObjectName("panel")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(1, 1, 1, 1)
        layout.setSpacing(0)
        return panel, layout

    def _build_head(self, icon_name: str, kind: str, title: str, meta_text: str, expiry_notice: ExpiryNotice | None) -> QFrame:
        colors = self._context.colors
        head = QFrame()
        head.setObjectName("detailHead")
        layout = QHBoxLayout(head)
        layout.setContentsMargins(12, 10, 10, 10)
        layout.setSpacing(11)
        glyph_color = colors.accent_text if kind == "secret" else colors.neutral_icon
        icon_badge = self._factory.icon_badge(icon_name, "rowIcon", kind, HEAD_ICON_SIZE, HEAD_GLYPH_SIZE, glyph_color)
        text_column = QVBoxLayout()
        text_column.setSpacing(4)
        title_row = QHBoxLayout()
        title_row.setSpacing(7)
        title_label = ElidedLabel(title)
        title_label.setObjectName("rowTitle")
        title_row.addWidget(title_label)
        if expiry_notice is not None:
            expiry_badge = self._build_expiry_badge(expiry_notice)
            title_row.addWidget(expiry_badge)
        title_row.addStretch(1)
        meta_label = ElidedLabel(meta_text)
        meta_label.setObjectName("rowMeta")
        text_column.addLayout(title_row)
        text_column.addWidget(meta_label)
        layout.addWidget(icon_badge)
        layout.addLayout(text_column, 1)
        return head

    def _build_expiry_badge(self, expiry_notice: ExpiryNotice) -> QLabel:
        badge = self._factory.label(expiry_notice.short_text, "badge")
        badge.setToolTip(expiry_notice.text)
        badge.setProperty("tone", self._tone(expiry_notice.level))
        return badge

    def _build_expiry_note(self, expiry_notice: ExpiryNotice) -> QFrame:
        tone = self._tone(expiry_notice.level)
        note = QFrame()
        note.setObjectName("detailNote")
        note.setProperty("tone", tone)
        layout = QHBoxLayout(note)
        layout.setContentsMargins(12, 9, 12, 9)
        layout.setSpacing(8)
        colors = self._context.colors
        glyph_color = colors.red if expiry_notice.level is ExpiryLevel.EXPIRED else colors.amber
        icon_label = QLabel()
        icon_pixmap = self._context.icons.pixmap("warning", glyph_color, NOTE_GLYPH_SIZE)
        icon_label.setPixmap(icon_pixmap)
        lead_text = "Токен истёк." if expiry_notice.level is ExpiryLevel.EXPIRED else "Токен скоро истечёт."
        note_text = f"{lead_text} После выпуска нового значения обновите его во всех местах ниже."
        text_label = self._factory.label(note_text, "detailNoteText", word_wrap=True)
        text_label.setProperty("tone", tone)
        layout.addWidget(icon_label, 0, Qt.AlignmentFlag.AlignTop)
        layout.addWidget(text_label, 1)
        return note

    def _build_usage_row(self, usage: SecretUsage) -> QFrame:
        look = USAGE_KIND_LOOKS[usage.kind]
        row, layout = self._detail_row(look.icon_name, "neutral")
        target_label = ElidedLabel(usage.display_target)
        target_label.setObjectName("detailText")
        name_label = self._build_name_label(usage.name)
        copy_button = self._factory.icon_button("copy", "Копировать имя")
        copy_button.clicked.connect(lambda: self._actions.copy_usage_name(usage.name))
        layout.addWidget(target_label, 1)
        layout.addWidget(name_label)
        layout.addWidget(copy_button)
        if usage.url:
            open_button = self._build_open_button(usage.url)
            layout.addWidget(open_button)
        return row

    def _build_secret_row(self, secret: Entry, edge: GraphEdge, expiry_level: ExpiryLevel | None) -> QFrame:
        row, layout = self._detail_row("key", "secret")
        title_label = ElidedLabel(secret.title)
        title_label.setObjectName("detailText")
        layout.addWidget(title_label, 1)
        if expiry_level is not None:
            expiry_dot = QLabel()
            expiry_dot.setObjectName("expiryDot")
            expiry_dot.setProperty("tone", self._tone(expiry_level))
            expiry_dot.setFixedSize(EXPIRY_DOT_SIZE, EXPIRY_DOT_SIZE)
            layout.addWidget(expiry_dot)
        name_label = self._build_name_label(edge.name)
        copy_button = self._factory.icon_button("copy", "Копировать значение")
        copy_button.clicked.connect(lambda: self._actions.copy(secret.id))
        edit_button = self._factory.icon_button("more", "Изменить")
        edit_button.clicked.connect(lambda: self._actions.edit_entry(secret.id))
        layout.addWidget(name_label)
        layout.addWidget(copy_button)
        layout.addWidget(edit_button)
        return row

    def _detail_row(self, icon_name: str, kind: str) -> tuple[QFrame, QHBoxLayout]:
        colors = self._context.colors
        row = QFrame()
        row.setObjectName("detailRow")
        layout = QHBoxLayout(row)
        layout.setContentsMargins(12, 4, 8, 4)
        layout.setSpacing(9)
        glyph_color = colors.accent_text if kind == "secret" else colors.neutral_icon
        badge = self._factory.icon_badge(icon_name, "graphBadge", kind, ROW_BADGE_SIZE, ROW_GLYPH_SIZE, glyph_color)
        layout.addWidget(badge)
        return row, layout

    def _build_name_label(self, name: str) -> QWidget:
        name_label = ElidedLabel(name)
        name_label.setObjectName("usageName")
        name_label.setMaximumWidth(USAGE_NAME_MAX_WIDTH)
        return name_label

    def _build_open_button(self, url: str) -> QWidget:
        open_button = self._factory.icon_button("external", "Открыть в браузере")
        open_button.clicked.connect(lambda: self._actions.open_address(url))
        return open_button

    @staticmethod
    def _tone(level: ExpiryLevel) -> str:
        return "red" if level is ExpiryLevel.EXPIRED else "amber"

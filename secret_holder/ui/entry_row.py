from PySide6.QtCore import QSize, Qt, QTimer, Signal
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QToolButton, QVBoxLayout, QWidget

from secret_holder.domain.entry import Entry
from secret_holder.domain.expiry import ExpiryLevel, ExpiryNotice
from secret_holder.ui.plural import plural
from secret_holder.ui.ui_context import UiContext
from secret_holder.ui.widgets.elided_label import ElidedLabel
from secret_holder.ui.widgets.factory import WidgetFactory
from secret_holder.ui.widgets.styling import set_style_property

COPIED_STATE_MS = 1400
COPY_BUTTON_WIDTH = 120
VALUE_MIN_WIDTH = 96
USERNAME_MAX_WIDTH = 110
ROW_ICON_SIZE = 32
ROW_GLYPH_SIZE = 16
USAGE_COUNT_GLYPH_SIZE = 12


class EntryRow(QFrame):
    copy_requested = Signal(str)
    reveal_requested = Signal(str)
    open_requested = Signal(str)
    edit_requested = Signal(str)
    graph_requested = Signal(str)

    def __init__(self, entry: Entry, context: UiContext, is_first: bool, expiry_notice: ExpiryNotice | None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._entry = entry
        self._context = context
        self._factory = WidgetFactory(context)
        self.setObjectName("entryRow")
        self.setProperty("first", "true" if is_first else "false")
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 10, 10, 10)
        layout.setSpacing(11)
        icon_badge = self._build_icon_badge()
        text_column = self._build_text_column(expiry_notice)
        actions = self._build_actions()
        layout.addWidget(icon_badge)
        layout.addLayout(text_column, 1)
        layout.addLayout(actions)
        self._copied_timer = QTimer(self)
        self._copied_timer.setSingleShot(True)
        self._copied_timer.timeout.connect(self._restore_copy_button)

    @property
    def entry_id(self) -> str:
        return self._entry.id

    def set_revealed_value(self, value: str | None) -> None:
        is_revealed = value is not None
        display_text = value if is_revealed else self._masked_text()
        self._value_label.set_full_text(display_text)
        set_style_property(self._value_label, "revealed", "true" if is_revealed else "false")
        if self._reveal_button is not None:
            glyph = "eye-off" if is_revealed else "eye"
            tooltip = "Скрыть значение" if is_revealed else "Показать значение"
            self._factory.set_icon_button_glyph(self._reveal_button, glyph)
            self._reveal_button.setToolTip(tooltip)

    def show_copied(self) -> None:
        self._copy_button.setText("Скопировано")
        set_style_property(self._copy_button, "variant", "copied")
        self._factory.set_button_icon(self._copy_button, "check", "copied")
        self._copied_timer.start(COPIED_STATE_MS)

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.copy_requested.emit(self._entry.id)
            return
        super().mouseDoubleClickEvent(event)

    def _build_icon_badge(self) -> QLabel:
        colors = self._context.colors
        icon_name = "key" if self._entry.is_secret else "globe"
        color = colors.accent_text if self._entry.is_secret else colors.neutral_icon
        kind = self._entry.kind.value
        return self._factory.icon_badge(icon_name, "rowIcon", kind, ROW_ICON_SIZE, ROW_GLYPH_SIZE, color)

    def _build_text_column(self, expiry_notice: ExpiryNotice | None) -> QVBoxLayout:
        column = QVBoxLayout()
        column.setSpacing(4)
        column.setContentsMargins(0, 0, 0, 0)
        title_row = QHBoxLayout()
        title_row.setSpacing(7)
        title_label = ElidedLabel(self._entry.title)
        title_label.setObjectName("rowTitle")
        title_row.addWidget(title_label)
        if expiry_notice is not None:
            expiry_badge = self._build_expiry_badge(expiry_notice)
            title_row.addWidget(expiry_badge)
        title_row.addStretch(1)
        meta_row = self._build_meta_row()
        column.addLayout(title_row)
        column.addLayout(meta_row)
        return column

    def _build_expiry_badge(self, expiry_notice: ExpiryNotice) -> QLabel:
        badge = self._factory.label(expiry_notice.short_text, "badge")
        badge.setToolTip(expiry_notice.text)
        tone = "red" if expiry_notice.level is ExpiryLevel.EXPIRED else "amber"
        badge.setProperty("tone", tone)
        return badge

    def _build_meta_row(self) -> QHBoxLayout:
        meta_row = QHBoxLayout()
        meta_row.setSpacing(6)
        value_text = self._masked_text() if self._entry.is_secret else self._display_url()
        self._value_label = ElidedLabel(value_text)
        self._value_label.setObjectName("rowValue")
        self._value_label.setProperty("revealed", "false")
        self._value_label.setMinimumWidth(VALUE_MIN_WIDTH)
        meta_row.addWidget(self._value_label)
        if self._entry.is_secret and self._entry.username:
            username_text = f"·  {self._entry.username}"
            username_label = ElidedLabel(username_text)
            username_label.setObjectName("rowMeta")
            username_label.setMaximumWidth(USERNAME_MAX_WIDTH)
            meta_row.addWidget(username_label)
        if self._entry.usages:
            usage_count_button = self._build_usage_count_button()
            meta_row.addWidget(usage_count_button)
        meta_row.addStretch(1)
        if self._entry.tags:
            tags_text = ", ".join(self._entry.tags)
            self.setToolTip(f"Теги: {tags_text}")
        return meta_row

    def _build_usage_count_button(self) -> QToolButton:
        usage_count = len(self._entry.usages)
        places_text = plural(usage_count, "месте", "местах", "местах")
        button = QToolButton()
        button.setObjectName("usageCount")
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        button.setText(str(usage_count))
        button.setToolTip(f"Используется в {places_text} — показать на графе")
        colors = self._context.colors
        icon = self._context.icons.icon("graph", colors.faint, USAGE_COUNT_GLYPH_SIZE)
        icon_size = QSize(USAGE_COUNT_GLYPH_SIZE, USAGE_COUNT_GLYPH_SIZE)
        button.setIcon(icon)
        button.setIconSize(icon_size)
        button.clicked.connect(self._emit_graph)
        return button

    def _build_actions(self) -> QHBoxLayout:
        actions = QHBoxLayout()
        actions.setSpacing(2)
        self._reveal_button = None
        if self._entry.is_secret:
            self._reveal_button = self._factory.icon_button("eye", "Показать значение")
            self._reveal_button.clicked.connect(self._emit_reveal)
            actions.addWidget(self._reveal_button)
        else:
            open_button = self._factory.icon_button("external", "Открыть в браузере")
            open_button.clicked.connect(self._emit_open)
            actions.addWidget(open_button)
        self._copy_button = self._factory.button("Копировать", "primary", "copy")
        self._copy_button.setFixedWidth(COPY_BUTTON_WIDTH)
        self._copy_button.clicked.connect(self._emit_copy)
        edit_button = self._factory.icon_button("more", "Изменить")
        edit_button.clicked.connect(self._emit_edit)
        actions.addWidget(self._copy_button)
        actions.addWidget(edit_button)
        return actions

    def _masked_text(self) -> str:
        return self._entry.secret_hint or "••••••••"

    def _display_url(self) -> str:
        without_scheme = self._entry.url.split("://", 1)[-1]
        return without_scheme.rstrip("/")

    def _restore_copy_button(self) -> None:
        self._copy_button.setText("Копировать")
        set_style_property(self._copy_button, "variant", "primary")
        self._factory.set_button_icon(self._copy_button, "copy", "primary")

    def _emit_copy(self) -> None:
        self.copy_requested.emit(self._entry.id)

    def _emit_reveal(self) -> None:
        self.reveal_requested.emit(self._entry.id)

    def _emit_open(self) -> None:
        self.open_requested.emit(self._entry.id)

    def _emit_edit(self) -> None:
        self.edit_requested.emit(self._entry.id)

    def _emit_graph(self) -> None:
        self.graph_requested.emit(self._entry.id)

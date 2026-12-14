from collections.abc import Callable
from dataclasses import dataclass
from datetime import date

from PySide6.QtCore import QDate
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QCheckBox,
    QDateEdit,
    QHBoxLayout,
    QLineEdit,
    QPlainTextEdit,
    QVBoxLayout,
    QWidget,
)

from secret_holder.domain.entry import Entry, EntryKind
from secret_holder.domain.entry_form import EntryFormData
from secret_holder.ui.dialogs.dialog_frame import DialogFrame
from secret_holder.ui.dialogs.form_fields import error_label, labeled_field, show_error
from secret_holder.ui.dialogs.usage_list_editor import UsageListEditor
from secret_holder.ui.ui_context import UiContext
from secret_holder.ui.widgets.segmented_control import SegmentedControl, SegmentOption

SubmitHandler = Callable[[EntryFormData], str | None]
DeleteHandler = Callable[[], bool]
DEFAULT_EXPIRY_DAYS = 90
NOTE_HEIGHT = 62
REVEAL_ICON_SIZE = 16
ENTRY_DIALOG_WIDTH = 480


@dataclass(frozen=True)
class EntrySuggestions:
    tags: list[str]
    targets: list[str]


class EntryDialog(DialogFrame):
    def __init__(
        self,
        context: UiContext,
        existing: Entry | None,
        default_kind: EntryKind,
        suggestions: EntrySuggestions,
        on_submit: SubmitHandler,
        on_delete: DeleteHandler | None,
        parent: QWidget | None = None,
    ) -> None:
        window_title = "Изменить запись" if existing else "Новая запись"
        super().__init__(context, window_title, parent, ENTRY_DIALOG_WIDTH)
        self._existing = existing
        self._on_submit = on_submit
        self._on_delete = on_delete
        self.was_deleted = False
        kind = existing.kind if existing else default_kind
        icon_name = "key" if kind is EntryKind.SECRET else "globe"
        self.add_header(icon_name, window_title)
        form_layout = QVBoxLayout()
        form_layout.setSpacing(13)
        form_layout.setContentsMargins(0, 16, 0, 0)
        self._kind_control = self._build_kind_control(kind)
        kind_field = labeled_field(self.factory, "Тип", self._kind_control)
        self._title_input = self._line_edit(existing.title if existing else "", "GitHub · personal")
        title_field = labeled_field(self.factory, "Название", self._title_input)
        self._secret_fields = self._build_secret_fields(existing, suggestions.targets)
        self._url_input = self._line_edit(existing.url if existing else "", "https://", monospace=True)
        self._link_fields = labeled_field(self.factory, "Адрес", self._url_input)
        tags_value = ", ".join(existing.tags) if existing else ""
        self._tags_input = self._line_edit(tags_value, "git, work")
        known_tags_text = ", ".join(suggestions.tags) if suggestions.tags else "нет"
        tags_hint = f"Через запятую. Уже есть: {known_tags_text}."
        tags_field = labeled_field(self.factory, "Теги", self._tags_input, tags_hint)
        self._note_input = QPlainTextEdit(existing.note if existing else "")
        self._note_input.setPlaceholderText("Права, где используется, кто выдал")
        self._note_input.setFixedHeight(NOTE_HEIGHT)
        self._note_input.setTabChangesFocus(True)
        note_field = labeled_field(self.factory, "Заметка", self._note_input)
        self._error_label = error_label(self.factory)
        for widget in (kind_field, title_field, self._secret_fields, self._link_fields, tags_field, note_field, self._error_label):
            form_layout.addWidget(widget)
        self.body_layout.addLayout(form_layout)
        self._build_actions()
        self._apply_kind(kind.value)
        self._title_input.setFocus()

    def _build_kind_control(self, kind: EntryKind) -> SegmentedControl:
        options = [SegmentOption(EntryKind.SECRET.value, "Секрет", "key"), SegmentOption(EntryKind.LINK.value, "Ссылка", "globe")]
        control = SegmentedControl(self._context, options, kind.value)
        control.set_locked(self._existing is not None)
        control.value_changed.connect(self._apply_kind)
        return control

    def _build_secret_fields(self, existing: Entry | None, known_targets: list[str]) -> QWidget:
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(13)
        is_editing_secret = existing is not None and existing.is_secret
        value_placeholder = "Оставьте пустым, чтобы не менять" if is_editing_secret else "ghp_…"
        self._value_input = self._line_edit("", value_placeholder, monospace=True)
        self._value_input.setEchoMode(QLineEdit.EchoMode.Password)
        self._reveal_action = self._build_reveal_action()
        value_field = labeled_field(self.factory, "Значение", self._value_input, "Сохраняется в Связке ключей macOS, а не в файле приложения.")
        self._username_input = self._line_edit(existing.username if existing else "", "необязательно")
        username_field = labeled_field(self.factory, "Логин", self._username_input)
        expiry_widget = self._build_expiry_widget(existing.expires_on if existing else None)
        expiry_field = labeled_field(self.factory, "Действует до", expiry_widget)
        pair_row = QHBoxLayout()
        pair_row.setSpacing(12)
        pair_row.addWidget(username_field, 1)
        pair_row.addWidget(expiry_field, 1)
        existing_usages = existing.usages if existing else ()
        self._usage_editor = UsageListEditor(self._context, existing_usages, known_targets)
        layout.addWidget(value_field)
        layout.addLayout(pair_row)
        layout.addWidget(self._usage_editor)
        return container

    def _build_reveal_action(self) -> QAction:
        icon = self._context.icons.icon("eye", self._context.colors.muted, REVEAL_ICON_SIZE)
        action = self._value_input.addAction(icon, QLineEdit.ActionPosition.TrailingPosition)
        action.setToolTip("Показать значение")
        action.triggered.connect(self._toggle_value_visibility)
        return action

    def _build_expiry_widget(self, expires_on: date | None) -> QWidget:
        container = QWidget()
        layout = QHBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        self._expiry_toggle = QCheckBox()
        self._expiry_toggle.setToolTip("Указать срок действия")
        self._expiry_input = QDateEdit()
        self._expiry_input.setCalendarPopup(True)
        self._expiry_input.setDisplayFormat("dd.MM.yyyy")
        today = QDate.currentDate()
        initial_date = QDate(expires_on.year, expires_on.month, expires_on.day) if expires_on else today.addDays(DEFAULT_EXPIRY_DAYS)
        self._expiry_input.setDate(initial_date)
        self._expiry_toggle.setChecked(expires_on is not None)
        self._expiry_input.setEnabled(expires_on is not None)
        self._expiry_toggle.toggled.connect(self._expiry_input.setEnabled)
        layout.addWidget(self._expiry_toggle)
        layout.addWidget(self._expiry_input, 1)
        return container

    def _build_actions(self) -> None:
        if self._existing is not None and self._on_delete is not None:
            delete_button = self.add_leading_action("Удалить", "destructive-link", "trash")
            delete_button.clicked.connect(self._delete)
        self.add_cancel_action()
        submit_text = "Сохранить" if self._existing else "Добавить"
        submit_button = self.add_action(submit_text, "primary", is_default=True)
        submit_button.clicked.connect(self._submit)

    def _line_edit(self, text: str, placeholder: str, monospace: bool = False) -> QLineEdit:
        line_edit = QLineEdit(text)
        line_edit.setPlaceholderText(placeholder)
        if monospace:
            line_edit.setProperty("monospace", "true")
        return line_edit

    def _apply_kind(self, kind_value: str) -> None:
        is_secret = kind_value == EntryKind.SECRET.value
        self._secret_fields.setVisible(is_secret)
        self._link_fields.setVisible(not is_secret)
        placeholder = "GitHub · personal" if is_secret else "GitHub · мои pull requests"
        self._title_input.setPlaceholderText(placeholder)
        show_error(self._error_label, "")

    def _toggle_value_visibility(self) -> None:
        is_hidden = self._value_input.echoMode() == QLineEdit.EchoMode.Password
        echo_mode = QLineEdit.EchoMode.Normal if is_hidden else QLineEdit.EchoMode.Password
        glyph = "eye-off" if is_hidden else "eye"
        icon = self._context.icons.icon(glyph, self._context.colors.muted, REVEAL_ICON_SIZE)
        self._value_input.setEchoMode(echo_mode)
        self._reveal_action.setIcon(icon)

    def _collect_form(self) -> EntryFormData:
        kind_value = self._kind_control.value()
        kind = EntryKind(kind_value)
        selected_date = self._expiry_input.date()
        expires_on = selected_date.toPython() if self._expiry_toggle.isChecked() else None
        title = self._title_input.text()
        secret_value = self._value_input.text()
        username = self._username_input.text()
        url = self._url_input.text()
        tags_text = self._tags_input.text()
        note = self._note_input.toPlainText()
        usages = self._usage_editor.usages()
        return EntryFormData(
            kind=kind,
            title=title,
            secret_value=secret_value,
            username=username,
            url=url,
            tags_text=tags_text,
            note=note,
            expires_on=expires_on,
            usages=usages,
        )

    def _submit(self) -> None:
        form = self._collect_form()
        error_message = self._on_submit(form)
        if error_message:
            show_error(self._error_label, error_message)
            return
        self.accept()

    def _delete(self) -> None:
        if self._on_delete is not None and self._on_delete():
            self.was_deleted = True
            self.accept()

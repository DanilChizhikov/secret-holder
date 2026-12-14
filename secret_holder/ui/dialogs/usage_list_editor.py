from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QComboBox, QCompleter, QHBoxLayout, QLineEdit, QVBoxLayout, QWidget

from secret_holder.domain.secret_usage import SecretUsage, UsageKind
from secret_holder.ui.ui_context import UiContext
from secret_holder.ui.usage_kind_looks import USAGE_KIND_LOOKS
from secret_holder.ui.widgets.factory import WidgetFactory

KIND_SELECTOR_WIDTH = 112
EMPTY_USAGE = SecretUsage(UsageKind.REPOSITORY, "", "")
USAGE_HINT = "Репозиторий GitHub, сайт или приложение и имя, под которым там лежит секрет: переменная, GitHub Secret, ключ в настройках. Связи видны на экране «Граф»."


class UsageRowEditor(QWidget):
    remove_requested = Signal(QWidget)

    def __init__(self, context: UiContext, usage: SecretUsage, known_targets: list[str], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        factory = WidgetFactory(context)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        self._kind_selector = QComboBox()
        self._kind_selector.setFixedWidth(KIND_SELECTOR_WIDTH)
        self._kind_selector.setToolTip("Тип места")
        for kind, look in USAGE_KIND_LOOKS.items():
            self._kind_selector.addItem(look.option_title, kind.value)
        selected_index = self._kind_selector.findData(usage.kind.value)
        self._kind_selector.setCurrentIndex(selected_index)
        self._target_input = QLineEdit(usage.target)
        self._target_input.setToolTip("Где используется")
        target_completer = QCompleter(known_targets, self._target_input)
        target_completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        target_completer.setFilterMode(Qt.MatchFlag.MatchContains)
        self._target_input.setCompleter(target_completer)
        self._name_input = QLineEdit(usage.name)
        self._name_input.setPlaceholderText("NPM_TOKEN")
        self._name_input.setToolTip("Имя, под которым там лежит секрет")
        self._name_input.setProperty("monospace", "true")
        self._target_input.setCursorPosition(0)
        self._name_input.setCursorPosition(0)
        remove_button = factory.icon_button("trash", "Убрать место")
        remove_button.clicked.connect(self._request_removal)
        self._kind_selector.currentIndexChanged.connect(self._apply_placeholder)
        self._apply_placeholder()
        layout.addWidget(self._kind_selector)
        layout.addWidget(self._target_input, 1)
        layout.addWidget(self._name_input, 1)
        layout.addWidget(remove_button)

    def usage(self) -> SecretUsage:
        kind_value = self._kind_selector.currentData()
        kind = UsageKind(kind_value)
        target = self._target_input.text()
        name = self._name_input.text()
        return SecretUsage(kind=kind, target=target, name=name)

    def focus_target(self) -> None:
        self._target_input.setFocus()

    def _apply_placeholder(self) -> None:
        current_usage = self.usage()
        look = USAGE_KIND_LOOKS[current_usage.kind]
        self._target_input.setPlaceholderText(look.placeholder)

    def _request_removal(self) -> None:
        self.remove_requested.emit(self)


class UsageListEditor(QWidget):
    def __init__(self, context: UiContext, usages: tuple[SecretUsage, ...], known_targets: list[str], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._context = context
        self._known_targets = known_targets
        self._rows: list[UsageRowEditor] = []
        factory = WidgetFactory(context)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        header = QHBoxLayout()
        header.setSpacing(8)
        title_label = factory.label("Где используется", "fieldLabel")
        add_button = factory.button("Добавить место", "quiet", "plus")
        add_button.setAutoDefault(False)
        add_button.clicked.connect(self._add_empty_row)
        header.addWidget(title_label)
        header.addStretch(1)
        header.addWidget(add_button)
        self._rows_layout = QVBoxLayout()
        self._rows_layout.setSpacing(6)
        hint_label = factory.label(USAGE_HINT, "fieldHint", word_wrap=True)
        layout.addLayout(header)
        layout.addLayout(self._rows_layout)
        layout.addWidget(hint_label)
        for usage in usages:
            self._add_row(usage)

    def usages(self) -> tuple[SecretUsage, ...]:
        return tuple(row.usage() for row in self._rows)

    def _add_empty_row(self) -> None:
        row = self._add_row(EMPTY_USAGE)
        row.focus_target()

    def _add_row(self, usage: SecretUsage) -> UsageRowEditor:
        row = UsageRowEditor(self._context, usage, self._known_targets)
        row.remove_requested.connect(self._remove_row)
        self._rows_layout.addWidget(row)
        self._rows.append(row)
        return row

    def _remove_row(self, row: QWidget) -> None:
        self._rows = [existing_row for existing_row in self._rows if existing_row is not row]
        self._rows_layout.removeWidget(row)
        row.deleteLater()

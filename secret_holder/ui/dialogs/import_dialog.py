from collections.abc import Callable
from pathlib import Path

from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLineEdit,
    QVBoxLayout,
    QWidget,
)

from secret_holder.transfer.backup_service import ImportStrategy
from secret_holder.ui.dialogs.dialog_frame import DialogFrame
from secret_holder.ui.dialogs.form_fields import error_label, labeled_field, show_error
from secret_holder.ui.ui_context import UiContext
from secret_holder.ui.widgets.elided_label import ElidedLabel
from secret_holder.ui.widgets.segmented_control import SegmentedControl, SegmentOption

ImportHandler = Callable[[Path, str, ImportStrategy], str | None]
BACKUP_FILE_FILTER = "Резервная копия Secret Holder (*.shbackup)"
FILE_ICON_SIZE = 15


class ImportDialog(DialogFrame):
    def __init__(self, context: UiContext, on_import: ImportHandler, parent: QWidget | None = None) -> None:
        super().__init__(context, "Импорт записей", parent)
        self._on_import = on_import
        self._selected_path: Path | None = None
        self.add_header("download", "Импорт записей")
        self.add_text("Записи из резервного файла добавятся к текущим.")
        form_layout = QVBoxLayout()
        form_layout.setContentsMargins(0, 16, 0, 0)
        form_layout.setSpacing(13)
        file_picker = self._build_file_picker()
        file_field = labeled_field(self.factory, "Файл", file_picker)
        self._password_input = QLineEdit()
        self._password_input.setEchoMode(QLineEdit.EchoMode.Password)
        password_field = labeled_field(self.factory, "Пароль от файла", self._password_input)
        strategy_options = [
            SegmentOption(ImportStrategy.SKIP_EXISTING.value, "Оставить текущую"),
            SegmentOption(ImportStrategy.REPLACE_EXISTING.value, "Заменить из файла"),
        ]
        self._strategy_control = SegmentedControl(context, strategy_options, ImportStrategy.SKIP_EXISTING.value)
        strategy_field = labeled_field(self.factory, "Если запись уже есть", self._strategy_control)
        self._error_label = error_label(self.factory)
        for widget in (file_field, password_field, strategy_field, self._error_label):
            form_layout.addWidget(widget)
        self.body_layout.addLayout(form_layout)
        self.add_cancel_action()
        import_button = self.add_action("Импортировать", "primary", is_default=True)
        import_button.clicked.connect(self._submit)

    def _build_file_picker(self) -> QFrame:
        frame = QFrame()
        frame.setObjectName("filePick")
        layout = QHBoxLayout(frame)
        layout.setContentsMargins(10, 6, 6, 6)
        layout.setSpacing(9)
        lock_pixmap = self._context.icons.pixmap("lock", self._context.colors.faint, FILE_ICON_SIZE)
        lock_label = self.factory.label("", "fieldHint")
        lock_label.setPixmap(lock_pixmap)
        self._path_label = ElidedLabel("Файл не выбран")
        self._path_label.setObjectName("filePath")
        choose_button = self.factory.button("Выбрать…", "quiet")
        choose_button.setAutoDefault(False)
        choose_button.clicked.connect(self._choose_file)
        layout.addWidget(lock_label)
        layout.addWidget(self._path_label, 1)
        layout.addWidget(choose_button)
        return frame

    def _choose_file(self) -> None:
        home_directory = str(Path.home())
        file_name, _ = QFileDialog.getOpenFileName(self, "Выберите резервную копию", home_directory, BACKUP_FILE_FILTER)
        if not file_name:
            return
        self._selected_path = Path(file_name)
        self._path_label.set_full_text(self._selected_path.name)
        show_error(self._error_label, "")
        self._password_input.setFocus()

    def _submit(self) -> None:
        if self._selected_path is None:
            show_error(self._error_label, "Выберите файл .shbackup.")
            return
        password = self._password_input.text()
        if not password:
            show_error(self._error_label, "Введите пароль от файла.")
            return
        strategy_value = self._strategy_control.value()
        strategy = ImportStrategy(strategy_value)
        error_message = self._on_import(self._selected_path, password, strategy)
        if error_message is None:
            self.accept()
            return
        show_error(self._error_label, error_message)

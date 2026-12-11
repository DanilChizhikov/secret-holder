from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from secret_holder.storage.app_paths import AppPaths
from secret_holder.storage.app_settings import AUTO_LOCK_MINUTE_OPTIONS, AppSettings
from secret_holder.ui.ui_context import UiContext
from secret_holder.ui.widgets.factory import WidgetFactory
from secret_holder.ui.widgets.segmented_control import SegmentedControl, SegmentOption

SETTING_ICON_SIZE = 32
SETTING_GLYPH_SIZE = 16
AUTO_LOCK_LABELS = {1: "1 мин", 5: "5 мин", 15: "15 мин", 60: "1 ч"}


class SettingsPage(QWidget):
    export_requested = Signal()
    import_requested = Signal()
    auto_lock_changed = Signal(int)
    change_pin_requested = Signal()

    def __init__(self, context: UiContext, paths: AppPaths, settings: AppSettings, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._context = context
        self._factory = WidgetFactory(context)
        self._paths = paths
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
        title_label = self._factory.label("Настройки", "pageTitle")
        subtitle_label = self._factory.label("Где хранятся записи, резервные копии и поведение приложения.", "pageSubtitle", word_wrap=True)
        storage_panel = self._build_storage_panel()
        backup_panel = self._build_backup_panel()
        security_panel = self._build_security_panel(settings)
        app_panel = self._build_app_panel()
        layout.addWidget(title_label)
        layout.addSpacing(5)
        layout.addWidget(subtitle_label)
        sections = (("ХРАНИЛИЩЕ", storage_panel), ("РЕЗЕРВНАЯ КОПИЯ", backup_panel), ("БЕЗОПАСНОСТЬ", security_panel), ("ПРИЛОЖЕНИЕ", app_panel))
        for section_title, panel in sections:
            section_label = self._factory.label(section_title, "sectionLabel")
            layout.addSpacing(18)
            layout.addWidget(section_label)
            layout.addSpacing(9)
            layout.addWidget(panel)
        layout.addStretch(1)
        scroll_area.setWidget(canvas)
        outer_layout.addWidget(scroll_area)

    def _build_storage_panel(self) -> QFrame:
        data_directory = str(self._paths.data_directory).replace(str(self._paths.data_directory.home()), "~")
        keychain_text = f"Значения секретов шифрует macOS. Названия, теги и ссылки лежат в {data_directory}."
        keychain_row = self._setting_row("lock", "Связка ключей macOS", keychain_text, is_first=True, pill=("Активно", "on"))
        remote_text = "Синхронизация между компьютерами через ваш сервер. Появится в следующих версиях."
        remote_row = self._setting_row("server", "Удалённый сервер", remote_text, is_first=False, pill=("Скоро", "soon"))
        connect_button = self._factory.button("Подключить", "quiet")
        connect_button.setEnabled(False)
        remote_row.layout().addWidget(connect_button)
        return self._panel(keychain_row, remote_row)

    def _build_backup_panel(self) -> QFrame:
        export_text = "Все записи вместе со значениями в один файл .shbackup, зашифрованный вашим паролем."
        export_row = self._setting_row("upload", "Экспорт", export_text, is_first=True)
        export_button = self._factory.button("Экспортировать…", "quiet")
        export_button.clicked.connect(self.export_requested.emit)
        export_row.layout().addWidget(export_button)
        import_text = "Загрузить записи из файла .shbackup. Совпадающие записи можно оставить или заменить."
        import_row = self._setting_row("download", "Импорт", import_text, is_first=False)
        import_button = self._factory.button("Импортировать…", "quiet")
        import_button.clicked.connect(self.import_requested.emit)
        import_row.layout().addWidget(import_button)
        return self._panel(export_row, import_row)

    def _build_security_panel(self, settings: AppSettings) -> QFrame:
        auto_lock_text = "Через сколько минут без действий приложение попросит Touch ID или PIN-код."
        auto_lock_row = self._setting_row("lock", "Автоблокировка", auto_lock_text, is_first=True)
        auto_lock_options = [SegmentOption(str(minutes), AUTO_LOCK_LABELS[minutes]) for minutes in AUTO_LOCK_MINUTE_OPTIONS]
        selected_minutes = str(settings.auto_lock_minutes)
        auto_lock_control = SegmentedControl(self._context, auto_lock_options, selected_minutes)
        auto_lock_control.value_changed.connect(self._emit_auto_lock_minutes)
        auto_lock_row.layout().addWidget(auto_lock_control)
        pin_text = "Нужен при запуске и после простоя, если Touch ID недоступен."
        pin_row = self._setting_row("key", "PIN-код", pin_text, is_first=False)
        change_pin_button = self._factory.button("Сменить…", "quiet")
        change_pin_button.clicked.connect(self.change_pin_requested.emit)
        pin_row.layout().addWidget(change_pin_button)
        return self._panel(auto_lock_row, pin_row)

    def _build_app_panel(self) -> QFrame:
        window_text = "Окно прячется вместе со значком в Dock, приложение остаётся в строке меню: оттуда записи копируются без открытия окна. Полный выход — ⌘Q или меню значка."
        window_row = self._setting_row("menubar", "Закрытие окна", window_text, is_first=True)
        return self._panel(window_row)

    def _emit_auto_lock_minutes(self, value: str) -> None:
        minutes = int(value)
        self.auto_lock_changed.emit(minutes)

    def _panel(self, *rows: QFrame) -> QFrame:
        panel = QFrame()
        panel.setObjectName("panel")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(1, 1, 1, 1)
        layout.setSpacing(0)
        for row in rows:
            layout.addWidget(row)
        return panel

    def _setting_row(self, icon_name: str, title: str, text: str, is_first: bool, pill: tuple[str, str] | None = None) -> QFrame:
        row = QFrame()
        row.setObjectName("settingRow")
        row.setProperty("first", "true" if is_first else "false")
        layout = QHBoxLayout(row)
        layout.setContentsMargins(14, 13, 14, 13)
        layout.setSpacing(12)
        icon_badge = self._factory.icon_badge(icon_name, "rowIcon", "neutral", SETTING_ICON_SIZE, SETTING_GLYPH_SIZE, self._context.colors.neutral_icon)
        text_column = QVBoxLayout()
        text_column.setSpacing(4)
        title_row = QHBoxLayout()
        title_row.setSpacing(7)
        title_label = self._factory.label(title, "settingTitle")
        title_row.addWidget(title_label)
        if pill is not None:
            pill_label = self._pill(*pill)
            title_row.addWidget(pill_label)
        title_row.addStretch(1)
        description_label = self._factory.label(text, "settingText", word_wrap=True)
        text_column.addLayout(title_row)
        text_column.addWidget(description_label)
        layout.addWidget(icon_badge, 0, Qt.AlignmentFlag.AlignTop)
        layout.addLayout(text_column, 1)
        return row

    def _pill(self, text: str, tone: str) -> QLabel:
        pill_label = self._factory.label(text, "pill")
        pill_label.setProperty("tone", tone)
        return pill_label

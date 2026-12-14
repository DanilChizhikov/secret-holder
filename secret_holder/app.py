import sys
from dataclasses import replace
from datetime import date, datetime

from keyring.backends.macOS import Keyring as MacKeyring
from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QIcon, QPixmap
from PySide6.QtWidgets import QMessageBox

from secret_holder.domain.entry import EntryKind
from secret_holder.domain.entry_builder import EntryBuilder
from secret_holder.domain.entry_form_validator import EntryFormValidator
from secret_holder.domain.entry_serializer import EntrySerializer
from secret_holder.services.clipboard_writer import create_clipboard_writer
from secret_holder.services.entry_copier import EntryCopier
from secret_holder.storage.app_paths import AppPaths
from secret_holder.storage.app_settings import SettingsStore
from secret_holder.storage.atomic_file_writer import AtomicFileWriter
from secret_holder.storage.errors import VaultError
from secret_holder.storage.vault import Vault
from secret_holder.storage.vault_factory import VaultFactory
from secret_holder.transfer.backup_cipher import BackupCipher
from secret_holder.transfer.backup_service import BackupService
from secret_holder.transfer.password_policy import BackupPasswordPolicy
from secret_holder.ui.app_icon import render_app_icon
from secret_holder.ui.app_menu import AppMenu
from secret_holder.ui.application import SecretHolderApplication
from secret_holder.ui.backup_actions import BackupActions
from secret_holder.ui.entries_page import EntriesPage
from secret_holder.ui.entry_actions import EntryActions
from secret_holder.ui.graph_page import GraphPage
from secret_holder.ui.icon_provider import IconProvider
from secret_holder.ui.main_window import MainWindow
from secret_holder.ui.plural import plural
from secret_holder.ui.settings_page import SettingsPage
from secret_holder.ui.sidebar import Sidebar
from secret_holder.ui.theme import MIDNIGHT, build_stylesheet
from secret_holder.ui.tray_controller import TrayController
from secret_holder.ui.ui_context import UiContext
from secret_holder.ui.vault_events import VaultEvents

APP_NAME = "Secret Holder"
APP_ICON_SIZE = 512
GRAPH_PAGE = "graph"
ENTRY_PAGES = {"all": None, "secret": EntryKind.SECRET, "link": EntryKind.LINK}
PAGE_TITLES = {"all": "Все записи", "secret": "Секреты", "link": "Ссылки", "graph": "Граф", "settings": "Настройки"}
NAVIGATION = [("all", "layers", "Все записи"), ("secret", "key", "Секреты"), ("link", "globe", "Ссылки"), ("graph", "graph", "Граф зависимостей")]
BOTTOM_NAVIGATION = [("settings", "sliders", "Настройки")]


def current_moment() -> datetime:
    return datetime.now().astimezone()


def footer_status(vault: Vault) -> str:
    entries = vault.list_entries()
    secret_count = sum(1 for entry in entries if entry.is_secret)
    secret_text = plural(secret_count, "секрет", "секрета", "секретов")
    return f"Связка ключей macOS · {secret_text}"


def run() -> int:
    arguments = list(sys.argv)
    application = SecretHolderApplication(arguments)
    application.setApplicationName(APP_NAME)
    application.setApplicationDisplayName(APP_NAME)
    application.setQuitOnLastWindowClosed(False)
    style_hints = application.styleHints()
    style_hints.setColorScheme(Qt.ColorScheme.Dark)
    stylesheet = build_stylesheet(MIDNIGHT)
    application.setStyleSheet(stylesheet)
    icons = IconProvider()
    context = UiContext(icons, MIDNIGHT)
    app_icon_image = render_app_icon(APP_ICON_SIZE, icons, MIDNIGHT)
    app_icon_pixmap = QPixmap.fromImage(app_icon_image)
    app_icon = QIcon(app_icon_pixmap)
    application.setWindowIcon(app_icon)

    paths = AppPaths.from_environment()
    file_writer = AtomicFileWriter()
    settings_store = SettingsStore(paths.settings_file, file_writer)
    settings = settings_store.load()
    keyring_backend = MacKeyring()
    vault_factory = VaultFactory(paths, keyring_backend, file_writer)
    try:
        vault = vault_factory.create(settings)
    except VaultError as error:
        error_text = str(error)
        QMessageBox.critical(None, APP_NAME, error_text)
        return 1

    events = VaultEvents()
    clipboard_writer = create_clipboard_writer()
    copier = EntryCopier(vault, clipboard_writer)
    builder = EntryBuilder(current_moment)
    validator = EntryFormValidator()
    entry_actions = EntryActions(vault, copier, events, context, builder, validator)
    cipher = BackupCipher()
    serializer = EntrySerializer()
    backup_service = BackupService(vault, cipher, serializer, file_writer)
    password_policy = BackupPasswordPolicy()
    backup_actions = BackupActions(vault, backup_service, password_policy, events, context)

    entries_page = EntriesPage(vault, entry_actions, context, date.today)
    graph_page = GraphPage(vault, entry_actions, context, date.today)
    settings_page = SettingsPage(context, paths, settings)
    sidebar = Sidebar(context, NAVIGATION, BOTTOM_NAVIGATION)
    pages = {"all": entries_page, "secret": entries_page, "link": entries_page, GRAPH_PAGE: graph_page, "settings": settings_page}
    window = MainWindow(context, sidebar, pages, PAGE_TITLES)
    entry_actions.attach(window, window.toast)
    backup_actions.attach(window, window.toast)

    def show_page(key: str) -> None:
        if key in ENTRY_PAGES:
            entries_page.show_kind(ENTRY_PAGES[key])
        if key == GRAPH_PAGE:
            graph_page.refresh()
        window.show_page(key)

    def show_secret_on_graph(entry_id: str) -> None:
        graph_page.focus_secret(entry_id)
        window.show_page(GRAPH_PAGE)

    def refresh_views() -> None:
        entries_page.refresh()
        graph_page.refresh()
        tray.rebuild_menu()
        status_text = footer_status(vault)
        window.set_footer_status(status_text, True)

    def add_entry() -> None:
        window.bring_to_front()
        current_key = window.current_page_key()
        default_kind = ENTRY_PAGES.get(current_key) or EntryKind.SECRET
        entry_actions.add_entry(default_kind)

    def find_entry() -> None:
        if window.current_page_key() == GRAPH_PAGE:
            window.bring_to_front()
            graph_page.focus_search()
            return
        if window.current_page_key() not in ENTRY_PAGES:
            show_page("all")
        window.bring_to_front()
        entries_page.focus_search()

    def toggle_menu_bar_icon(visible: bool) -> None:
        nonlocal settings
        settings = replace(settings, show_menu_bar_icon=visible)
        settings_store.save(settings)
        tray.set_visible(visible)

    def reopen_when_activated(state: Qt.ApplicationState) -> None:
        if state == Qt.ApplicationState.ApplicationActive and not window.isVisible():
            window.bring_to_front()

    tray = TrayController(vault, copier, icons, window.bring_to_front, add_entry, application.request_quit)
    tray.set_visible(settings.show_menu_bar_icon)

    app_menu = AppMenu(window)
    app_menu.add_action("Новая запись…", "Ctrl+N", add_entry)
    app_menu.add_action("Найти", "Ctrl+F", find_entry)
    app_menu.add_separator()
    app_menu.add_action("Экспорт…", "", backup_actions.export_entries)
    app_menu.add_action("Импорт…", "", backup_actions.import_entries)
    app_menu.add_separator()
    app_menu.add_action("Закрыть окно", "Ctrl+W", window.close)
    app_menu.add_action("Завершить Secret Holder", "Ctrl+Q", application.request_quit, QAction.MenuRole.QuitRole)

    sidebar.page_selected.connect(show_page)
    events.changed.connect(refresh_views)
    entries_page.import_requested.connect(backup_actions.import_entries)
    entries_page.graph_requested.connect(show_secret_on_graph)
    settings_page.export_requested.connect(backup_actions.export_entries)
    settings_page.import_requested.connect(backup_actions.import_entries)
    settings_page.menu_bar_icon_toggled.connect(toggle_menu_bar_icon)
    window.window_hidden.connect(entries_page.conceal_all)
    application.add_quit_listener(window.allow_close)
    application.applicationStateChanged.connect(reopen_when_activated)

    show_page("all")
    status_text = footer_status(vault)
    window.set_footer_status(status_text, True)
    window.show()
    return application.exec()

import sys
import time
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
from secret_holder.security.idle_tracker import IdleTracker
from secret_holder.security.pin_hasher import PinHasher
from secret_holder.security.pin_policy import PinPolicy
from secret_holder.security.pin_store import PinStore
from secret_holder.security.unlock_attempt_limiter import UnlockAttemptLimiter
from secret_holder.services.biometric_authenticator import create_biometric_authenticator
from secret_holder.services.clipboard_writer import create_clipboard_writer
from secret_holder.services.entry_copier import EntryCopier
from secret_holder.storage.app_paths import AppPaths
from secret_holder.storage.app_settings import SettingsStore
from secret_holder.storage.atomic_file_writer import AtomicFileWriter
from secret_holder.storage.errors import VaultError
from secret_holder.storage.keychain_secret_store import KeychainSecretStore
from secret_holder.storage.vault import Vault
from secret_holder.storage.vault_factory import VaultFactory
from secret_holder.transfer.backup_cipher import BackupCipher
from secret_holder.transfer.backup_service import BackupService
from secret_holder.transfer.password_policy import BackupPasswordPolicy
from secret_holder.ui.activity_monitor import ActivityMonitor
from secret_holder.ui.app_icon import render_app_icon
from secret_holder.ui.app_lock import AppLock
from secret_holder.ui.app_menu import AppMenu
from secret_holder.ui.application import SecretHolderApplication
from secret_holder.ui.backup_actions import BackupActions
from secret_holder.ui.dock_visibility import DockVisibility
from secret_holder.ui.entries_page import EntriesPage
from secret_holder.ui.entry_actions import EntryActions
from secret_holder.ui.graph_page import GraphPage
from secret_holder.ui.icon_provider import IconProvider
from secret_holder.ui.lock_screen import LockScreen
from secret_holder.ui.main_window import MainWindow
from secret_holder.ui.pin_actions import PinActions
from secret_holder.ui.plural import plural
from secret_holder.ui.settings_page import SettingsPage
from secret_holder.ui.sidebar import Sidebar
from secret_holder.ui.theme import MIDNIGHT, build_stylesheet
from secret_holder.ui.tray_controller import TrayCallbacks, TrayController
from secret_holder.ui.ui_context import UiContext
from secret_holder.ui.unlock_controller import UnlockController
from secret_holder.ui.unlock_gate import UnlockGate
from secret_holder.ui.vault_events import VaultEvents

APP_NAME = "Secret Holder"
APP_ICON_SIZE = 512
GRAPH_PAGE = "graph"
ENTRY_PAGES = {"all": None, "secret": EntryKind.SECRET, "link": EntryKind.LINK}
PAGE_TITLES = {"all": "Все записи", "secret": "Секреты", "link": "Ссылки", "graph": "Граф", "settings": "Настройки"}
NAVIGATION = [("all", "layers", "Все записи"), ("secret", "key", "Секреты"), ("link", "globe", "Ссылки"), ("graph", "graph", "Граф зависимостей")]
BOTTOM_NAVIGATION = [("settings", "sliders", "Настройки")]
SECONDS_PER_MINUTE = 60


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
    lock_secret_store = KeychainSecretStore(paths.lock_keychain_service, keyring_backend)
    pin_hasher = PinHasher()
    pin_store = PinStore(lock_secret_store, pin_hasher)
    pin_policy = PinPolicy()
    pin_actions = PinActions(pin_store, pin_policy, context)
    attempt_limiter = UnlockAttemptLimiter(time.time)
    biometrics = create_biometric_authenticator()
    auto_lock_seconds = settings.auto_lock_minutes * SECONDS_PER_MINUTE
    idle_tracker = IdleTracker(time.time, auto_lock_seconds)
    app_lock = AppLock()
    activity_monitor = ActivityMonitor(idle_tracker, app_lock)

    entries_page = EntriesPage(vault, entry_actions, context, date.today)
    graph_page = GraphPage(vault, entry_actions, context, date.today)
    settings_page = SettingsPage(context, paths, settings)
    sidebar = Sidebar(context, NAVIGATION, BOTTOM_NAVIGATION)
    pages = {"all": entries_page, "secret": entries_page, "link": entries_page, GRAPH_PAGE: graph_page, "settings": settings_page}
    lock_screen = LockScreen(context)
    dock_visibility = DockVisibility()
    window = MainWindow(context, sidebar, pages, PAGE_TITLES, lock_screen, dock_visibility)
    entry_actions.attach(window, window.toast)
    backup_actions.attach(window, window.toast)
    pin_actions.attach(window, window.toast)
    unlock_controller = UnlockController(app_lock, lock_screen, pin_store, pin_policy, attempt_limiter, biometrics)
    unlock_gate = UnlockGate(app_lock, window, unlock_controller.prompt_biometrics)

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

    def change_auto_lock(minutes: int) -> None:
        nonlocal settings
        settings = replace(settings, auto_lock_minutes=minutes)
        settings_store.save(settings)
        timeout_seconds = minutes * SECONDS_PER_MINUTE
        idle_tracker.set_timeout(timeout_seconds)

    def open_window() -> None:
        window.bring_to_front()
        unlock_controller.prompt_biometrics()

    def add_entry_when_unlocked() -> None:
        unlock_gate.run(add_entry)

    def prompt_biometrics_when_locked() -> None:
        if app_lock.is_locked:
            unlock_controller.prompt_biometrics()

    def apply_lock_state() -> None:
        is_locked = app_lock.is_locked
        if is_locked:
            entries_page.conceal_all()
        window.set_locked(is_locked)
        for action in protected_actions:
            action.setEnabled(not is_locked)

    def reopen_when_activated(state: Qt.ApplicationState) -> None:
        if state == Qt.ApplicationState.ApplicationActive and not window.isVisible():
            window.bring_to_front()

    tray_callbacks = TrayCallbacks(
        show_window=open_window,
        add_entry=add_entry_when_unlocked,
        lock=app_lock.lock,
        quit=application.request_quit,
        run_unlocked_in_background=unlock_gate.run_in_background,
        record_activity=activity_monitor.record_activity,
    )
    tray = TrayController(vault, copier, icons, tray_callbacks)
    tray.set_visible(True)

    app_menu = AppMenu(window)
    new_entry_action = app_menu.add_action("Новая запись…", "Ctrl+N", add_entry)
    find_action = app_menu.add_action("Найти", "Ctrl+F", find_entry)
    app_menu.add_separator()
    export_action = app_menu.add_action("Экспорт…", "", backup_actions.export_entries)
    import_action = app_menu.add_action("Импорт…", "", backup_actions.import_entries)
    app_menu.add_separator()
    lock_action = app_menu.add_action("Заблокировать", "Ctrl+L", app_lock.lock)
    app_menu.add_action("Закрыть окно", "Ctrl+W", window.close)
    app_menu.add_action("Завершить Secret Holder", "Ctrl+Q", application.request_quit, QAction.MenuRole.QuitRole)
    protected_actions = [new_entry_action, find_action, export_action, import_action, lock_action]

    sidebar.page_selected.connect(show_page)
    events.changed.connect(refresh_views)
    entries_page.import_requested.connect(backup_actions.import_entries)
    entries_page.graph_requested.connect(show_secret_on_graph)
    settings_page.export_requested.connect(backup_actions.export_entries)
    settings_page.import_requested.connect(backup_actions.import_entries)
    settings_page.auto_lock_changed.connect(change_auto_lock)
    settings_page.change_pin_requested.connect(pin_actions.change_pin)
    window.window_hidden.connect(entries_page.conceal_all)
    window.window_shown.connect(prompt_biometrics_when_locked)
    app_lock.locked.connect(apply_lock_state)
    app_lock.unlocked.connect(apply_lock_state)
    application.installEventFilter(activity_monitor)
    application.add_quit_listener(window.allow_close)
    application.applicationStateChanged.connect(reopen_when_activated)

    show_page("all")
    status_text = footer_status(vault)
    window.set_footer_status(status_text, True)
    unlock_controller.prepare_lock_screen()
    apply_lock_state()
    activity_monitor.start()
    window.show()
    return application.exec()

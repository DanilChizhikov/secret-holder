from collections.abc import Callable
from dataclasses import dataclass

from PySide6.QtCore import QObject, QTimer
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QMenu, QSystemTrayIcon

from secret_holder.domain.entry import Entry, EntryKind
from secret_holder.services.entry_copier import EntryCopier
from secret_holder.storage.errors import VaultError
from secret_holder.storage.vault import Vault
from secret_holder.ui.icon_provider import IconProvider

TRAY_ICON_SIZE = 18
MENU_ICON_SIZE = 16
INLINE_ENTRY_LIMIT = 20
COPIED_FLASH_MS = 1200
KIND_TITLES = {EntryKind.SECRET: "Секреты", EntryKind.LINK: "Ссылки"}


@dataclass(frozen=True)
class TrayCallbacks:
    show_window: Callable[[], None]
    add_entry: Callable[[], None]
    lock: Callable[[], None]
    quit: Callable[[], None]
    run_unlocked_in_background: Callable[[Callable[[], None]], None]
    record_activity: Callable[[], None]


class TrayController(QObject):
    def __init__(self, vault: Vault, copier: EntryCopier, icons: IconProvider, callbacks: TrayCallbacks) -> None:
        super().__init__()
        self._vault = vault
        self._copier = copier
        self._icons = icons
        self._callbacks = callbacks
        self._idle_icon = icons.template_icon("key", TRAY_ICON_SIZE)
        self._copied_icon = icons.template_icon("check", TRAY_ICON_SIZE)
        self._menu = QMenu()
        self._tray_icon = QSystemTrayIcon(self._idle_icon)
        self._tray_icon.setToolTip("Secret Holder")
        self._tray_icon.setContextMenu(self._menu)
        self._restore_timer = QTimer(self)
        self._restore_timer.setSingleShot(True)
        self._restore_timer.timeout.connect(self._restore_icon)
        self.rebuild_menu()

    def set_visible(self, visible: bool) -> None:
        self._tray_icon.setVisible(visible)

    def rebuild_menu(self) -> None:
        self._menu.clear()
        entries = self._vault.list_entries()
        hint_text = "Нажмите, чтобы скопировать" if entries else "Записей пока нет"
        hint_action = self._menu.addAction(hint_text)
        hint_action.setEnabled(False)
        if len(entries) <= INLINE_ENTRY_LIMIT:
            self._add_inline_entries(entries)
        else:
            self._add_grouped_entries(entries)
        self._menu.addSeparator()
        add_icon = self._icons.template_icon("plus", MENU_ICON_SIZE)
        window_icon = self._icons.template_icon("window", MENU_ICON_SIZE)
        add_action = self._menu.addAction(add_icon, "Добавить запись…")
        add_action.triggered.connect(self._callbacks.add_entry)
        open_action = self._menu.addAction(window_icon, "Открыть Secret Holder")
        open_action.triggered.connect(self._callbacks.show_window)
        lock_icon = self._icons.template_icon("lock", MENU_ICON_SIZE)
        lock_action = self._menu.addAction(lock_icon, "Заблокировать")
        lock_action.triggered.connect(self._callbacks.lock)
        self._menu.addSeparator()
        quit_action = self._menu.addAction("Завершить Secret Holder")
        quit_action.triggered.connect(self._callbacks.quit)

    def _add_inline_entries(self, entries: list[Entry]) -> None:
        for kind in (EntryKind.SECRET, EntryKind.LINK):
            kind_entries = [entry for entry in entries if entry.kind is kind]
            if not kind_entries:
                continue
            self._menu.addSeparator()
            for entry in kind_entries:
                self._add_entry_action(self._menu, entry)

    def _add_grouped_entries(self, entries: list[Entry]) -> None:
        self._menu.addSeparator()
        for kind in (EntryKind.SECRET, EntryKind.LINK):
            kind_entries = [entry for entry in entries if entry.kind is kind]
            if not kind_entries:
                continue
            submenu_title = f"{KIND_TITLES[kind]} ({len(kind_entries)})"
            submenu = self._menu.addMenu(submenu_title)
            for entry in kind_entries:
                self._add_entry_action(submenu, entry)

    def _add_entry_action(self, menu: QMenu, entry: Entry) -> QAction:
        icon_name = "key" if entry.is_secret else "globe"
        icon = self._icons.template_icon(icon_name, MENU_ICON_SIZE)
        action = menu.addAction(icon, entry.title)
        entry_id = entry.id
        action.triggered.connect(lambda: self._request_copy(entry_id))
        return action

    def _request_copy(self, entry_id: str) -> None:
        self._callbacks.run_unlocked_in_background(lambda: self._copy(entry_id))

    def _copy(self, entry_id: str) -> None:
        self._callbacks.record_activity()
        try:
            self._copier.copy(entry_id)
        except VaultError as error:
            error_text = str(error)
            self._tray_icon.showMessage("Secret Holder", error_text, QSystemTrayIcon.MessageIcon.Warning)
            return
        self._tray_icon.setIcon(self._copied_icon)
        self._restore_timer.start(COPIED_FLASH_MS)

    def _restore_icon(self) -> None:
        self._tray_icon.setIcon(self._idle_icon)

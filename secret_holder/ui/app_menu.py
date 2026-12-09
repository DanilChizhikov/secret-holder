from collections.abc import Callable

from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import QMainWindow


class AppMenu:
    def __init__(self, window: QMainWindow) -> None:
        self._window = window
        menu_bar = window.menuBar()
        self._file_menu = menu_bar.addMenu("Файл")

    def add_action(self, text: str, shortcut: str, handler: Callable[[], None], role: QAction.MenuRole = QAction.MenuRole.NoRole) -> QAction:
        action = QAction(text, self._window)
        if shortcut:
            key_sequence = QKeySequence(shortcut)
            action.setShortcut(key_sequence)
        action.setMenuRole(role)
        action.triggered.connect(handler)
        self._file_menu.addAction(action)
        return action

    def add_separator(self) -> None:
        self._file_menu.addSeparator()

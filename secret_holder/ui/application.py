from collections.abc import Callable

from PySide6.QtCore import QEvent
from PySide6.QtWidgets import QApplication


class SecretHolderApplication(QApplication):
    def __init__(self, arguments: list[str]) -> None:
        super().__init__(arguments)
        self._quit_listeners: list[Callable[[], None]] = []

    def add_quit_listener(self, listener: Callable[[], None]) -> None:
        self._quit_listeners.append(listener)

    def request_quit(self) -> None:
        self._notify_quit_listeners()
        self.quit()

    def event(self, event: QEvent) -> bool:
        if event.type() == QEvent.Type.Quit:
            self._notify_quit_listeners()
        return super().event(event)

    def _notify_quit_listeners(self) -> None:
        for listener in self._quit_listeners:
            listener()

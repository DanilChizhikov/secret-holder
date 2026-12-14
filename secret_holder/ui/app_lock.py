from collections.abc import Callable

from PySide6.QtCore import QObject, Signal


class AppLock(QObject):
    locked = Signal()
    unlocked = Signal()

    def __init__(self) -> None:
        super().__init__()
        self._is_locked = True
        self._pending_actions: list[Callable[[], None]] = []

    @property
    def is_locked(self) -> bool:
        return self._is_locked

    def lock(self) -> None:
        if self._is_locked:
            return
        self._is_locked = True
        self.locked.emit()

    def unlock(self) -> None:
        if not self._is_locked:
            return
        self._is_locked = False
        self.unlocked.emit()
        pending_actions = self._pending_actions
        self._pending_actions = []
        for action in pending_actions:
            action()

    def run_when_unlocked(self, action: Callable[[], None]) -> None:
        if self._is_locked:
            self._pending_actions.append(action)
            return
        action()

    def discard_pending(self) -> None:
        self._pending_actions.clear()

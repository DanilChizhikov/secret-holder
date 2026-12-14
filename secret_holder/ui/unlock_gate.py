from collections.abc import Callable

from secret_holder.ui.app_lock import AppLock
from secret_holder.ui.main_window import MainWindow


class UnlockGate:
    def __init__(self, app_lock: AppLock, window: MainWindow, on_unlock_needed: Callable[[], None]) -> None:
        self._app_lock = app_lock
        self._window = window
        self._on_unlock_needed = on_unlock_needed
        window.window_hidden.connect(self._discard_pending_while_locked)

    def run(self, action: Callable[[], None]) -> None:
        if not self._app_lock.is_locked:
            action()
            return
        self._app_lock.run_when_unlocked(action)
        self._show_lock_screen()

    def run_in_background(self, action: Callable[[], None]) -> None:
        if not self._app_lock.is_locked:
            action()
            return
        window_was_hidden = not self._window.isVisible()

        def run_and_restore_window() -> None:
            action()
            if window_was_hidden:
                self._window.hide()

        self._app_lock.run_when_unlocked(run_and_restore_window)
        self._show_lock_screen()

    def _show_lock_screen(self) -> None:
        self._window.bring_to_front()
        self._on_unlock_needed()

    def _discard_pending_while_locked(self) -> None:
        if self._app_lock.is_locked:
            self._app_lock.discard_pending()

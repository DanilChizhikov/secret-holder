from PySide6.QtCore import QEvent, QObject, QTimer

from secret_holder.security.idle_tracker import IdleTracker
from secret_holder.ui.app_lock import AppLock

IDLE_CHECK_INTERVAL_MS = 15_000
ACTIVITY_EVENT_TYPES = frozenset({QEvent.Type.MouseButtonPress, QEvent.Type.KeyPress, QEvent.Type.Wheel})


class ActivityMonitor(QObject):
    def __init__(self, idle_tracker: IdleTracker, app_lock: AppLock) -> None:
        super().__init__()
        self._idle_tracker = idle_tracker
        self._app_lock = app_lock
        self._check_timer = QTimer(self)
        self._check_timer.setInterval(IDLE_CHECK_INTERVAL_MS)
        self._check_timer.timeout.connect(self.check_idle)
        app_lock.unlocked.connect(idle_tracker.record_activity)

    def start(self) -> None:
        self._idle_tracker.record_activity()
        self._check_timer.start()

    def record_activity(self) -> None:
        self._idle_tracker.record_activity()

    def check_idle(self) -> None:
        if not self._app_lock.is_locked and self._idle_tracker.is_expired():
            self._app_lock.lock()

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if event.type() in ACTIVITY_EVENT_TYPES:
            self._idle_tracker.record_activity()
        return False

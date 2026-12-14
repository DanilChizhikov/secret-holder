from collections.abc import Callable


class IdleTracker:
    def __init__(self, clock: Callable[[], float], timeout_seconds: float) -> None:
        self._clock = clock
        self._timeout_seconds = timeout_seconds
        self._last_activity = clock()

    def record_activity(self) -> None:
        self._last_activity = self._clock()

    def set_timeout(self, timeout_seconds: float) -> None:
        self._timeout_seconds = timeout_seconds

    def is_expired(self) -> bool:
        idle_seconds = self._clock() - self._last_activity
        return idle_seconds >= self._timeout_seconds

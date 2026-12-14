import math
from collections.abc import Callable

MAXIMUM_FAILED_ATTEMPTS = 5
LOCKOUT_SECONDS = 30.0


class UnlockAttemptLimiter:
    def __init__(self, clock: Callable[[], float], maximum_failed_attempts: int = MAXIMUM_FAILED_ATTEMPTS, lockout_seconds: float = LOCKOUT_SECONDS) -> None:
        self._clock = clock
        self._maximum_failed_attempts = maximum_failed_attempts
        self._lockout_seconds = lockout_seconds
        self._failed_attempts = 0
        self._blocked_until = 0.0

    def remaining_block_seconds(self) -> int:
        remaining = self._blocked_until - self._clock()
        return max(0, math.ceil(remaining))

    def record_failure(self) -> None:
        self._failed_attempts += 1
        if self._failed_attempts >= self._maximum_failed_attempts:
            self._blocked_until = self._clock() + self._lockout_seconds
            self._failed_attempts = 0

    def record_success(self) -> None:
        self._failed_attempts = 0
        self._blocked_until = 0.0

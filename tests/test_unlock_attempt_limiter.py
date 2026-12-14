from secret_holder.security.unlock_attempt_limiter import UnlockAttemptLimiter


class FakeClock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


def test_blocks_after_maximum_failed_attempts_and_releases_later():
    clock = FakeClock()
    limiter = UnlockAttemptLimiter(clock, maximum_failed_attempts=3, lockout_seconds=30)

    limiter.record_failure()
    limiter.record_failure()
    assert limiter.remaining_block_seconds() == 0
    limiter.record_failure()
    blocked_seconds = limiter.remaining_block_seconds()
    clock.now += 30

    assert blocked_seconds == 30
    assert limiter.remaining_block_seconds() == 0


def test_success_resets_failed_attempts():
    clock = FakeClock()
    limiter = UnlockAttemptLimiter(clock, maximum_failed_attempts=2, lockout_seconds=30)

    limiter.record_failure()
    limiter.record_success()
    limiter.record_failure()

    assert limiter.remaining_block_seconds() == 0

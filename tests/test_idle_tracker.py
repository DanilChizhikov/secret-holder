from secret_holder.security.idle_tracker import IdleTracker


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def test_expires_after_timeout_without_activity():
    clock = FakeClock()
    tracker = IdleTracker(clock, timeout_seconds=60)

    clock.now = 59
    before_timeout = tracker.is_expired()
    clock.now = 60

    assert not before_timeout
    assert tracker.is_expired()


def test_activity_restarts_countdown():
    clock = FakeClock()
    tracker = IdleTracker(clock, timeout_seconds=60)

    clock.now = 50
    tracker.record_activity()
    clock.now = 100

    assert not tracker.is_expired()


def test_new_timeout_applies_immediately():
    clock = FakeClock()
    tracker = IdleTracker(clock, timeout_seconds=300)

    clock.now = 90
    tracker.set_timeout(60)

    assert tracker.is_expired()

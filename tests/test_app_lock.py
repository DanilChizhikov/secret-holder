from secret_holder.ui.app_lock import AppLock


def test_starts_locked_and_defers_actions_until_unlock():
    app_lock = AppLock()
    calls: list[str] = []

    app_lock.run_when_unlocked(lambda: calls.append("copy"))
    deferred_calls = list(calls)
    app_lock.unlock()

    assert app_lock.is_locked is False
    assert deferred_calls == []
    assert calls == ["copy"]


def test_runs_actions_immediately_when_unlocked():
    app_lock = AppLock()
    app_lock.unlock()
    calls: list[str] = []

    app_lock.run_when_unlocked(lambda: calls.append("copy"))

    assert calls == ["copy"]


def test_discarded_actions_do_not_run_after_unlock():
    app_lock = AppLock()
    calls: list[str] = []

    app_lock.run_when_unlocked(lambda: calls.append("copy"))
    app_lock.discard_pending()
    app_lock.unlock()

    assert calls == []


def test_emits_lock_signals_only_on_state_change():
    app_lock = AppLock()
    events: list[str] = []
    app_lock.locked.connect(lambda: events.append("locked"))
    app_lock.unlocked.connect(lambda: events.append("unlocked"))

    app_lock.lock()
    app_lock.unlock()
    app_lock.unlock()
    app_lock.lock()

    assert events == ["unlocked", "locked"]

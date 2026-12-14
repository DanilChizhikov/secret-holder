from secret_holder.security.pin_policy import PinPolicy
from secret_holder.security.pin_store import PinStore
from secret_holder.security.unlock_attempt_limiter import UnlockAttemptLimiter
from secret_holder.services.biometric_authenticator import BiometricAuthenticator
from secret_holder.storage.errors import VaultError
from secret_holder.ui.app_lock import AppLock
from secret_holder.ui.lock_screen import LockScreen

BIOMETRIC_REASON = "разблокировать записи"


class UnlockController:
    def __init__(
        self,
        app_lock: AppLock,
        lock_screen: LockScreen,
        pin_store: PinStore,
        pin_policy: PinPolicy,
        attempt_limiter: UnlockAttemptLimiter,
        biometrics: BiometricAuthenticator,
    ) -> None:
        self._app_lock = app_lock
        self._lock_screen = lock_screen
        self._pin_store = pin_store
        self._pin_policy = pin_policy
        self._attempt_limiter = attempt_limiter
        self._biometrics = biometrics
        lock_screen.pin_created.connect(self._create_pin)
        lock_screen.pin_entered.connect(self._check_pin)
        lock_screen.biometric_requested.connect(self.prompt_biometrics)
        app_lock.locked.connect(self.prepare_lock_screen)

    def prepare_lock_screen(self) -> None:
        if self._has_pin():
            biometric_available = self._biometrics.is_available()
            self._lock_screen.show_unlock(biometric_available)
            return
        self._lock_screen.show_setup()

    def prompt_biometrics(self) -> None:
        if not self._app_lock.is_locked or not self._has_pin() or not self._biometrics.is_available():
            return
        self._biometrics.authenticate(BIOMETRIC_REASON, self._finish_biometrics)

    def _finish_biometrics(self, succeeded: bool) -> None:
        if succeeded:
            self._attempt_limiter.record_success()
            self._app_lock.unlock()
            return
        self._lock_screen.focus_pin()

    def _create_pin(self, pin: str, confirmation: str) -> None:
        error_message = self._pin_policy.check_new_pin(pin, confirmation)
        if error_message:
            self._lock_screen.show_error(error_message)
            return
        try:
            self._pin_store.save(pin)
        except VaultError as error:
            error_text = str(error)
            self._lock_screen.show_error(error_text)
            return
        self._app_lock.unlock()

    def _check_pin(self, pin: str) -> None:
        remaining_seconds = self._attempt_limiter.remaining_block_seconds()
        if remaining_seconds:
            self._lock_screen.show_error(f"Слишком много попыток. Повторите через {remaining_seconds} с.")
            return
        try:
            is_valid = self._pin_store.verify(pin)
        except VaultError as error:
            error_text = str(error)
            self._lock_screen.show_error(error_text)
            return
        if not is_valid:
            self._attempt_limiter.record_failure()
            self._lock_screen.show_error("Неверный PIN-код.")
            return
        self._attempt_limiter.record_success()
        self._app_lock.unlock()

    def _has_pin(self) -> bool:
        try:
            return self._pin_store.has_pin()
        except VaultError:
            return True

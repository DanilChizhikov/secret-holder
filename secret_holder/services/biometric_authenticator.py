from collections.abc import Callable
from typing import Any, Protocol

from PySide6.QtCore import QObject, Signal

BiometricResultHandler = Callable[[bool], None]
FALLBACK_TITLE = "Ввести PIN-код"


class BiometricAuthenticator(Protocol):
    def is_available(self) -> bool: ...

    def authenticate(self, reason: str, on_result: BiometricResultHandler) -> None: ...


class TouchIdAuthenticator(QObject):
    _finished = Signal(bool)

    def __init__(self) -> None:
        super().__init__()
        import LocalAuthentication

        self._framework = LocalAuthentication
        self._policy = LocalAuthentication.LAPolicyDeviceOwnerAuthenticationWithBiometrics
        self._context: Any = None
        self._pending_handler: BiometricResultHandler | None = None
        self._finished.connect(self._deliver_result)

    def is_available(self) -> bool:
        probe_context = self._framework.LAContext.alloc().init()
        can_evaluate, _ = probe_context.canEvaluatePolicy_error_(self._policy, None)
        return bool(can_evaluate)

    def authenticate(self, reason: str, on_result: BiometricResultHandler) -> None:
        if self._pending_handler is not None:
            return
        self._pending_handler = on_result
        self._context = self._framework.LAContext.alloc().init()
        self._context.setLocalizedFallbackTitle_(FALLBACK_TITLE)
        self._context.evaluatePolicy_localizedReason_reply_(self._policy, reason, self._reply_from_background)

    def _reply_from_background(self, succeeded: bool, error: Any) -> None:
        self._finished.emit(bool(succeeded))

    def _deliver_result(self, succeeded: bool) -> None:
        handler = self._pending_handler
        self._pending_handler = None
        self._context = None
        if handler is not None:
            handler(succeeded)


class UnavailableBiometricAuthenticator:
    def is_available(self) -> bool:
        return False

    def authenticate(self, reason: str, on_result: BiometricResultHandler) -> None:
        on_result(False)


def create_biometric_authenticator() -> BiometricAuthenticator:
    try:
        return TouchIdAuthenticator()
    except ImportError:
        return UnavailableBiometricAuthenticator()

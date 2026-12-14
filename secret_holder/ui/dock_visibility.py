from typing import Any


class DockVisibility:
    def __init__(self) -> None:
        self._app_kit = self._load_app_kit()

    def show_in_dock(self) -> None:
        if self._app_kit is None:
            return
        application = self._app_kit.NSApplication.sharedApplication()
        application.setActivationPolicy_(self._app_kit.NSApplicationActivationPolicyRegular)
        application.activateIgnoringOtherApps_(True)

    def hide_from_dock(self) -> None:
        if self._app_kit is None:
            return
        application = self._app_kit.NSApplication.sharedApplication()
        application.setActivationPolicy_(self._app_kit.NSApplicationActivationPolicyAccessory)

    @staticmethod
    def _load_app_kit() -> Any:
        try:
            import AppKit
        except ImportError:
            return None
        return AppKit

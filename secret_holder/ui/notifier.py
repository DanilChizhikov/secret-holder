from typing import Protocol


class Notifier(Protocol):
    def show_message(self, text: str, is_error: bool = False) -> None: ...

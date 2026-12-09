from typing import Protocol

from PySide6.QtCore import QMimeData
from PySide6.QtGui import QGuiApplication

CONCEALED_PASTEBOARD_TYPE = "org.nspasteboard.ConcealedType"


class ClipboardWriter(Protocol):
    def write(self, text: str, concealed: bool) -> None: ...


class MacPasteboardWriter:
    def __init__(self) -> None:
        from AppKit import NSPasteboard, NSPasteboardTypeString

        self._pasteboard = NSPasteboard.generalPasteboard()
        self._string_type = NSPasteboardTypeString

    def write(self, text: str, concealed: bool) -> None:
        self._pasteboard.clearContents()
        self._pasteboard.setString_forType_(text, self._string_type)
        if concealed:
            self._pasteboard.setString_forType_("", CONCEALED_PASTEBOARD_TYPE)


class QtClipboardWriter:
    def write(self, text: str, concealed: bool) -> None:
        mime_data = QMimeData()
        mime_data.setText(text)
        clipboard = QGuiApplication.clipboard()
        clipboard.setMimeData(mime_data)


def create_clipboard_writer() -> ClipboardWriter:
    try:
        return MacPasteboardWriter()
    except ImportError:
        return QtClipboardWriter()

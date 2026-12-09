from PySide6.QtCore import QObject, Signal


class VaultEvents(QObject):
    changed = Signal()

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QResizeEvent
from PySide6.QtWidgets import QLabel, QSizePolicy, QWidget


class ElidedLabel(QLabel):
    def __init__(self, text: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._full_text = text
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
        self.setToolTip(text)
        self._apply_elision()

    def set_full_text(self, text: str) -> None:
        self._full_text = text
        self.setToolTip(text)
        self._apply_elision()

    def full_text(self) -> str:
        return self._full_text

    def sizeHint(self) -> QSize:
        base_hint = super().sizeHint()
        metrics = self.fontMetrics()
        text_width = metrics.horizontalAdvance(self._full_text)
        margins = self.contentsMargins()
        horizontal_margins = margins.left() + margins.right()
        return QSize(text_width + 2 + horizontal_margins, base_hint.height())

    def minimumSizeHint(self) -> QSize:
        base_hint = super().minimumSizeHint()
        return QSize(0, base_hint.height())

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._apply_elision()

    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        self._apply_elision()

    def _apply_elision(self) -> None:
        metrics = self.fontMetrics()
        content_rect = self.contentsRect()
        available_width = max(content_rect.width(), 0)
        elided_text = metrics.elidedText(self._full_text, Qt.TextElideMode.ElideRight, available_width)
        if elided_text != self.text():
            super().setText(elided_text)

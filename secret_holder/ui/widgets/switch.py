from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QColor, QPainter, QPaintEvent
from PySide6.QtWidgets import QAbstractButton, QWidget

from secret_holder.ui.theme import ThemeColors

TRACK_WIDTH = 32
TRACK_HEIGHT = 19
KNOB_INSET = 2


class Switch(QAbstractButton):
    def __init__(self, colors: ThemeColors, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._colors = colors
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedSize(TRACK_WIDTH, TRACK_HEIGHT)

    def sizeHint(self) -> QSize:
        return QSize(TRACK_WIDTH, TRACK_HEIGHT)

    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        track_color_name = self._colors.accent if self.isChecked() else self._colors.switch_off
        track_color = QColor(track_color_name)
        painter.setBrush(track_color)
        track_rect = QRectF(0, 0, TRACK_WIDTH, TRACK_HEIGHT)
        painter.drawRoundedRect(track_rect, TRACK_HEIGHT / 2, TRACK_HEIGHT / 2)
        knob_diameter = TRACK_HEIGHT - KNOB_INSET * 2
        knob_x = TRACK_WIDTH - KNOB_INSET - knob_diameter if self.isChecked() else KNOB_INSET
        knob_color = QColor(self._colors.knob)
        painter.setBrush(knob_color)
        knob_rect = QRectF(knob_x, KNOB_INSET, knob_diameter, knob_diameter)
        painter.drawEllipse(knob_rect)
        painter.end()

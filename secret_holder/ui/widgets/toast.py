from PySide6.QtCore import QEasingCurve, QPoint, QPropertyAnimation, QTimer
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QWidget,
)

from secret_holder.ui.ui_context import UiContext

VISIBLE_DURATION_MS = 2600
FADE_DURATION_MS = 220
BOTTOM_OFFSET = 54
ICON_SIZE = 15


class Toast(QFrame):
    def __init__(self, context: UiContext, parent: QWidget) -> None:
        super().__init__(parent)
        self._context = context
        self.setObjectName("toast")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 10, 16, 10)
        layout.setSpacing(9)
        self._icon_label = QLabel()
        self._text_label = QLabel()
        self._text_label.setObjectName("toastText")
        layout.addWidget(self._icon_label)
        layout.addWidget(self._text_label)
        self._opacity_effect = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(self._opacity_effect)
        self._animation = QPropertyAnimation(self._opacity_effect, b"opacity", self)
        self._animation.setDuration(FADE_DURATION_MS)
        easing_curve = QEasingCurve(QEasingCurve.Type.OutCubic)
        self._animation.setEasingCurve(easing_curve)
        self._animation.finished.connect(self._hide_when_faded)
        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.timeout.connect(self._fade_out)
        self.hide()

    def show_message(self, text: str, is_error: bool = False) -> None:
        icon_name = "warning" if is_error else "check"
        icon_color = self._context.colors.red if is_error else self._context.colors.ok
        icon_pixmap = self._context.icons.pixmap(icon_name, icon_color, ICON_SIZE)
        self._icon_label.setPixmap(icon_pixmap)
        self._text_label.setText(text)
        self.adjustSize()
        self._reposition()
        self.raise_()
        self.show()
        self._animate_to(1.0)
        self._hide_timer.start(VISIBLE_DURATION_MS)

    def _reposition(self) -> None:
        parent = self.parentWidget()
        max_width = parent.width() - 32
        self.setMaximumWidth(max_width)
        self.adjustSize()
        x = (parent.width() - self.width()) // 2
        y = parent.height() - self.height() - BOTTOM_OFFSET
        position = QPoint(x, y)
        self.move(position)

    def _fade_out(self) -> None:
        self._animate_to(0.0)

    def _animate_to(self, target_opacity: float) -> None:
        self._animation.stop()
        current_opacity = self._opacity_effect.opacity()
        self._animation.setStartValue(current_opacity)
        self._animation.setEndValue(target_opacity)
        self._animation.start()

    def _hide_when_faded(self) -> None:
        if self._opacity_effect.opacity() <= 0.01:
            self.hide()

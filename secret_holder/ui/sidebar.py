from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QButtonGroup, QLabel, QToolButton, QVBoxLayout, QWidget

from secret_holder.ui.ui_context import UiContext

SIDEBAR_WIDTH = 72
TRAFFIC_LIGHTS_HEIGHT = 40
APP_MARK_SIZE = 34
NAV_BUTTON_WIDTH = 46
NAV_BUTTON_HEIGHT = 38
NAV_GLYPH_SIZE = 18
STATUS_DOT_SIZE = 6


class WindowDragArea(QWidget):
    def mousePressEvent(self, event: QMouseEvent) -> None:
        window_handle = self.window().windowHandle()
        if event.button() == Qt.MouseButton.LeftButton and window_handle is not None:
            window_handle.startSystemMove()
            return
        super().mousePressEvent(event)


class Sidebar(QWidget):
    page_selected = Signal(str)

    def __init__(self, context: UiContext, pages: list[tuple[str, str, str]], bottom_pages: list[tuple[str, str, str]], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._context = context
        self.setObjectName("sidebar")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setFixedWidth(SIDEBAR_WIDTH)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 14)
        layout.setSpacing(3)
        drag_area = WindowDragArea()
        drag_area.setFixedHeight(TRAFFIC_LIGHTS_HEIGHT)
        app_mark = self._build_app_mark()
        layout.addWidget(drag_area)
        layout.addWidget(app_mark, 0, Qt.AlignmentFlag.AlignHCenter)
        layout.addSpacing(18)
        self._group = QButtonGroup(self)
        self._group.setExclusive(True)
        self._buttons: dict[str, QToolButton] = {}
        for key, icon_name, tooltip in pages:
            nav_button = self._build_nav_button(key, icon_name, tooltip)
            layout.addWidget(nav_button, 0, Qt.AlignmentFlag.AlignHCenter)
        layout.addSpacing(14)
        for key, icon_name, tooltip in bottom_pages:
            nav_button = self._build_nav_button(key, icon_name, tooltip)
            layout.addWidget(nav_button, 0, Qt.AlignmentFlag.AlignHCenter)
        layout.addStretch(1)
        self._status_dot = QLabel()
        self._status_dot.setFixedSize(STATUS_DOT_SIZE, STATUS_DOT_SIZE)
        layout.addWidget(self._status_dot, 0, Qt.AlignmentFlag.AlignHCenter)
        self.set_status(True, "Связка ключей доступна")

    def select(self, key: str) -> None:
        button = self._buttons.get(key)
        if button is not None:
            button.setChecked(True)

    def set_status(self, is_ok: bool, tooltip: str) -> None:
        color = self._context.colors.ok if is_ok else self._context.colors.red
        radius = STATUS_DOT_SIZE // 2
        self._status_dot.setStyleSheet(f"background: {color}; border-radius: {radius}px;")
        self._status_dot.setToolTip(tooltip)

    def _build_app_mark(self) -> QLabel:
        app_mark = QLabel()
        app_mark.setObjectName("appMark")
        app_mark.setFixedSize(APP_MARK_SIZE, APP_MARK_SIZE)
        app_mark.setAlignment(Qt.AlignmentFlag.AlignCenter)
        mark_pixmap = self._context.icons.pixmap("key", self._context.colors.accent_ink, 19)
        app_mark.setPixmap(mark_pixmap)
        app_mark.setToolTip("Secret Holder")
        return app_mark

    def _build_nav_button(self, key: str, icon_name: str, tooltip: str) -> QToolButton:
        colors = self._context.colors
        button = QToolButton()
        button.setObjectName("navItem")
        button.setCheckable(True)
        button.setToolTip(tooltip)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setFixedSize(NAV_BUTTON_WIDTH, NAV_BUTTON_HEIGHT)
        icon = self._context.icons.icon(icon_name, colors.muted, NAV_GLYPH_SIZE, colors.accent_text)
        icon_size = QSize(NAV_GLYPH_SIZE, NAV_GLYPH_SIZE)
        button.setIcon(icon)
        button.setIconSize(icon_size)
        button.clicked.connect(lambda: self.page_selected.emit(key))
        self._group.addButton(button)
        self._buttons[key] = button
        return button

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QCloseEvent, QHideEvent, QShowEvent
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from secret_holder.ui.dock_visibility import DockVisibility
from secret_holder.ui.mac_title_bar import hide_native_title
from secret_holder.ui.sidebar import Sidebar, WindowDragArea
from secret_holder.ui.ui_context import UiContext
from secret_holder.ui.widgets.factory import WidgetFactory
from secret_holder.ui.widgets.toast import Toast

DEFAULT_WIDTH = 560
DEFAULT_HEIGHT = 700
MINIMUM_WIDTH = 500
MINIMUM_HEIGHT = 520
TOOLBAR_HEIGHT = 40
FOOTER_HEIGHT = 36
FOOTER_DOT_SIZE = 5


class MainWindow(QMainWindow):
    window_hidden = Signal()
    window_shown = Signal()

    def __init__(
        self,
        context: UiContext,
        sidebar: Sidebar,
        pages: dict[str, QWidget],
        page_titles: dict[str, str],
        lock_screen: QWidget,
        dock_visibility: DockVisibility,
    ) -> None:
        super().__init__()
        self._context = context
        self._dock_visibility = dock_visibility
        self._factory = WidgetFactory(context)
        self._sidebar = sidebar
        self._page_titles = page_titles
        self._page_indexes: dict[str, int] = {}
        self._allow_close = False
        self.setWindowTitle("Secret Holder")
        self.resize(DEFAULT_WIDTH, DEFAULT_HEIGHT)
        self.setMinimumSize(MINIMUM_WIDTH, MINIMUM_HEIGHT)
        self._extend_content_under_title_bar()
        surface = QWidget()
        surface.setObjectName("mainSurface")
        surface.setAttribute(Qt.WidgetAttribute.WA_ContentsMarginsRespectsSafeArea, False)
        surface_layout = QHBoxLayout(surface)
        surface_layout.setContentsMargins(0, 0, 0, 0)
        surface_layout.setSpacing(0)
        content_column = QVBoxLayout()
        content_column.setContentsMargins(0, 0, 0, 0)
        content_column.setSpacing(0)
        toolbar = self._build_toolbar()
        self._stack = QStackedWidget()
        for key, page in pages.items():
            self._page_indexes[key] = self._stack.addWidget(page)
        footer = self._build_footer()
        content_column.addWidget(toolbar)
        content_column.addWidget(self._stack, 1)
        content_column.addWidget(footer)
        surface_layout.addWidget(sidebar)
        surface_layout.addLayout(content_column, 1)
        self._root_stack = QStackedWidget()
        self._surface_index = self._root_stack.addWidget(surface)
        self._lock_index = self._root_stack.addWidget(lock_screen)
        self.setCentralWidget(self._root_stack)
        self.toast = Toast(context, surface)
        sidebar.page_selected.connect(self.show_page)

    def show_page(self, key: str) -> None:
        page_index = self._page_indexes[key]
        self._stack.setCurrentIndex(page_index)
        self._breadcrumb_current.setText(self._page_titles[key])
        self._sidebar.select(key)

    def current_page_key(self) -> str:
        current_index = self._stack.currentIndex()
        for key, index in self._page_indexes.items():
            if index == current_index:
                return key
        return ""

    def set_footer_status(self, text: str, is_ok: bool) -> None:
        self._footer_text.setText(text)
        color = self._context.colors.ok if is_ok else self._context.colors.red
        radius = FOOTER_DOT_SIZE // 2
        self._footer_dot.setStyleSheet(f"background: {color}; border-radius: {radius}px;")

    def set_locked(self, locked: bool) -> None:
        if locked:
            self._close_open_dialogs()
        root_index = self._lock_index if locked else self._surface_index
        self._root_stack.setCurrentIndex(root_index)

    def bring_to_front(self) -> None:
        self._dock_visibility.show_in_dock()
        self.show()
        self.setWindowState(self.windowState() & ~Qt.WindowState.WindowMinimized)
        self.raise_()
        self.activateWindow()

    def allow_close(self) -> None:
        self._allow_close = True

    def closeEvent(self, event: QCloseEvent) -> None:
        if self._allow_close:
            event.accept()
            return
        event.ignore()
        self.hide()

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        hide_native_title(self)
        self.window_shown.emit()

    def hideEvent(self, event: QHideEvent) -> None:
        super().hideEvent(event)
        if not self.isVisible():
            self._dock_visibility.hide_from_dock()
        self.window_hidden.emit()

    def _close_open_dialogs(self) -> None:
        for dialog in self.findChildren(QDialog):
            if dialog.isVisible():
                dialog.reject()

    def _extend_content_under_title_bar(self) -> None:
        window_type = Qt.WindowType
        if hasattr(window_type, "ExpandedClientAreaHint"):
            self.setWindowFlag(window_type.ExpandedClientAreaHint, True)
            self.setWindowFlag(window_type.NoTitleBarBackgroundHint, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ContentsMarginsRespectsSafeArea, False)

    def _build_toolbar(self) -> QWidget:
        toolbar = WindowDragArea()
        toolbar.setObjectName("toolbar")
        toolbar.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        toolbar.setFixedHeight(TOOLBAR_HEIGHT)
        layout = QHBoxLayout(toolbar)
        layout.setContentsMargins(18, 0, 18, 0)
        layout.setSpacing(9)
        app_label = self._factory.label("Secret Holder", "breadcrumb")
        slash_label = self._factory.label("/", "breadcrumbSlash")
        self._breadcrumb_current = self._factory.label("", "breadcrumbCurrent")
        layout.addWidget(app_label)
        layout.addWidget(slash_label)
        layout.addWidget(self._breadcrumb_current)
        layout.addStretch(1)
        return toolbar

    def _build_footer(self) -> QWidget:
        footer = QWidget()
        footer.setObjectName("footer")
        footer.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        footer.setFixedHeight(FOOTER_HEIGHT)
        layout = QHBoxLayout(footer)
        layout.setContentsMargins(18, 0, 18, 0)
        layout.setSpacing(6)
        self._footer_dot = QLabel()
        self._footer_dot.setFixedSize(FOOTER_DOT_SIZE, FOOTER_DOT_SIZE)
        self._footer_text = self._factory.label("", "footerText")
        double_click_hint = self._factory.label("Двойной клик по строке тоже копирует", "footerText")
        layout.addWidget(self._footer_dot)
        layout.addWidget(self._footer_text)
        layout.addStretch(1)
        layout.addWidget(double_click_hint)
        return footer

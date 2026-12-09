from functools import lru_cache
from pathlib import Path

from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

ICONS_DIRECTORY = Path(__file__).with_name("icons")
RENDER_SCALE = 2.0


class IconProvider:
    def __init__(self, icons_directory: Path = ICONS_DIRECTORY) -> None:
        self._icons_directory = icons_directory

    def pixmap(self, name: str, color: str, size: int) -> QPixmap:
        return self._render(name, color, size)

    def icon(self, name: str, color: str, size: int, checked_color: str | None = None) -> QIcon:
        icon = QIcon()
        normal_pixmap = self._render(name, color, size)
        icon.addPixmap(normal_pixmap, QIcon.Mode.Normal, QIcon.State.Off)
        if checked_color is not None:
            checked_pixmap = self._render(name, checked_color, size)
            icon.addPixmap(checked_pixmap, QIcon.Mode.Normal, QIcon.State.On)
        return icon

    def template_icon(self, name: str, size: int) -> QIcon:
        icon = self.icon(name, "#000000", size)
        icon.setIsMask(True)
        return icon

    @lru_cache(maxsize=256)
    def _render(self, name: str, color: str, size: int) -> QPixmap:
        svg_path = self._icons_directory / f"{name}.svg"
        svg_text = svg_path.read_text(encoding="utf-8")
        colored_svg = svg_text.replace("currentColor", color)
        svg_bytes = QByteArray(colored_svg.encode("utf-8"))
        renderer = QSvgRenderer(svg_bytes)
        physical_size = round(size * RENDER_SCALE)
        pixmap = QPixmap(physical_size, physical_size)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        target = QRectF(0, 0, physical_size, physical_size)
        renderer.render(painter, target)
        painter.end()
        pixmap.setDevicePixelRatio(RENDER_SCALE)
        return pixmap

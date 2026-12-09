from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QImage, QLinearGradient, QPainter, QPainterPath

from secret_holder.ui.icon_provider import IconProvider
from secret_holder.ui.theme import ThemeColors

ICON_CANVAS_RATIO = 0.805
ICON_CORNER_RATIO = 0.225
GLYPH_RATIO = 0.5


def render_app_icon(size: int, icons: IconProvider, colors: ThemeColors) -> QImage:
    image = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    tile_size = size * ICON_CANVAS_RATIO
    offset = (size - tile_size) / 2
    tile_rect = QRectF(offset, offset, tile_size, tile_size)
    corner_radius = tile_size * ICON_CORNER_RATIO
    tile_path = QPainterPath()
    tile_path.addRoundedRect(tile_rect, corner_radius, corner_radius)
    gradient = QLinearGradient(tile_rect.topLeft(), tile_rect.bottomRight())
    top_color = QColor("#1f2a3b")
    bottom_color = QColor(colors.window)
    gradient.setColorAt(0.0, top_color)
    gradient.setColorAt(1.0, bottom_color)
    painter.fillPath(tile_path, gradient)
    border_color = QColor(colors.accent)
    border_color.setAlpha(70)
    painter.setPen(border_color)
    painter.drawPath(tile_path)
    glyph_size = round(tile_size * GLYPH_RATIO)
    glyph_pixmap = icons.pixmap("key", colors.accent, glyph_size)
    glyph_offset = (size - glyph_size) / 2
    glyph_rect = QRectF(glyph_offset, glyph_offset, glyph_size, glyph_size)
    painter.drawPixmap(glyph_rect, glyph_pixmap, QRectF(glyph_pixmap.rect()))
    painter.end()
    return image

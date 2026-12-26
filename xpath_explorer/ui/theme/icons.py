# -*- coding: utf-8 -*-
"""Single-stroke SVG icon set, tinted from the theme tokens."""

from functools import lru_cache
from typing import TYPE_CHECKING

from xpath_explorer.qt_compat import QT_AVAILABLE
from xpath_explorer.ui.theme import tokens

if TYPE_CHECKING:
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QIcon, QPixmap
else:
    from xpath_explorer.qt_compat import QIcon, QPixmap, Qt

_SIZES = (16, 20, 24, 32, 48)

# 24x24 그리드, 선 굵기 2
_SHAPES = {
    "alert": '<path d="M12 3 2 20h20z"/><path d="M12 10v4M12 17v.01"/>',
    "arrow-left": '<path d="M19 12H5M11 6l-6 6 6 6"/>',
    "arrow-right": '<path d="M5 12h14M13 6l6 6-6 6"/>',
    "bulb": '<path d="M9 18h6M10 21h4M8 14a6 6 0 1 1 8 0c-.7.6-1 1.2-1 2H9'
    'c0-.8-.3-1.4-1-2z"/>',
    "check": '<path d="m5 12 5 5 9-10"/>',
    "copy": '<rect x="9" y="9" width="11" height="11" rx="2"/>'
    '<path d="M5 15H4V4h11v1"/>',
    "dash": '<path d="M8 12h8"/>',
    "download": '<path d="M12 4v11M7 10l5 5 5-5M4 20h16"/>',
    "folder": '<path d="M3 6h6l2 2h10v11H3z"/>',
    "globe": '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3 3 15 0 18'
    'M12 3c-3 3-3 15 0 18"/>',
    "info": '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8v.01"/>',
    "minus": '<path d="M5 12h14"/>',
    "pin": '<path d="M9 3h6l-1 6 4 4H6l4-4zM12 13v8"/>',
    "play": '<path d="M7 4v16l13-8z"/>',
    "plus": '<path d="M12 5v14M5 12h14"/>',
    "refresh": '<path d="M20 11a8 8 0 1 0-2.3 6.7M20 4v7h-7"/>',
    "save": '<path d="M4 4h13l3 3v13H4zM8 4v5h7V4M8 20v-6h8v6"/>',
    "search": '<circle cx="11" cy="11" r="6"/><path d="m20 20-4.5-4.5"/>',
    "settings": '<path d="M4 7h9M17 7h3M4 17h3M11 17h9"/>'
    '<circle cx="15" cy="7" r="2"/><circle cx="9" cy="17" r="2"/>',
    "star": '<path d="m12 3 2.8 5.8 6.2.9-4.5 4.4 1 6.3L12 17.4l-5.5 3 1-6.3'
    'L3 9.7l6.2-.9z"/>',
    "stop": '<rect x="6" y="6" width="12" height="12" rx="1"/>',
    "target": '<circle cx="12" cy="12" r="7"/>'
    '<path d="M12 2v5M12 17v5M2 12h5M17 12h5"/>',
    "trash": '<path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13"/>',
    "unlock": '<rect x="5" y="11" width="14" height="9" rx="2"/>'
    '<path d="M8 11V7a4 4 0 0 1 7.5-2"/>',
    "x": '<path d="M6 6l12 12M18 6 6 18"/>',
}


def icon_names() -> tuple:
    return tuple(_SHAPES)


def _svg(name: str, color: str, filled: bool) -> bytes:
    fill = color if filled else "none"
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" '
        f'fill="{fill}" stroke="{color}" stroke-width="2" '
        f'stroke-linecap="round" stroke-linejoin="round">{_SHAPES[name]}</svg>'
    ).encode("ascii")


@lru_cache(maxsize=256)
def icon(name: str, color: str = tokens.TEXT, filled: bool = False) -> QIcon:
    """Return a tinted icon; disabled state is included."""
    result = QIcon()
    if not QT_AVAILABLE:
        return result

    from PySide6.QtCore import QByteArray, QRectF
    from PySide6.QtGui import QPainter
    from PySide6.QtSvg import QSvgRenderer

    for mode, tint in (
        (QIcon.Mode.Normal, color),
        (QIcon.Mode.Disabled, tokens.DISABLED),
    ):
        renderer = QSvgRenderer(QByteArray(_svg(name, tint, filled)))
        for size in _SIZES:
            pixmap = QPixmap(size, size)
            pixmap.fill(Qt.GlobalColor.transparent)
            painter = QPainter(pixmap)
            renderer.render(painter, QRectF(0, 0, size, size))
            painter.end()
            result.addPixmap(pixmap, mode)
    return result

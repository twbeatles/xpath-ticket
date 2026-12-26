# -*- coding: utf-8 -*-
"""QPalette matching the stylesheet, for parts QSS does not reach."""

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication

from xpath_explorer.ui.theme import tokens as t


def apply_palette(app: QApplication) -> None:
    role = QPalette.ColorRole
    palette = QPalette()
    for target, color in (
        (role.Window, t.WINDOW),
        (role.WindowText, t.TEXT),
        (role.Base, t.PANEL),
        (role.AlternateBase, t.ROW_ALT),
        (role.Text, t.TEXT),
        (role.Button, t.RAISED),
        (role.ButtonText, t.TEXT),
        (role.PlaceholderText, t.PLACEHOLDER),
        (role.Highlight, t.SELECTION),
        (role.HighlightedText, t.TEXT),
        (role.ToolTipBase, t.PANEL),
        (role.ToolTipText, t.TEXT),
        (role.Link, t.ACCENT),
    ):
        palette.setColor(target, QColor(color))
    for target in (role.WindowText, role.Text, role.ButtonText):
        palette.setColor(QPalette.ColorGroup.Disabled, target, QColor(t.DISABLED))
    app.setPalette(palette)

# -*- coding: utf-8 -*-
"""Item delegates for the XPath list."""

from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QApplication,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionViewItem,
)


class CenteredIconDelegate(QStyledItemDelegate):
    """Draw DecorationRole icons in the middle of narrow columns."""

    ICON_PX = 16

    def paint(self, painter, option, index):
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)
        opt.icon = QIcon()  # pyright: ignore[reportAttributeAccessIssue]
        opt.text = ""  # pyright: ignore[reportAttributeAccessIssue]
        widget = option.widget  # pyright: ignore[reportAttributeAccessIssue]
        style = widget.style() if widget is not None else QApplication.style()
        style.drawControl(QStyle.ControlElement.CE_ItemViewItem, opt, painter, widget)

        icon = index.data(Qt.ItemDataRole.DecorationRole)
        if isinstance(icon, QIcon):
            rect = QRect(0, 0, self.ICON_PX, self.ICON_PX)
            rect.moveCenter(option.rect.center())  # pyright: ignore[reportAttributeAccessIssue]
            icon.paint(painter, rect)

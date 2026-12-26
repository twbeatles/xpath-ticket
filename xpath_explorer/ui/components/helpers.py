# -*- coding: utf-8 -*-
"""Shared helpers for tones, icon buttons, tables, and dialog footers."""

from typing import TYPE_CHECKING, Any, Optional

from xpath_explorer.ui.theme import tokens
from xpath_explorer.ui.theme.icons import icon

if TYPE_CHECKING:
    from PySide6.QtCore import QSize, Qt
    from PySide6.QtGui import QColor
    from PySide6.QtWidgets import (
        QAbstractItemView,
        QHBoxLayout,
        QHeaderView,
        QPushButton,
        QTableWidgetItem,
    )
else:
    from xpath_explorer.qt_compat import (
        QAbstractItemView,
        QColor,
        QHBoxLayout,
        QHeaderView,
        QPushButton,
        QSize,
        Qt,
        QTableWidgetItem,
    )


def repolish(widget: Any) -> None:
    """Re-evaluate the stylesheet after an objectName/property change."""
    style = widget.style()
    if style is not None:
        style.unpolish(widget)
        style.polish(widget)


def set_tone(widget: Any, tone: str) -> None:
    """Color a label by meaning (see tokens.TONES) instead of a raw hex."""
    if tone not in tokens.TONES:
        raise ValueError(f"unknown tone: {tone}")
    if not hasattr(widget, "setProperty"):
        return
    if widget.property("tone") == tone:
        return
    widget.setProperty("tone", tone)
    repolish(widget)


def tone_color(tone: str) -> QColor:
    return QColor(tokens.TONES[tone])


def make_button(
    text: str,
    icon_name: str = "",
    role: str = "",
    tooltip: str = "",
) -> QPushButton:
    """Text button. role: primary | picker | danger | row_btn."""
    button = QPushButton(text)
    if role:
        button.setObjectName(role)
    if role in ("danger", "row_btn"):
        # 대화상자에서 Enter를 눌렀을 때 자동으로 실행되지 않게 한다.
        button.setAutoDefault(False)
    if icon_name:
        color = {
            "primary": tokens.ON_ACCENT,
            "picker": tokens.ON_ACCENT,
            "danger": tokens.ERROR,
        }.get(role, tokens.TEXT)
        button.setIcon(icon(icon_name, color))
    if tooltip:
        button.setToolTip(tooltip)
    return button


def make_icon_button(icon_name: str, label: str) -> QPushButton:
    """Icon-only button; label doubles as tooltip and accessible name."""
    button = QPushButton()
    button.setObjectName("icon_btn")
    button.setIcon(icon(icon_name))
    button.setIconSize(QSize(16, 16))
    button.setToolTip(label)
    button.setAccessibleName(label)
    return button


def prepare_table(table: Any) -> None:
    """Read-only, row-selecting table without row numbers."""
    vertical = table.verticalHeader()
    if vertical is not None:
        vertical.setVisible(False)
    horizontal = table.horizontalHeader()
    if horizontal is not None:
        horizontal.setDefaultAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        )
        horizontal.setHighlightSections(False)
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    table.setAlternatingRowColors(True)
    table.setShowGrid(False)
    # Tab은 다음 컨트롤로 이동한다. 셀 이동은 방향키를 쓴다.
    table.setTabKeyNavigation(False)


def set_row_button(table: Any, row: int, column: int, button: QPushButton) -> None:
    """Put a button in a cell and keep the column wide enough for its text."""
    table.setCellWidget(row, column, button)
    button.ensurePolished()
    header = table.horizontalHeader()
    if header is None:
        return
    header.setSectionResizeMode(column, QHeaderView.ResizeMode.Fixed)
    needed = button.sizeHint().width() + 8
    if row == 0 or table.columnWidth(column) < needed:
        table.setColumnWidth(column, max(needed, header.sectionSizeHint(column)))


def result_item(success: bool) -> QTableWidgetItem:
    """Pass/fail cell that does not rely on color alone."""
    item = QTableWidgetItem("성공" if success else "실패")
    item.setForeground(tone_color("success" if success else "error"))
    return item


def dialog_footer(
    close_button: QPushButton,
    *actions: QPushButton,
    left: Optional[list] = None,
) -> QHBoxLayout:
    """Button row: secondary left, main actions and close on the right."""
    row = QHBoxLayout()
    for button in left or []:
        row.addWidget(button)
    row.addStretch()
    for button in (*actions, close_button):
        row.addWidget(button)
    return row


def show_result(view: Any, text: str, tone: str = "default") -> None:
    """Write a validation result and mark the box by outcome."""
    view.setPlainText(text)
    set_tone(view, tone)

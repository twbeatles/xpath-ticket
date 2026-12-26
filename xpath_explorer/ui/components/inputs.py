# -*- coding: utf-8 -*-
"""Input widgets that ignore accidental wheel changes, plus search."""

from typing import Optional

from PySide6.QtGui import QWheelEvent
from PySide6.QtWidgets import QComboBox, QDoubleSpinBox, QLineEdit, QSpinBox

from xpath_explorer.ui.theme import tokens
from xpath_explorer.ui.theme.icons import icon


class NoWheelComboBox(QComboBox):
    """휠 스크롤로 값이 변경되지 않는 ComboBox"""

    def wheelEvent(self, e: Optional[QWheelEvent]):
        # 휠 이벤트 무시 (부모에게 전달)
        if e is not None:
            e.ignore()


class NoWheelSpinBox(QSpinBox):
    """휠 스크롤로 값이 변경되지 않는 SpinBox"""

    def wheelEvent(self, e: Optional[QWheelEvent]):
        if e is not None:
            e.ignore()


class NoWheelDoubleSpinBox(QDoubleSpinBox):
    """휠 스크롤로 값이 변경되지 않는 DoubleSpinBox"""

    def wheelEvent(self, e: Optional[QWheelEvent]):
        if e is not None:
            e.ignore()


class ModernSearchInput(QLineEdit):
    """돋보기 아이콘과 지우기 버튼이 있는 검색 입력."""

    def __init__(self, placeholder: str = "검색...", parent=None):
        super().__init__(parent)
        self.setPlaceholderText(placeholder)
        self.setAccessibleName(placeholder.rstrip(". "))
        self.setClearButtonEnabled(True)
        self.addAction(
            icon("search", tokens.MUTED), QLineEdit.ActionPosition.LeadingPosition
        )

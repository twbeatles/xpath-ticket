# -*- coding: utf-8 -*-
"""
XPath item table model (Model/View optimization).
"""

from typing import Dict, List, Optional

from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt

from xpath_explorer.core.config import XPathItem
from xpath_explorer.core.constants import category_to_label
from xpath_explorer.ui.components.helpers import tone_color
from xpath_explorer.ui.theme import tokens
from xpath_explorer.ui.theme.icons import icon


def validation_state(item: XPathItem) -> str:
    """verified | failed | untested. 미검증 항목을 실패로 보이지 않게 구분한다."""
    if item.is_verified:
        return "verified"
    return "failed" if item.test_count > 0 else "untested"


VALIDATION_LABELS = {
    "verified": "검증 성공",
    "failed": "검증 실패",
    "untested": "아직 검증하지 않음",
}


class XPathItemTableModel(QAbstractTableModel):
    COLUMN_FAVORITE = 0
    COLUMN_STATUS = 1
    COLUMN_NAME = 2
    COLUMN_CATEGORY = 3
    COLUMN_DESCRIPTION = 4
    COLUMN_SUCCESS_RATE = 5
    COLUMN_DELETE = 6

    HEADERS = ["", "", "이름", "카테고리", "설명", "성공률", ""]
    HEADER_HINTS = ["즐겨찾기", "검증 상태", "", "", "", "검증 성공률", "삭제"]

    ROLE_ITEM_NAME = int(Qt.ItemDataRole.UserRole) + 1
    ROLE_SEARCH_TEXT = int(Qt.ItemDataRole.UserRole) + 2

    def __init__(self, items: Optional[List[XPathItem]] = None, parent=None):
        super().__init__(parent)
        self._items: List[XPathItem] = []
        self._name_to_row: Dict[str, int] = {}
        self._search_cache: Dict[str, str] = {}
        self.set_items(items or [])

    def rowCount(self, parent=QModelIndex()) -> int:
        if parent.isValid():
            return 0
        return len(self._items)

    def columnCount(self, parent=QModelIndex()) -> int:
        if parent.isValid():
            return 0
        return len(self.HEADERS)

    def headerData(self, section: int, orientation, role=Qt.ItemDataRole.DisplayRole):
        if role in (
            Qt.ItemDataRole.ToolTipRole,
            Qt.ItemDataRole.AccessibleTextRole,
        ):
            if orientation == Qt.Orientation.Horizontal and 0 <= section < len(
                self.HEADER_HINTS
            ):
                return self.HEADER_HINTS[section] or None
            return None
        if role != Qt.ItemDataRole.DisplayRole:
            return None
        if orientation == Qt.Orientation.Horizontal and 0 <= section < len(
            self.HEADERS
        ):
            return self.HEADERS[section]
        return None

    def flags(self, index: QModelIndex):
        if not index.isValid():
            return Qt.ItemFlag.NoItemFlags
        return Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable

    def data(self, index: QModelIndex, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        row = index.row()
        if row < 0 or row >= len(self._items):
            return None

        item = self._items[row]
        col = index.column()

        if role == Qt.ItemDataRole.DisplayRole:
            if col == self.COLUMN_NAME:
                return item.name
            if col == self.COLUMN_CATEGORY:
                return category_to_label(item.category)
            if col == self.COLUMN_DESCRIPTION:
                if item.tags:
                    return f"{item.description} [{', '.join(item.tags)}]"
                return item.description
            if col == self.COLUMN_SUCCESS_RATE:
                return f"{item.success_rate:.0f}%" if item.test_count > 0 else "-"

        if role == Qt.ItemDataRole.DecorationRole:
            return self._decoration(item, col)

        if role == Qt.ItemDataRole.AccessibleTextRole:
            if col == self.COLUMN_FAVORITE:
                return "즐겨찾기" if item.is_favorite else "즐겨찾기 아님"
            if col == self.COLUMN_STATUS:
                return VALIDATION_LABELS[validation_state(item)]
            if col == self.COLUMN_DELETE:
                return f"{item.name} 삭제"

        if role == Qt.ItemDataRole.TextAlignmentRole:
            if col in (self.COLUMN_SUCCESS_RATE,):
                return int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        if role == Qt.ItemDataRole.ForegroundRole:
            if col == self.COLUMN_SUCCESS_RATE and item.test_count > 0:
                if item.success_rate >= 80:
                    return tone_color("success")
                if item.success_rate >= 50:
                    return tone_color("warning")
                return tone_color("error")

        if role == Qt.ItemDataRole.ToolTipRole:
            if col == self.COLUMN_FAVORITE:
                return "즐겨찾기 해제" if item.is_favorite else "즐겨찾기 추가"
            if col == self.COLUMN_STATUS:
                return VALIDATION_LABELS[validation_state(item)]
            if col == self.COLUMN_DELETE:
                return "항목 삭제"
            if col == self.COLUMN_NAME:
                return f"{item.name}\n{item.xpath}"
            if col == self.COLUMN_DESCRIPTION:
                text = self.data(index, Qt.ItemDataRole.DisplayRole)
                return text or None

        if role == self.ROLE_ITEM_NAME:
            return item.name

        if role == self.ROLE_SEARCH_TEXT:
            cached = self._search_cache.get(item.name)
            if cached is None:
                cached = " ".join(
                    [
                        item.name.lower(),
                        item.description.lower(),
                        item.xpath.lower(),
                        " ".join(t.lower() for t in item.tags),
                    ]
                )
                self._search_cache[item.name] = cached
            return cached

        return None

    def _decoration(self, item: XPathItem, col: int):
        if col == self.COLUMN_FAVORITE:
            if item.is_favorite:
                return icon("star", tokens.WARNING, True)
            return icon("star", tokens.CONTROL_BORDER)
        if col == self.COLUMN_STATUS:
            return {
                "verified": icon("check", tokens.SUCCESS),
                "failed": icon("x", tokens.ERROR),
                "untested": icon("dash", tokens.MUTED),
            }[validation_state(item)]
        if col == self.COLUMN_DELETE:
            return icon("trash", tokens.MUTED)
        return None

    def set_items(self, items: List[XPathItem]):
        self.beginResetModel()
        self._items = sorted(list(items), key=lambda x: x.sort_order)
        self._rebuild_indexes()
        self.endResetModel()

    def _rebuild_indexes(self):
        self._name_to_row = {item.name: idx for idx, item in enumerate(self._items)}
        self._search_cache.clear()

    def get_item(self, row: int) -> Optional[XPathItem]:
        if 0 <= row < len(self._items):
            return self._items[row]
        return None

    def row_for_name(self, item_name: str) -> Optional[int]:
        row = self._name_to_row.get(item_name)
        if row is not None and 0 <= row < len(self._items):
            if self._items[row].name == item_name:
                return row
        self._rebuild_indexes()
        return self._name_to_row.get(item_name)

    def notify_item_changed(self, item_name: str):
        row = self.row_for_name(item_name)
        if row is None:
            return
        self._search_cache.pop(item_name, None)
        left = self.index(row, 0)
        right = self.index(row, self.columnCount() - 1)
        self.dataChanged.emit(left, right)

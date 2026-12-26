# -*- coding: utf-8 -*-
# pyright: reportAttributeAccessIssue=false, reportCallIssue=false, reportArgumentType=false
"""XPath Explorer mixin module (auto-split from legacy main file)."""

from datetime import datetime
from typing import Any, Dict, List

from xpath_explorer.qt_compat import (
    QAbstractItemView,
    QDialog,
    QHeaderView,
    QMessageBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)
from xpath_explorer.ui.components.helpers import (
    dialog_footer,
    make_button,
    prepare_table,
)


class ExplorerDataHistoryMixin:
    def _show_xpath_history(self):
        """[BUG-005] 히스토리 중복 제거된 목록 표시"""
        history = self._load_xpath_history_data()
        if not history:
            self._show_toast("히스토리가 비어있습니다.", "info")
            return

        dialog = QDialog(self)
        dialog.setWindowTitle("XPath 히스토리")
        dialog.resize(600, 400)

        layout = QVBoxLayout(dialog)

        table = QTableWidget()
        table.setColumnCount(4)
        table.setHorizontalHeaderLabels(["날짜", "태그", "XPath", "프레임"])
        prepare_table(table)
        history_hh = table.horizontalHeader()
        if history_hh is not None:
            history_hh.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
            history_hh.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)

        # 최신순 정렬
        for row_data in reversed(history):
            row = table.rowCount()
            table.insertRow(row)
            table.setItem(row, 0, QTableWidgetItem(row_data.get("time", "")))
            table.setItem(row, 1, QTableWidgetItem(row_data.get("tag", "")))
            table.setItem(row, 2, QTableWidgetItem(row_data.get("xpath", "")))
            table.setItem(row, 3, QTableWidgetItem(row_data.get("frame", "main")))

        table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        table.doubleClicked.connect(lambda: self._use_history_item(table, dialog))

        layout.addWidget(table)

        btn_use = make_button("편집기에 적용", role="primary")
        btn_use.setEnabled(False)
        btn_use.clicked.connect(lambda: self._use_history_item(table, dialog))
        table.itemSelectionChanged.connect(
            lambda: btn_use.setEnabled(bool(table.selectedItems()))
        )
        btn_clear = make_button("모두 지우기", "trash", "danger")
        btn_clear.clicked.connect(lambda: self._clear_history(dialog))
        btn_close = make_button("닫기")
        btn_close.clicked.connect(dialog.reject)
        layout.addLayout(dialog_footer(btn_close, btn_use, left=[btn_clear]))
        dialog.exec()

    def _add_to_history(self, xpath, css, tag, frame):
        """[BUG-005] 중복 방지하며 히스토리 추가"""
        history = self._load_xpath_history_data()

        new_entry = {
            "xpath": xpath,
            "css": css,
            "tag": tag,
            "frame": frame,
            "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }

        # 중복 검사 (최근 10개만 검사해도 충분)
        is_duplicate = False
        for entry in history[-10:]:
            if entry["xpath"] == xpath and entry["frame"] == frame:
                is_duplicate = True
                break

        if not is_duplicate:
            history.append(new_entry)
            # 최대 100개 유지
            if len(history) > 100:
                history = history[-100:]
            self._save_xpath_history_data(history)

    def _load_xpath_history_data(self):
        raw = self.settings.value("xpath_history", [])
        if not isinstance(raw, list):
            return []

        normalized: List[Dict[str, Any]] = []
        for row in raw:
            if isinstance(row, dict):
                normalized.append(dict(row))
        return normalized

    def _save_xpath_history_data(self, history):
        self.settings.setValue("xpath_history", history)

    def _use_history_item(self, table, dialog):
        selected = table.selectedItems()
        if not selected:
            return

        row = selected[0].row()
        xpath = table.item(row, 2).text()

        self.input_xpath.setPlainText(xpath)
        self.right_tabs.setCurrentIndex(0)
        self._show_toast("히스토리에서 불러왔습니다.", "success")
        dialog.accept()

    def _clear_history(self, dialog):
        if (
            QMessageBox.question(
                dialog,
                "히스토리 삭제",
                "히스토리를 모두 삭제할까요?\n되돌릴 수 없습니다.",
            )
            == QMessageBox.StandardButton.Yes
        ):
            self._save_xpath_history_data([])
            dialog.reject()
            self._show_toast("히스토리가 삭제되었습니다.", "success")

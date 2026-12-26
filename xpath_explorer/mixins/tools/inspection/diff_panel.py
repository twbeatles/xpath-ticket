# -*- coding: utf-8 -*-
# pyright: reportAttributeAccessIssue=false, reportCallIssue=false, reportArgumentType=false
"""XPath Explorer mixin module (auto-split from legacy main file)."""

from xpath_explorer.qt_compat import (
    QDialog,
    QHeaderView,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)
from xpath_explorer.ui.components.helpers import (
    dialog_footer,
    make_button,
    prepare_table,
    tone_color,
)
from xpath_explorer.workers.background import (
    DiffAnalyzeWorker,
)

DIFF_STATUS = {
    "unchanged": ("변경 없음", "success"),
    "modified": ("변경됨", "warning"),
    "missing": ("찾지 못함", "error"),
    "found": ("찾음", "info"),
}


class DiffInspectionMixin:
    def _show_diff_analyzer(self):
        """Diff 분석 다이얼로그 (Selenium 전용: 항목 조회가 Selenium 드라이버 기준)."""
        if not self.browser.is_alive():
            self._show_toast(
                "Selenium 브라우저를 먼저 연결하세요. Diff 항목 분석은 Selenium 연결이 필요합니다.",
                "warning",
            )
            return

        if self._abort_if_driver_busy("Diff 분석"):
            return

        if not self.config.items:
            self._show_toast("분석할 항목이 없습니다.", "warning")
            return

        dialog = QDialog(self)
        dialog.setWindowTitle("XPath 변경 감지 (Diff 분석)")
        dialog.resize(800, 550)

        layout = QVBoxLayout(dialog)

        # 분석 버튼
        btn_analyze = make_button("전체 분석 실행", "search", "primary")
        layout.addWidget(btn_analyze)

        # 요약 라벨
        lbl_summary = QLabel("저장된 요소 정보와 현재 페이지를 비교합니다.")
        lbl_summary.setObjectName("summary")
        lbl_summary.setWordWrap(True)
        layout.addWidget(lbl_summary)

        # 결과 테이블
        table = QTableWidget()
        table.setColumnCount(4)
        table.setHorizontalHeaderLabels(["상태", "항목", "변경 사항", "XPath"])
        diff_hh = table.horizontalHeader()
        if diff_hh is not None:
            diff_hh.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
            for column in (0, 1):
                diff_hh.setSectionResizeMode(
                    column, QHeaderView.ResizeMode.ResizeToContents
                )
        table.setColumnWidth(3, 200)
        prepare_table(table)
        layout.addWidget(table)

        def _render_diff_results(results):
            table.setUpdatesEnabled(False)
            try:
                table.setRowCount(len(results))
                unchanged = modified = missing = 0
                for row, result in enumerate(results):
                    label, tone = DIFF_STATUS.get(result.status, ("확인 필요", "muted"))
                    status_item = QTableWidgetItem(label)
                    status_item.setForeground(tone_color(tone))
                    table.setItem(row, 0, status_item)

                    table.setItem(row, 1, QTableWidgetItem(result.item_name))

                    changes_text = ", ".join(result.changes) if result.changes else "-"
                    table.setItem(row, 2, QTableWidgetItem(changes_text))

                    xpath_short = (
                        result.xpath[:40] + "..."
                        if len(result.xpath) > 40
                        else result.xpath
                    )
                    xpath_item = QTableWidgetItem(xpath_short)
                    xpath_item.setToolTip(result.xpath)
                    table.setItem(row, 3, xpath_item)

                    if result.status == "unchanged":
                        unchanged += 1
                    elif result.status == "modified":
                        modified += 1
                    elif result.status == "missing":
                        missing += 1
                lbl_summary.setText(
                    f"분석 완료: 변경 없음 {unchanged}개 · 변경됨 {modified}개 · 찾지 못함 {missing}개"
                )
            finally:
                table.setUpdatesEnabled(True)

        def _on_diff_progress(_value, message):
            lbl_summary.setText(message)

        def _on_diff_completed(results):
            btn_analyze.setEnabled(True)
            self.diff_worker = None
            _render_diff_results(results)

        def _on_diff_failed(message):
            btn_analyze.setEnabled(True)
            self.diff_worker = None
            lbl_summary.setText(f"분석 실패: {message}")

        def run_analysis():
            if self.diff_worker and self.diff_worker.isRunning():
                return
            lbl_summary.setText("분석 중...")
            btn_analyze.setEnabled(False)
            self.diff_worker = DiffAnalyzeWorker(
                list(self.config.items), self.browser, self.diff_analyzer
            )
            self.diff_worker.progress.connect(_on_diff_progress)
            self.diff_worker.completed.connect(_on_diff_completed)
            self.diff_worker.failed.connect(_on_diff_failed)
            self.diff_worker.start()

        btn_analyze.clicked.connect(run_analysis)

        dialog.finished.connect(
            lambda _=None: (
                self.diff_worker.cancel()
                if self.diff_worker and self.diff_worker.isRunning()
                else None
            )
        )

        # 닫기 버튼
        btn_close = make_button("닫기")
        btn_close.clicked.connect(dialog.reject)
        layout.addLayout(dialog_footer(btn_close))

        dialog.exec()

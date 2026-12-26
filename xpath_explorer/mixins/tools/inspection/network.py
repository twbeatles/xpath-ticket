# -*- coding: utf-8 -*-
# pyright: reportAttributeAccessIssue=false, reportCallIssue=false, reportArgumentType=false
"""XPath Explorer mixin module (auto-split from legacy main file)."""

from xpath_explorer.qt_compat import (
    QDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)
from xpath_explorer.ui.components.helpers import (
    dialog_footer,
    make_button,
    prepare_table,
    set_tone,
)


class NetworkInspectionMixin:
    def _show_network_analyzer(self):
        """네트워크 분석 다이얼로그"""
        try:
            from xpath_explorer.browser.playwright import NetworkAnalyzer
        except ImportError:
            self._show_toast("Playwright 모듈을 찾을 수 없습니다.", "error")
            return

        analyzer = NetworkAnalyzer()
        if not analyzer.is_playwright_available():
            QMessageBox.warning(
                self,
                "Playwright 필요",
                "네트워크 분석 기능을 사용하려면 Playwright가 필요합니다.\n\n"
                "설치 방법:\n"
                "pip install playwright\n"
                "playwright install chromium",
            )
            return

        dialog = QDialog(self)
        dialog.setWindowTitle("네트워크 분석")
        dialog.resize(900, 600)

        layout = QVBoxLayout(dialog)

        # 상태 및 컨트롤
        ctrl_layout = QHBoxLayout()

        lbl_status = QLabel("대기 중")
        ctrl_layout.addWidget(lbl_status)

        input_url = QLineEdit()
        input_url.setPlaceholderText("분석할 URL 입력...")
        input_url.setText(self.config.url or "https://")
        ctrl_layout.addWidget(input_url, 2)

        btn_start = make_button("캡처 시작", "play", "primary")
        btn_stop = make_button("중지", "stop")
        btn_stop.setEnabled(False)

        ctrl_layout.addWidget(btn_start)
        ctrl_layout.addWidget(btn_stop)

        layout.addLayout(ctrl_layout)

        # 결과 테이블
        table = QTableWidget()
        table.setColumnCount(5)
        table.setHorizontalHeaderLabels(["메서드", "상태", "유형", "크기(B)", "URL"])
        prepare_table(table)
        network_hh = table.horizontalHeader()
        if network_hh is not None:
            network_hh.setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        layout.addWidget(table)

        # 이벤트 핸들러
        def start_capture():
            url = input_url.text().strip()
            if not url:
                self._show_toast("분석할 URL을 입력하세요.", "warning")
                input_url.setFocus()
                return

            lbl_status.setText("브라우저 시작 중...")
            set_tone(lbl_status, "muted")
            lbl_status.repaint()

            if analyzer.start_browser(url, headless=False):
                analyzer.start_capture()
                lbl_status.setText("캡처 중... (페이지 조작 후 중지)")
                set_tone(lbl_status, "success")
                btn_start.setEnabled(False)
                btn_stop.setEnabled(True)
            else:
                last_error = getattr(analyzer, "last_error", "")
                if last_error:
                    lbl_status.setText(f"시작 실패: {last_error}")
                    self._show_toast(
                        f"네트워크 분석기 시작 실패: {last_error}", "error"
                    )
                else:
                    lbl_status.setText("시작 실패")
                set_tone(lbl_status, "error")

        def stop_capture():
            requests = analyzer.stop_capture()
            analyzer.close()

            lbl_status.setText(f"완료 ({len(requests)}개 요청)")
            set_tone(lbl_status, "info")
            btn_start.setEnabled(True)
            btn_stop.setEnabled(False)

            # 테이블 채우기
            table.setRowCount(0)
            for req in requests:
                row = table.rowCount()
                table.insertRow(row)
                table.setItem(row, 0, QTableWidgetItem(req.method))
                table.setItem(row, 1, QTableWidgetItem(str(req.status)))
                table.setItem(row, 2, QTableWidgetItem(req.resource_type))
                table.setItem(row, 3, QTableWidgetItem(f"{req.response_size}"))
                url_item = QTableWidgetItem(req.url[:100])
                url_item.setToolTip(req.url)
                table.setItem(row, 4, url_item)

        btn_start.clicked.connect(start_capture)
        btn_stop.clicked.connect(stop_capture)

        # 닫기 버튼, 창의 X, Esc 어느 쪽으로 닫아도 분석용 브라우저를 정리한다.
        dialog.finished.connect(lambda _=None: analyzer.close())

        btn_close = make_button("닫기")
        btn_close.clicked.connect(dialog.reject)
        layout.addLayout(dialog_footer(btn_close))

        dialog.exec()

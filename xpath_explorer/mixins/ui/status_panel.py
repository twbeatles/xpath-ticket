# -*- coding: utf-8 -*-
# pyright: reportAttributeAccessIssue=false, reportCallIssue=false, reportArgumentType=false
"""XPath Explorer mixin module (auto-split from legacy main file)."""

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QProgressBar

from xpath_explorer.core.constants import (
    BROWSER_CHECK_INTERVAL,
)
from xpath_explorer.ui.components.helpers import make_button, make_icon_button


class ExplorerUIStatusPanelMixin:
    def _create_status_panel(self):
        """하단 작업 표시줄: 진행 상황, 취소, 글꼴 크기."""
        self.status_layout = QHBoxLayout()
        self.status_layout.setSpacing(8)

        self.lbl_task = QLabel("")
        self.lbl_task.setObjectName("info_label")
        self.status_layout.addWidget(self.lbl_task)

        self.progress_bar = QProgressBar()
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setAccessibleName("작업 진행률")
        self.status_layout.addWidget(self.progress_bar, 1)

        self.btn_cancel_task = make_button("취소", tooltip="진행 중인 작업 취소 (Esc)")
        self.btn_cancel_task.clicked.connect(self._cancel_active_task)
        self.status_layout.addWidget(self.btn_cancel_task)
        for widget in (self.lbl_task, self.progress_bar, self.btn_cancel_task):
            widget.setVisible(False)

        self.status_layout.addStretch()

        separator = QFrame()
        separator.setObjectName("separator")
        self.status_layout.addWidget(separator)

        btn_zoom_out = make_icon_button("minus", "글꼴 작게 (Ctrl+-)")
        btn_zoom_out.clicked.connect(self._decrease_font)
        self.lbl_font_size = QLabel("")
        self.lbl_font_size.setObjectName("info_label")
        btn_zoom_in = make_icon_button("plus", "글꼴 크게 (Ctrl++)")
        btn_zoom_in.clicked.connect(self._increase_font)
        for widget in (btn_zoom_out, self.lbl_font_size, btn_zoom_in):
            self.status_layout.addWidget(widget)

    def _begin_task(self, message: str):
        """브라우저를 점유하는 작업 시작을 표시하고 충돌하는 조작을 막는다."""
        self.progress_bar.setValue(0)
        self.lbl_task.setText(message)
        self.btn_cancel_task.setEnabled(True)
        for widget in (self.lbl_task, self.progress_bar, self.btn_cancel_task):
            widget.setVisible(True)
        self.btn_open.setEnabled(False)

    def _update_task(self, value: int, message: str):
        self.progress_bar.setValue(value)
        if self.btn_cancel_task.isEnabled():
            self.lbl_task.setText(message)

    def _end_task(self):
        for widget in (self.lbl_task, self.progress_bar, self.btn_cancel_task):
            widget.setVisible(False)
        self.btn_open.setEnabled(True)

    def _cancel_active_task(self) -> bool:
        """실행 중인 전체 검증/배치 테스트를 취소한다."""
        cancelled = False
        for name in ("validate_worker", "batch_worker"):
            worker = getattr(self, name, None)
            if worker is not None and worker.isRunning():
                worker.cancel()
                cancelled = True
        if cancelled:
            self._task_cancelled = True
            button = getattr(self, "btn_cancel_task", None)
            if button is not None:
                button.setEnabled(False)
                self.lbl_task.setText("취소하는 중...")
        return cancelled

    def _setup_timers(self):
        """주기적 작업 타이머"""
        self.check_timer = QTimer(self)
        self.check_timer.timeout.connect(self._check_browser)
        self.check_timer.start(BROWSER_CHECK_INTERVAL)

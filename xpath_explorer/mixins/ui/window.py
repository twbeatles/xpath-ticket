# -*- coding: utf-8 -*-
# pyright: reportAttributeAccessIssue=false, reportCallIssue=false, reportArgumentType=false
"""XPath Explorer mixin module (auto-split from legacy main file)."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QSplitter, QVBoxLayout, QWidget

from xpath_explorer.core.constants import (
    APP_TITLE,
)
from xpath_explorer.ui.styles import build_style
from xpath_explorer.ui.theme.palette import apply_palette
from xpath_explorer.ui.widgets import ToastWidget


class ExplorerUIWindowMixin:
    def _init_ui(self):
        """UI 초기화"""
        self.setWindowTitle(APP_TITLE)
        self.setMinimumSize(960, 600)
        self.resize(1400, 900)

        app = QApplication.instance()
        if isinstance(app, QApplication):
            apply_palette(app)
        self.setStyleSheet(build_style(self._font_size))

        central_widget = QWidget()
        central_widget.setObjectName("app_root")
        self.setCentralWidget(central_widget)

        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(8)
        main_layout.setContentsMargins(12, 10, 12, 8)

        self._create_menu()
        self._create_browser_panel()
        main_layout.addLayout(self.browser_layout)
        main_layout.addLayout(self._create_url_panel())

        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.splitter.setChildrenCollapsible(False)
        main_layout.addWidget(self.splitter, 1)

        self.left_panel = QWidget()
        self._create_list_panel()
        self.splitter.addWidget(self.left_panel)

        self.right_panel = QWidget()
        self._create_editor_panel()
        self.splitter.addWidget(self.right_panel)

        self.splitter.setStretchFactor(0, 6)
        self.splitter.setStretchFactor(1, 5)
        self.splitter.setSizes([740, 620])

        self._create_status_panel()
        main_layout.addLayout(self.status_layout)

        self._set_browser_controls_enabled(False)
        self.toast = ToastWidget(self)

    def resizeEvent(self, a0):
        """[BUG-002] 윈도우 리사이즈 시 Toast 위치 업데이트"""
        super().resizeEvent(a0)
        if hasattr(self, "toast") and self.toast.isVisible():
            self.toast._update_position()

# -*- coding: utf-8 -*-
# pyright: reportAttributeAccessIssue=false, reportCallIssue=false, reportArgumentType=false
"""XPath Explorer mixin module (auto-split from legacy main file)."""

from PySide6.QtWidgets import QHBoxLayout, QLineEdit

from xpath_explorer.ui.components.helpers import make_button, make_icon_button


class ExplorerUIUrlPanelMixin:
    def _create_url_panel(self) -> QHBoxLayout:
        """페이지 이동 줄: 뒤로, 앞으로, 새로고침, 주소."""
        layout = QHBoxLayout()
        layout.setSpacing(4)

        self.btn_back = make_icon_button("arrow-left", "뒤로가기")
        self.btn_back.clicked.connect(self._browser_back)
        self.btn_forward = make_icon_button("arrow-right", "앞으로가기")
        self.btn_forward.clicked.connect(self._browser_forward)
        self.btn_refresh_page = make_icon_button("refresh", "페이지 새로고침")
        self.btn_refresh_page.clicked.connect(self._browser_refresh)
        for button in (self.btn_back, self.btn_forward, self.btn_refresh_page):
            layout.addWidget(button)

        self.input_url = QLineEdit()
        self.input_url.setPlaceholderText("이동할 주소 (https://...)")
        self.input_url.setAccessibleName("주소")
        self.input_url.returnPressed.connect(self._navigate)
        layout.addWidget(self.input_url, 1)

        self.btn_go = make_button("이동")
        self.btn_go.clicked.connect(self._navigate)
        layout.addWidget(self.btn_go)
        return layout

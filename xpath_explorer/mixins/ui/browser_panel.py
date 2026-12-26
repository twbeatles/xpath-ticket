# -*- coding: utf-8 -*-
# pyright: reportAttributeAccessIssue=false, reportCallIssue=false, reportArgumentType=false
"""XPath Explorer mixin module (auto-split from legacy main file)."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMenu,
    QToolButton,
)

from xpath_explorer.core.constants import (
    SITE_PRESETS,
)
from xpath_explorer.ui.components.helpers import make_button, make_icon_button
from xpath_explorer.ui.widgets import NoWheelComboBox, StatusIndicator


def _separator() -> QFrame:
    line = QFrame()
    line.setObjectName("separator")
    return line


class ExplorerUIBrowserPanelMixin:
    def _create_browser_panel(self):
        """브라우저 연결, 프리셋, 창/프레임 선택."""
        self.browser_layout = QHBoxLayout()
        self.browser_layout.setSpacing(6)

        self.btn_open = make_button("브라우저 열기", "globe", "primary")
        self.btn_open.setToolTip("크롬 브라우저를 실행합니다.")
        self.btn_open.clicked.connect(self._toggle_browser)
        self.browser_layout.addWidget(self.btn_open)

        self.status_indicator = StatusIndicator()
        self.browser_layout.addWidget(self.status_indicator)
        self.lbl_status = QLabel("연결 안 됨")
        self.lbl_status.setProperty("tone", "muted")
        self.lbl_status.setToolTip("브라우저 연결 상태")
        self.browser_layout.addWidget(self.lbl_status)
        self.browser_layout.addWidget(_separator())

        self.combo_preset = NoWheelComboBox()
        self.combo_preset.addItems(list(SITE_PRESETS.keys()))
        self.combo_preset.setToolTip("사이트에 맞는 XPath 목록을 불러옵니다.")
        self.combo_preset.currentTextChanged.connect(self._on_preset_changed)
        self._add_labeled_combo("프리셋", self.combo_preset, stretch=2)
        self.browser_layout.addWidget(_separator())

        self.combo_windows = NoWheelComboBox()
        self.combo_windows.setPlaceholderText("연결 필요")
        self.combo_windows.setToolTip("작업할 브라우저 창/탭")
        self.combo_windows.currentIndexChanged.connect(self._on_window_changed)
        self._add_labeled_combo("창", self.combo_windows, stretch=3)

        self.btn_refresh_wins = make_icon_button("refresh", "창 목록 새로고침")
        self.btn_refresh_wins.clicked.connect(lambda: self._refresh_windows())
        self.browser_layout.addWidget(self.btn_refresh_wins)

        self.combo_frames = NoWheelComboBox()
        self.combo_frames.setPlaceholderText("연결 필요")
        self.combo_frames.setToolTip("작업할 iframe")
        self.combo_frames.currentIndexChanged.connect(self._on_frame_changed)
        self._add_labeled_combo("프레임", self.combo_frames, stretch=3)

        self.btn_scan_frames = make_icon_button("search", "프레임 다시 찾기")
        self.btn_scan_frames.clicked.connect(lambda: self._scan_frames(notify=True))
        self.browser_layout.addWidget(self.btn_scan_frames)

        self.btn_export_dom = QToolButton()
        self.btn_export_dom.setText("DOM 저장")
        self.btn_export_dom.setObjectName("menu_button")
        self.btn_export_dom.setToolTip("DOM 저장 범위 선택")
        self.btn_export_dom.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        selenium_dom_menu = QMenu(self.btn_export_dom)
        selenium_dom_menu.addAction(
            "전체 DOM 저장",
            lambda: self._export_dom_selenium_htm(scope="all", include_frames=True),
        )
        selenium_dom_menu.addAction(
            "현재 창 DOM 저장",
            lambda: self._export_dom_selenium_htm(
                scope="current", include_frames=False
            ),
        )
        selenium_dom_menu.addAction(
            "현재 창 + iframe DOM 저장",
            lambda: self._export_dom_selenium_htm(scope="current", include_frames=True),
        )
        selenium_dom_menu.addAction(
            "분석용 번들 저장 (.zip)",
            lambda: self._export_dom_bundle(scope="all", include_frames=True),
        )
        self.btn_export_dom.setMenu(selenium_dom_menu)
        self.browser_layout.addWidget(self.btn_export_dom)

    def _add_labeled_combo(self, text: str, combo: QComboBox, stretch: int):
        label = QLabel(text)
        label.setProperty("tone", "muted")
        label.setBuddy(combo)
        combo.setAccessibleName(text)
        # 긴 창 제목이 도구 줄을 밀어내지 않도록 최소 글자 수만 확보한다.
        combo.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
        )
        combo.setMinimumContentsLength(5)
        combo.view().setTextElideMode(Qt.TextElideMode.ElideMiddle)
        self.browser_layout.addWidget(label)
        self.browser_layout.addWidget(combo, stretch)

    def _set_browser_controls_enabled(self, connected: bool):
        """연결된 브라우저가 있어야 의미가 있는 컨트롤을 함께 켜고 끈다."""
        for name in (
            "combo_windows",
            "btn_refresh_wins",
            "combo_frames",
            "btn_scan_frames",
            "btn_export_dom",
            "btn_back",
            "btn_forward",
            "btn_refresh_page",
        ):
            widget = getattr(self, name, None)
            if widget is not None:
                widget.setEnabled(connected)

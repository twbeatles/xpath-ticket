# -*- coding: utf-8 -*-
# pyright: reportAttributeAccessIssue=false, reportCallIssue=false, reportArgumentType=false
"""XPath Explorer mixin module (auto-split from legacy main file)."""

from PySide6.QtCore import QEvent, QSize
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QFormLayout,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMenu,
    QPlainTextEdit,
    QScrollArea,
    QStackedWidget,
    QTableWidget,
    QTabWidget,
    QTextEdit,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from xpath_explorer.core.constants import (
    CATEGORY_LABELS,
)
from xpath_explorer.ui.components.helpers import (
    make_button,
    make_icon_button,
    prepare_table,
    repolish,
)
from xpath_explorer.ui.widgets import EmptyStateWidget, NoWheelComboBox


class _ScrollPage(QScrollArea):
    """기본 글꼴에서는 가로 스크롤이 생기지 않도록 내용의 최소 폭을 요구한다."""

    # 큰 글꼴에서 창이 화면보다 커지지 않게 하는 상한. 넘치면 스크롤한다.
    MAX_REQUIRED_WIDTH = 470

    def minimumSizeHint(self) -> QSize:
        hint = super().minimumSizeHint()
        page = self.widget()
        if page is None:
            return hint
        bar = self.verticalScrollBar().sizeHint().width()
        needed = page.minimumSizeHint().width() + bar
        return QSize(min(needed, self.MAX_REQUIRED_WIDTH), hint.height())

    def eventFilter(self, watched, event):
        if event.type() == QEvent.Type.LayoutRequest:
            self.updateGeometry()
        return super().eventFilter(watched, event)


def _scroll_page(content: QWidget) -> QScrollArea:
    area = _ScrollPage()
    area.setWidgetResizable(True)
    area.setFrameShape(QFrame.Shape.NoFrame)
    area.setWidget(content)
    return area


class ExplorerUIEditorPanelMixin:
    def _create_editor_panel(self):
        """편집기 / 자동 탐색 탭."""
        layout = QVBoxLayout(self.right_panel)
        layout.setContentsMargins(0, 0, 0, 0)

        self.right_tabs = QTabWidget()
        self.right_tabs.setDocumentMode(True)
        self.right_tabs.addTab(self._create_editor_tab(), "편집기")
        self.right_tabs.addTab(self._create_scan_tab(), "자동 탐색")
        layout.addWidget(self.right_tabs)

    # ------------------------------------------------------------------
    # 편집기 탭: 요소 선택 -> 선택자 확인/검증 -> 항목 정보 -> 저장
    # ------------------------------------------------------------------
    def _create_editor_tab(self) -> QWidget:
        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(0, 8, 8, 8)
        content_layout.setSpacing(8)
        content_layout.addWidget(self._create_picker_section())
        content_layout.addWidget(self._create_selector_section())
        content_layout.addWidget(self._create_details_section())
        content_layout.addStretch()

        tab = QWidget()
        tab_layout = QVBoxLayout(tab)
        tab_layout.setContentsMargins(0, 0, 0, 0)
        tab_layout.setSpacing(0)
        self.editor_scroll = _scroll_page(content)
        tab_layout.addWidget(self.editor_scroll, 1)

        # 저장은 스크롤 위치와 관계없이 항상 보이게 한다.
        footer = QFrame()
        footer.setObjectName("footer")
        footer_layout = QHBoxLayout(footer)
        footer_layout.setContentsMargins(0, 8, 8, 0)
        footer_layout.addStretch()
        btn_clear = make_button("비우기", tooltip="편집기를 비우고 새 항목 작성")
        btn_clear.clicked.connect(self._add_new_item)
        footer_layout.addWidget(btn_clear)
        self.btn_save = make_button(
            "목록에 저장", "save", "primary", "편집한 내용을 목록에 저장 (Ctrl+Enter)"
        )
        self.btn_save.clicked.connect(self._save_item)
        footer_layout.addWidget(self.btn_save)
        tab_layout.addWidget(footer)
        return tab

    def _create_picker_section(self) -> QGroupBox:
        group = QGroupBox("요소 선택기")
        layout = QVBoxLayout(group)
        layout.setSpacing(8)

        btn_picker = make_button(
            "요소 선택 시작",
            "target",
            "picker",
            "브라우저에서 요소를 직접 클릭하여 XPath를 추출합니다.",
        )
        btn_picker.clicked.connect(self._start_picker)
        layout.addWidget(btn_picker)

        row = QHBoxLayout()
        self.chk_overlay = QCheckBox("클릭 방지 오버레이")
        self.chk_overlay.setToolTip(
            "체크 시 웹페이지의 버튼이 클릭되지 않고 선택만 됩니다. 해제하면 페이지 클릭이 그대로 전달됩니다."
        )
        self.chk_overlay.setChecked(True)
        row.addWidget(self.chk_overlay)
        row.addStretch()

        self.btn_picker_lock = make_button(
            "요소 고정", "pin", tooltip="브라우저에서 마우스를 올린 요소를 고정합니다."
        )
        self.btn_picker_lock.clicked.connect(self._force_lock_picker)
        self.btn_picker_unlock = make_button(
            "고정 해제",
            "unlock",
            tooltip="고정된 요소를 해제하고 선택 모드로 돌아갑니다.",
        )
        self.btn_picker_unlock.clicked.connect(self._force_unlock_picker)
        for button in (self.btn_picker_lock, self.btn_picker_unlock):
            button.setEnabled(False)
            row.addWidget(button)
        layout.addLayout(row)
        return group

    def _create_selector_section(self) -> QGroupBox:
        group = QGroupBox("선택자")
        layout = QVBoxLayout(group)
        layout.setSpacing(6)

        xpath_header = QHBoxLayout()
        lbl_xpath = QLabel("XPath")
        xpath_header.addWidget(lbl_xpath)
        xpath_header.addStretch()
        self.lbl_live_preview = QLabel("매칭 -")
        self.lbl_live_preview.setProperty("tone", "muted")
        self.lbl_live_preview.setToolTip("입력 중인 XPath와 일치하는 요소 수")
        xpath_header.addWidget(self.lbl_live_preview)
        layout.addLayout(xpath_header)

        xpath_row = QHBoxLayout()
        self.input_xpath = QPlainTextEdit()
        self.input_xpath.setObjectName("code")
        self.input_xpath.setAccessibleName("XPath")
        self.input_xpath.setTabChangesFocus(True)
        self.input_xpath.setPlaceholderText("//div[@id='example']")
        self.input_xpath.textChanged.connect(self._on_xpath_text_changed)
        lbl_xpath.setBuddy(self.input_xpath)
        xpath_row.addWidget(self.input_xpath, 1)

        xpath_buttons = QVBoxLayout()
        xpath_buttons.setSpacing(2)
        btn_copy_xpath = make_icon_button("copy", "XPath 복사")
        btn_copy_xpath.clicked.connect(self._copy_xpath)
        xpath_buttons.addWidget(btn_copy_xpath)
        self.btn_alternatives = make_icon_button("bulb", "XPath 대안 제안")
        self.btn_alternatives.clicked.connect(self._show_xpath_alternatives)
        xpath_buttons.addWidget(self.btn_alternatives)
        xpath_buttons.addStretch()
        xpath_row.addLayout(xpath_buttons)
        layout.addLayout(xpath_row)

        lbl_css = QLabel("CSS 선택자")
        layout.addWidget(lbl_css)
        css_row = QHBoxLayout()
        self.input_css = QLineEdit()
        self.input_css.setPlaceholderText("#example .cls")
        self.input_css.setAccessibleName("CSS 선택자")
        lbl_css.setBuddy(self.input_css)
        css_row.addWidget(self.input_css, 1)
        btn_copy_css = make_icon_button("copy", "CSS 선택자 복사")
        btn_copy_css.clicked.connect(self._copy_css)
        css_row.addWidget(btn_copy_css)
        layout.addLayout(css_row)

        action_row = QHBoxLayout()
        self.btn_test = make_button(
            "검증",
            "check",
            tooltip="현재 입력된 XPath가 브라우저에서 올바르게 동작하는지 확인합니다. (Ctrl+T)",
        )
        self.btn_test.clicked.connect(self._test_xpath)
        self.btn_highlight = make_button(
            "하이라이트", tooltip="브라우저에서 요소의 테두리를 강조합니다."
        )
        self.btn_highlight.clicked.connect(self._highlight_xpath)
        self.btn_click = make_button(
            "클릭 테스트",
            tooltip="실제 브라우저에서 요소를 클릭합니다. 실행 전에 한 번 더 확인합니다.",
        )
        self.btn_click.clicked.connect(self._click_test_xpath)
        for button in (self.btn_test, self.btn_highlight, self.btn_click):
            action_row.addWidget(button)
        action_row.addStretch()
        layout.addLayout(action_row)

        lbl_result = QLabel("검증 결과")
        layout.addWidget(lbl_result)
        self.txt_result = QTextEdit()
        self.txt_result.setObjectName("code")
        self.txt_result.setReadOnly(True)
        self.txt_result.setTabChangesFocus(True)
        self.txt_result.setAccessibleName("검증 결과")
        self.txt_result.setPlaceholderText(
            "검증하면 태그, 텍스트, 창, 프레임이 표시됩니다."
        )
        lbl_result.setBuddy(self.txt_result)
        layout.addWidget(self.txt_result)
        return group

    def _create_details_section(self) -> QGroupBox:
        group = QGroupBox("항목 정보")
        form = QFormLayout(group)
        form.setSpacing(8)
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.ExpandingFieldsGrow)

        self.input_name = QLineEdit()
        self.input_name.setPlaceholderText("예: 로그인_버튼")
        form.addRow("이름", self.input_name)

        self.input_category = NoWheelComboBox()
        self.input_category.setEditable(True)
        for value, label in CATEGORY_LABELS.items():
            self.input_category.addItem(label, value)
        form.addRow("카테고리", self.input_category)

        self.input_desc = QLineEdit()
        self.input_desc.setPlaceholderText("예: 메인 화면 상단 로그인 버튼")
        form.addRow("설명", self.input_desc)

        self.input_tags = QLineEdit()
        self.input_tags.setPlaceholderText("쉼표로 구분 (예: 중요, 로그인)")
        form.addRow("태그", self.input_tags)
        return group

    # ------------------------------------------------------------------
    # 자동 탐색 탭 (Playwright)
    # ------------------------------------------------------------------
    def _create_scan_tab(self) -> QWidget:
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(0, 8, 8, 8)
        layout.setSpacing(8)

        group_browser = QGroupBox("Playwright 브라우저")
        browser_row = QHBoxLayout(group_browser)
        self.lbl_pw_status = QLabel("● 미연결")
        self.lbl_pw_status.setProperty("tone", "muted")
        browser_row.addWidget(self.lbl_pw_status)
        browser_row.addStretch()
        self.btn_pw_toggle = make_button("Playwright 시작")
        self.btn_pw_toggle.clicked.connect(self._toggle_playwright)
        browser_row.addWidget(self.btn_pw_toggle)
        layout.addWidget(group_browser)

        group_scan = QGroupBox("페이지 스캔")
        scan_layout = QVBoxLayout(group_scan)
        scan_layout.setSpacing(8)
        form = QFormLayout()
        form.setSpacing(8)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.ExpandingFieldsGrow)
        self.combo_scan_type = NoWheelComboBox()
        for label, value in (
            ("상호작용 요소", "interactive"),
            ("버튼", "button"),
            ("입력 필드", "input"),
            ("링크", "link"),
            ("폼", "form"),
        ):
            self.combo_scan_type.addItem(label, value)
        form.addRow("스캔 타입", self.combo_scan_type)
        self.combo_scan_scope = NoWheelComboBox()
        for label, value in (
            ("현재 프레임", "current_frame"),
            ("현재 창 전체 프레임", "current_window_frames"),
            ("모든 팝업/프레임", "all_pages_frames"),
        ):
            self.combo_scan_scope.addItem(label, value)
        form.addRow("스캔 범위", self.combo_scan_scope)
        scan_layout.addLayout(form)

        scan_row = QHBoxLayout()
        self.btn_scan_export_dom = QToolButton()
        self.btn_scan_export_dom.setText("DOM 추출 (.htm)")
        self.btn_scan_export_dom.setObjectName("menu_button")
        self.btn_scan_export_dom.setToolTip("DOM 저장 범위 선택")
        self.btn_scan_export_dom.setPopupMode(
            QToolButton.ToolButtonPopupMode.InstantPopup
        )
        self.btn_scan_export_dom.setMenu(self._create_playwright_dom_menu())
        scan_row.addWidget(self.btn_scan_export_dom)
        scan_row.addStretch()
        self.btn_scan = make_button("페이지 스캔", "search", "primary")
        self.btn_scan.clicked.connect(self._scan_page_elements)
        scan_row.addWidget(self.btn_scan)
        scan_layout.addLayout(scan_row)
        layout.addWidget(group_scan)

        layout.addWidget(self._create_scan_results_section(), 1)
        self._set_scan_controls_enabled(False)
        return _scroll_page(content)

    def _create_playwright_dom_menu(self) -> QMenu:
        menu = QMenu(self.btn_scan_export_dom)
        menu.addAction(
            "전체 DOM 저장",
            lambda: self._export_dom_playwright_htm(scope="all", include_frames=True),
        )
        menu.addAction(
            "현재 창 DOM 저장",
            lambda: self._export_dom_playwright_htm(
                scope="current", include_frames=False
            ),
        )
        menu.addAction(
            "현재 창 + iframe DOM 저장",
            lambda: self._export_dom_playwright_htm(
                scope="current", include_frames=True
            ),
        )
        menu.addAction(
            "분석용 번들 저장 (.zip)",
            lambda: self._export_dom_bundle_playwright(
                scope="all", include_frames=True
            ),
        )
        return menu

    def _create_scan_results_section(self) -> QGroupBox:
        group = QGroupBox("스캔 결과")
        layout = QVBoxLayout(group)

        self.table_scan_results = QTableWidget()
        self.table_scan_results.setAccessibleName("스캔 결과")
        self.table_scan_results.setColumnCount(6)
        self.table_scan_results.setHorizontalHeaderLabels(
            ["XPath", "태그", "텍스트", "프레임", "창", ""]
        )
        prepare_table(self.table_scan_results)
        self.table_scan_results.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )
        scan_hh = self.table_scan_results.horizontalHeader()
        if scan_hh is not None:
            scan_hh.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
            scan_hh.setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
            scan_hh.setMinimumSectionSize(48)
        for column, width in ((1, 56), (2, 100), (3, 72), (4, 80)):
            self.table_scan_results.setColumnWidth(column, width)

        self.scan_empty_state = EmptyStateWidget(
            "아직 스캔한 요소가 없습니다",
            "Playwright를 시작하고 대상 페이지를 연 뒤 '페이지 스캔'을 누르세요.",
        )
        self.scan_stack = QStackedWidget()
        self.scan_stack.setMinimumHeight(220)
        self.scan_stack.addWidget(self.scan_empty_state)
        self.scan_stack.addWidget(self.table_scan_results)
        layout.addWidget(self.scan_stack, 1)

        footer = QHBoxLayout()
        self.lbl_scan_summary = QLabel("스캔된 요소: 0개")
        self.lbl_scan_summary.setObjectName("info_label")
        footer.addWidget(self.lbl_scan_summary)
        footer.addStretch()
        self.btn_copy_all_xpaths = make_button(
            "스캔 XPath 모두 복사",
            "copy",
            tooltip="스캔된 전체 XPath를 줄바꿈으로 이어 클립보드에 복사합니다.",
        )
        self.btn_copy_all_xpaths.setEnabled(False)
        self.btn_copy_all_xpaths.clicked.connect(self._copy_all_scanned_xpaths)
        footer.addWidget(self.btn_copy_all_xpaths)
        layout.addLayout(footer)
        return group

    def _set_scan_controls_enabled(self, connected: bool):
        for name in ("btn_scan", "btn_scan_export_dom"):
            widget = getattr(self, name, None)
            if widget is not None:
                widget.setEnabled(connected)
        toggle = getattr(self, "btn_pw_toggle", None)
        if toggle is not None and hasattr(toggle, "setObjectName"):
            # 연결 전에는 시작, 연결 후에는 스캔이 주 동작이다.
            toggle.setObjectName("" if connected else "primary")
            repolish(toggle)

    def _show_scan_results(self, count: int):
        """스캔 결과 유무에 맞춰 표와 안내 화면을 전환한다."""
        self.btn_copy_all_xpaths.setEnabled(count > 0)
        if count > 0:
            self.scan_stack.setCurrentIndex(1)
            return
        self.scan_empty_state.set_content(
            "일치하는 요소가 없습니다",
            "스캔 타입이나 범위를 넓히거나, 페이지 로딩이 끝난 뒤 다시 스캔하세요.",
        )
        self.scan_stack.setCurrentIndex(0)

    def _fit_editor_to_font(self):
        """글꼴 크기에 맞춰 여러 줄 입력창의 높이를 정한다."""
        self.input_xpath.ensurePolished()
        line = self.input_xpath.fontMetrics().lineSpacing()
        self.input_xpath.setFixedHeight(line * 3 + 18)
        self.txt_result.setFixedHeight(line * 5 + 18)

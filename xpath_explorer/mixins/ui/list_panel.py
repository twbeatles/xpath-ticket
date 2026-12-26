# -*- coding: utf-8 -*-
# pyright: reportAttributeAccessIssue=false, reportCallIssue=false, reportArgumentType=false
"""XPath Explorer mixin module (auto-split from legacy main file)."""

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QStackedWidget,
    QTableView,
    QVBoxLayout,
)

from xpath_explorer.ui.components.helpers import make_button, prepare_table
from xpath_explorer.ui.components.tables import CenteredIconDelegate
from xpath_explorer.ui.table_model import XPathItemTableModel as Model
from xpath_explorer.ui.widgets import (
    EmptyStateWidget,
    ModernSearchInput,
    NoWheelComboBox,
)


class ExplorerUIListPanelMixin:
    def _create_list_panel(self):
        """XPath 목록 패널."""
        layout = QVBoxLayout(self.left_panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        header_layout = QHBoxLayout()
        title = QLabel("XPath 목록")
        title.setObjectName("title")
        header_layout.addWidget(title)
        header_layout.addStretch()
        btn_add = make_button(
            "새 항목", "plus", tooltip="편집기를 비우고 새 항목 작성 (Ctrl+Shift+N)"
        )
        btn_add.clicked.connect(self._add_new_item)
        header_layout.addWidget(btn_add)
        layout.addLayout(header_layout)

        self.input_search = ModernSearchInput("이름, 설명, XPath, 태그 검색")
        self.input_search.setToolTip("목록 검색 (Ctrl+F)")
        self.input_search.textChanged.connect(self._on_search_text_changed)
        layout.addWidget(self.input_search)

        filter_layout = QHBoxLayout()
        filter_layout.setSpacing(8)
        self.combo_filter = NoWheelComboBox()
        self.combo_filter.addItem("전체", "")
        self.combo_filter.currentIndexChanged.connect(
            lambda _=None: self._refresh_table()
        )
        self.combo_tag_filter = NoWheelComboBox()
        self.combo_tag_filter.addItem("모든 태그")
        self.combo_tag_filter.currentTextChanged.connect(self._on_tag_filter_changed)
        for text, combo in (
            ("카테고리", self.combo_filter),
            ("태그", self.combo_tag_filter),
        ):
            label = QLabel(text)
            label.setProperty("tone", "muted")
            label.setBuddy(combo)
            combo.setAccessibleName(f"{text} 필터")
            combo.setMinimumContentsLength(6)
            filter_layout.addWidget(label)
            filter_layout.addWidget(combo, 1)

        self.chk_favorites_only = QCheckBox("즐겨찾기만")
        self.chk_favorites_only.stateChanged.connect(self._on_favorites_filter_changed)
        filter_layout.addWidget(self.chk_favorites_only)
        layout.addLayout(filter_layout)

        self.table = QTableView()
        self.table.setAccessibleName("XPath 목록")
        self.table.setModel(self.table_proxy)
        prepare_table(self.table)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setSortingEnabled(False)

        self._table_icon_delegate = CenteredIconDelegate(self.table)
        for column in (Model.COLUMN_FAVORITE, Model.COLUMN_STATUS, Model.COLUMN_DELETE):
            self.table.setItemDelegateForColumn(column, self._table_icon_delegate)
        table_hh = self.table.horizontalHeader()
        if table_hh is not None:
            table_hh.setMinimumSectionSize(32)
            table_hh.setSectionResizeMode(
                Model.COLUMN_DESCRIPTION, QHeaderView.ResizeMode.Stretch
            )

        self.table.clicked.connect(self._on_table_clicked)
        table_sm = self.table.selectionModel()
        if table_sm is not None:
            table_sm.currentRowChanged.connect(self._on_item_selected)

        self.table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._show_context_menu)

        # 입력창에서 글자를 지울 때 항목이 삭제되지 않도록 목록 포커스로 제한한다.
        delete_shortcut = QShortcut(QKeySequence(Qt.Key.Key_Delete), self.table)
        delete_shortcut.setContext(Qt.ShortcutContext.WidgetShortcut)
        delete_shortcut.activated.connect(self._delete_selected)

        self.list_empty_state = EmptyStateWidget()
        self.list_empty_state.btn_action.clicked.connect(self._on_empty_state_action)
        self.list_stack = QStackedWidget()
        self.list_stack.addWidget(self.table)
        self.list_stack.addWidget(self.list_empty_state)
        layout.addWidget(self.list_stack, 1)

        self.lbl_summary = QLabel("총 0개")
        self.lbl_summary.setObjectName("info_label")
        layout.addWidget(self.lbl_summary)
        self._fit_table_to_font()

    def _fit_table_to_font(self):
        """글꼴 크기에 맞춰 목록의 행 높이와 열 너비를 정한다."""
        self.table.ensurePolished()
        metrics = self.table.fontMetrics()
        table_vh = self.table.verticalHeader()
        if table_vh is not None:
            table_vh.setDefaultSectionSize(metrics.height() + 12)
        for column, sample in (
            (Model.COLUMN_NAME, "login_mail_start_a"),
            (Model.COLUMN_CATEGORY, "카테고리"),
            (Model.COLUMN_SUCCESS_RATE, "성공률00"),
        ):
            self.table.setColumnWidth(column, metrics.horizontalAdvance(sample) + 16)
        for column in (Model.COLUMN_FAVORITE, Model.COLUMN_STATUS, Model.COLUMN_DELETE):
            self.table.setColumnWidth(column, 34)

    def _update_list_empty_state(self, shown_count: int):
        """목록이 비었을 때 이유와 다음 행동을 안내한다."""
        stack = getattr(self, "list_stack", None)
        if stack is None:
            return
        if shown_count > 0:
            stack.setCurrentIndex(0)
            return
        if self.config.items:
            self.list_empty_state.set_content(
                "조건에 맞는 항목이 없습니다",
                "검색어나 필터를 바꿔 보세요.",
                "필터 초기화",
            )
        else:
            self.list_empty_state.set_content(
                "저장된 XPath가 없습니다",
                "프리셋을 불러오거나, 오른쪽 편집기에서 요소를 선택해 저장하세요.",
                "새 항목 작성",
            )
        stack.setCurrentIndex(1)

    def _on_empty_state_action(self):
        if self.config.items:
            self._reset_filters()
        else:
            self._add_new_item()

    def _reset_filters(self):
        self.input_search.clear()
        self._search_timer.stop()
        self.combo_filter.setCurrentIndex(0)
        self.combo_tag_filter.setCurrentIndex(0)
        self.chk_favorites_only.setChecked(False)
        self._refresh_table()

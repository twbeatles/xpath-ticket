# -*- coding: utf-8 -*-
# pyright: reportAttributeAccessIssue=false, reportCallIssue=false, reportArgumentType=false
"""XPath Explorer mixin module (auto-split from legacy main file)."""

from typing import Optional

from xpath_explorer.core.config import XPathItem
from xpath_explorer.core.constants import (
    APP_TITLE,
    category_to_label,
    category_to_value,
)
from xpath_explorer.qt_compat import (
    QAction,
    QApplication,
    QMenu,
    QMessageBox,
)
from xpath_explorer.ui.components.helpers import show_result
from xpath_explorer.ui.theme import tokens
from xpath_explorer.ui.theme.icons import icon


class ExplorerDataEditorMixin:
    def _on_table_clicked(self, index):
        """테이블 클릭 핸들러 (즐겨찾기 토글/삭제)."""
        if not index or not index.isValid():
            return

        item = self.table_proxy.get_item(index.row())
        if not item:
            return

        column = index.column()
        if column == 0:
            self._toggle_favorite(item)
        elif column == 6:
            self._delete_item(item.name)

    def _toggle_favorite(self, item: XPathItem):
        item.is_favorite = not item.is_favorite
        self.table_model.notify_item_changed(item.name)
        self.table_proxy.invalidateFilter()
        self._update_table_summary(self._get_displayed_items())
        status = "추가" if item.is_favorite else "해제"
        self._show_toast(f"'{item.name}' 즐겨찾기 {status}", "success", 1500)

    def _get_current_table_item(self) -> Optional[XPathItem]:
        """현재 선택된 목록 항목 반환."""
        selection_model = self.table.selectionModel()
        if selection_model is None:
            return None
        index = selection_model.currentIndex()
        if not index.isValid():
            return None
        return self.table_proxy.get_item(index.row())

    def _draft_key_for_current(self) -> str:
        """현재 편집 중인 항목의 임시보관 키."""
        return str(getattr(self, "_editing_original_name", "") or "")

    def _capture_editor_state(self) -> dict:
        """현재 에디터 입력값을 딕셔너리로 복사한다."""
        category_combo = getattr(self, "input_category", None)
        category_value = ""
        category_text = ""
        if category_combo is not None:
            try:
                raw_value = category_combo.currentData()
                if isinstance(raw_value, str) and raw_value:
                    category_value = raw_value
            except Exception:
                category_value = ""
            try:
                category_text = str(category_combo.currentText() or "")
            except Exception:
                category_text = ""
        input_tags = getattr(self, "input_tags", None)
        return {
            "name": self.input_name.text() if hasattr(self, "input_name") else "",
            "category_value": category_value,
            "category_text": category_text,
            "description": self.input_desc.text() if hasattr(self, "input_desc") else "",
            "xpath": self.input_xpath.toPlainText() if hasattr(self, "input_xpath") else "",
            "css": self.input_css.text() if hasattr(self, "input_css") else "",
            "tags": input_tags.text() if input_tags is not None else "",
        }

    def _loaded_state_for_item(self, item: XPathItem) -> dict:
        """저장된 항목의 에디터 표시값을 딕셔너리로 만든다."""
        return {
            "name": item.name or "",
            "category_value": item.category or "",
            "category_text": "",
            "description": item.description or "",
            "xpath": item.xpath or "",
            "css": item.css_selector or "",
            "tags": ", ".join(item.tags or []),
        }

    def _is_editor_dirty(self) -> bool:
        """로드된 값과 다르면 True. 목록을 훑을 때 매번 묻지 않기 위한 판단용."""
        if not all(
            hasattr(self, attr)
            for attr in ("input_name", "input_category", "input_desc", "input_xpath", "input_css", "input_tags")
        ):
            return False
        current = self._capture_editor_state()
        original_name = str(getattr(self, "_editing_original_name", "") or "").strip()
        if not original_name:
            return any(
                [
                    current["name"].strip(),
                    current["xpath"].strip(),
                    current["description"].strip(),
                    current["css"].strip(),
                    current["tags"].strip(),
                ]
            )
        config = getattr(self, "config", None)
        get_item_fn = getattr(config, "get_item", None)
        loaded_item = get_item_fn(original_name) if callable(get_item_fn) else None
        if loaded_item is None:
            return any(
                [
                    current["name"].strip(),
                    current["xpath"].strip(),
                    current["description"].strip(),
                    current["css"].strip(),
                    current["tags"].strip(),
                ]
            )
        loaded = self._loaded_state_for_item(loaded_item)
        if (
            current["name"] != loaded["name"]
            or current["description"] != loaded["description"]
            or current["xpath"] != loaded["xpath"]
            or current["css"] != loaded["css"]
            or current["tags"] != loaded["tags"]
        ):
            return True
        if current["category_value"] and current["category_value"] != loaded["category_value"]:
            return True
        return False

    def _stash_editor_draft(self) -> bool:
        """저장되지 않은 입력을 항목별 임시보관에 남긴다. 보관하면 True."""
        drafts = getattr(self, "_editor_drafts", None)
        if drafts is None:
            self._editor_drafts = {}
            drafts = self._editor_drafts
        if not self._is_editor_dirty():
            return False
        key = self._draft_key_for_current() or "__new__"
        drafts[key] = self._capture_editor_state()
        self._show_toast("저장하지 않은 입력은 임시 보관됩니다.", "info", 2000)
        return True

    def _restore_editor_draft(self, key: str) -> bool:
        """해당 항목의 임시보관 입력을 에디터에 되돌린다. 복원하면 True."""
        drafts = getattr(self, "_editor_drafts", None) or {}
        draft = drafts.get(key)
        if not isinstance(draft, dict) or not draft:
            return False
        self.input_name.setText(str(draft.get("name", "") or ""))
        category_value = str(draft.get("category_value", "") or "")
        category_text = str(draft.get("category_text", "") or "")
        if category_value:
            index = self.input_category.findData(category_value)
            if index >= 0:
                self.input_category.setCurrentIndex(index)
            elif category_text:
                self.input_category.setCurrentText(category_text)
        elif category_text:
            self.input_category.setCurrentText(category_text)
        self.input_desc.setText(str(draft.get("description", "") or ""))
        self.input_xpath.setPlainText(str(draft.get("xpath", "") or ""))
        self.input_css.setText(str(draft.get("css", "") or ""))
        self.input_tags.setText(str(draft.get("tags", "") or ""))
        self._show_toast("임시 보관된 입력을 되돌렸습니다.", "info", 2000)
        return True

    def _discard_editor_draft(self, key: str) -> None:
        drafts = getattr(self, "_editor_drafts", None)
        if isinstance(drafts, dict):
            drafts.pop(key, None)
            if key != "__new__":
                drafts.pop("__new__", None)

    def _clear_editor_drafts(self) -> None:
        if isinstance(getattr(self, "_editor_drafts", None), dict):
            self._editor_drafts.clear()

    def _on_item_selected(self, *_args):
        """테이블 항목 선택 시 에디터로 로드. 미저장 입력은 임시 보관한다."""
        current_key = self._draft_key_for_current()
        if current_key or self._is_editor_dirty():
            self._stash_editor_draft()
        item = self._get_current_table_item()
        if item:
            self._load_to_editor(item)
            self._restore_editor_draft(item.name)

    def _load_to_editor(self, item: XPathItem):
        self._editing_original_name = item.name
        self._editing_source_engine = ""
        self._editing_source_frame = ""
        self._editing_source_window = ""
        self._editing_source_window_title = ""
        self._editing_source_window_url = ""
        self.input_name.setText(item.name)
        category_index = self.input_category.findData(item.category)
        if category_index >= 0:
            self.input_category.setCurrentIndex(category_index)
        else:
            self.input_category.setCurrentText(category_to_label(item.category))
        self.input_desc.setText(item.description)
        self.input_xpath.setPlainText(item.xpath)
        self.input_css.setText(item.css_selector)
        self.input_tags.setText(", ".join(item.tags))

        if item.is_verified:
            state, tone = "성공", "success"
        elif item.test_count > 0:
            state, tone = "실패", "error"
        else:
            state, tone = "아직 검증하지 않음", "default"
        meta = f"최근 검증: {state}\n"
        if item.element_tag:
            meta += f"태그: {item.element_tag}\n"
        if item.found_window_title:
            meta += f"창: {item.found_window_title}\n"
        elif item.found_window_url:
            meta += f"창 URL: {item.found_window_url}\n"
        elif item.found_window:
            meta += f"창 핸들: {item.found_window}\n"
        if item.found_frame:
            meta += f"프레임: {item.found_frame}\n"
        if item.source_engine == "playwright":
            meta += (
                "출처: Playwright 스캔 (Selenium 검증 시 창 제목/URL 기준으로 재탐색)\n"
            )
        if item.test_count > 0:
            meta += f"테스트: {item.test_count}회 (성공률: {item.success_rate:.0f}%)\n"
        if item.last_tested:
            meta += f"최근 테스트: {item.last_tested[:10]}\n"

        show_result(self.txt_result, meta, tone)

    def _add_new_item(self):
        """새 항목 추가 모드"""
        self._stash_editor_draft()
        self._clear_editor()
        self.table.clearSelection()
        # 같은 행을 다시 눌러도 편집기로 불러오도록 현재 행도 해제한다.
        selection_model = self.table.selectionModel()
        if selection_model is not None:
            selection_model.clearCurrentIndex()
        self.right_tabs.setCurrentIndex(0)
        self.input_xpath.setFocus()

    def _clear_editor(self):
        self._editing_original_name = ""
        self._editing_source_engine = ""
        self._editing_source_frame = ""
        self._editing_source_window = ""
        self._editing_source_window_title = ""
        self._editing_source_window_url = ""
        self.input_name.clear()
        self.input_desc.clear()
        self.input_xpath.clear()
        self.input_css.clear()
        show_result(self.txt_result, "")
        self.input_tags.clear()
        default_category = self.input_category.findData("common")
        if default_category >= 0:
            self.input_category.setCurrentIndex(default_category)
        else:
            self.input_category.setCurrentText("공통")

    def _save_item(self):
        """항목 저장 - 이름 변경 충돌 방지 + 메타데이터 보존."""
        name = self.input_name.text().strip()
        xpath = self.input_xpath.toPlainText().strip()

        if not name or not xpath:
            missing = self.input_xpath if not xpath else self.input_name
            self._show_toast(
                "XPath를 입력하세요." if not xpath else "이름을 입력하세요.", "warning"
            )
            if hasattr(missing, "setFocus"):
                missing.setFocus()
            return

        original_name = str(getattr(self, "_editing_original_name", "") or "").strip()
        original_item = self.config.get_item(original_name) if original_name else None
        existing = self.config.get_item(name)

        if original_name and original_name != name and existing is not None:
            self._show_toast(f"'{name}' 이름은 이미 사용 중입니다.", "warning")
            return

        source_item = original_item if original_item is not None else existing
        action = "add"
        action_desc = f"{name} 항목 추가"
        action_name = name
        if original_name and original_name != name and original_item is not None:
            action = "rename"
            action_name = f"{original_name}->{name}"
            action_desc = f"{original_name} -> {name} 이름 변경"
        elif source_item is not None:
            action = "update"
            action_desc = f"{name} 항목 수정"

        self.history_manager.push_state(
            self.config.items, action, action_name, action_desc
        )

        tags_text = self.input_tags.text().strip()
        tags = [t.strip() for t in tags_text.split(",") if t.strip()]

        category_value = self.input_category.currentData()
        if not isinstance(category_value, str) or not category_value:
            category_value = category_to_value(
                self.input_category.currentText().strip()
            )

        item = XPathItem(
            name=name,
            xpath=xpath,
            category=category_value,
            description=self.input_desc.text(),
            css_selector=self.input_css.text().strip(),
            tags=tags,
        )

        if source_item:
            item.is_favorite = source_item.is_favorite
            item.test_count = source_item.test_count
            item.success_count = source_item.success_count
            item.last_tested = source_item.last_tested
            item.sort_order = source_item.sort_order
            item.is_verified = source_item.is_verified
            item.element_tag = source_item.element_tag
            item.element_text = source_item.element_text
            item.found_window = source_item.found_window
            item.found_window_title = source_item.found_window_title
            item.found_window_url = source_item.found_window_url
            item.found_frame = source_item.found_frame
            item.alternatives = list(source_item.alternatives or [])
            item.element_attributes = dict(source_item.element_attributes or {})
            item.screenshot_path = source_item.screenshot_path
            item.ai_generated = source_item.ai_generated
            item.source_engine = source_item.source_engine

        source_engine = str(getattr(self, "_editing_source_engine", "") or "")
        if source_engine == "playwright":
            item.source_engine = "playwright"
            item.found_window = str(
                getattr(self, "_editing_source_window", "") or item.found_window or ""
            )
            item.found_window_title = str(
                getattr(self, "_editing_source_window_title", "")
                or item.found_window_title
                or ""
            )
            item.found_window_url = str(
                getattr(self, "_editing_source_window_url", "")
                or item.found_window_url
                or ""
            )
            item.found_frame = str(
                getattr(self, "_editing_source_frame", "") or item.found_frame or ""
            )
        else:
            current_window = None
            browser = getattr(self, "browser", None)
            browser_alive = False
            if browser is not None:
                try:
                    is_alive = getattr(browser, "is_alive", None)
                    browser_alive = bool(is_alive()) if callable(is_alive) else True
                except Exception:
                    browser_alive = False
            if (
                browser_alive
                and browser is not None
                and hasattr(browser, "get_current_window_metadata")
            ):
                try:
                    current_window = browser.get_current_window_metadata()
                except Exception:
                    current_window = None
            elif source_engine == "playwright":
                current_window = None

            if isinstance(current_window, dict):
                item.found_window = str(
                    current_window.get("handle", "") or item.found_window or ""
                )
                item.found_window_title = str(
                    current_window.get("title", "") or item.found_window_title or ""
                )
                item.found_window_url = str(
                    current_window.get("url", "") or item.found_window_url or ""
                )

            if browser_alive and browser is not None:
                current_frame_path = str(
                    getattr(browser, "current_frame_path", "") or ""
                )
                if current_frame_path:
                    item.found_frame = current_frame_path

        if original_name and original_name != name and original_item is not None:
            self.config.remove_item(original_name)

        self.config.add_or_update(item)
        self._table_data_dirty = True
        self._filter_options_dirty = True
        self._refresh_table(refresh_filters=True)
        self._update_undo_redo_actions()
        self.history_manager.sync_current_state(self.config.items)
        self._editing_original_name = name
        self._discard_editor_draft(original_name)
        self._discard_editor_draft(name)
        self._autosave_snapshot()
        self._show_toast(f"'{name}' 저장 완료", "success")

    def _delete_item(self, name):
        """항목 삭제 - v4.0: 히스토리 기록"""
        if (
            QMessageBox.question(
                self,
                "삭제",
                f"'{name}' 항목을 삭제할까요?\n실행 취소(Ctrl+Z)로 되돌릴 수 있습니다.",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            == QMessageBox.StandardButton.Yes
        ):
            # v4.0: 삭제 전 히스토리 저장
            self.history_manager.push_state(
                self.config.items, "delete", name, f"{name} 항목 삭제"
            )
            self.config.remove_item(name)
            self._discard_editor_draft(name)
            self._table_data_dirty = True
            self._filter_options_dirty = True
            self._refresh_table(refresh_filters=True)
            self._clear_editor()
            self._update_undo_redo_actions()  # v4.0
            # 히스토리 현재 상태 동기화 (변경 후)
            self.history_manager.sync_current_state(self.config.items)
            self._autosave_snapshot()

    def _show_toast(self, message, toast_type="info", duration=3000):
        toast = getattr(self, "toast", None)
        if toast is None:
            return
        try:
            toast.show_toast(message, toast_type, duration)
        except RuntimeError:
            # QWidget teardown race: ignore toast update after destruction.
            return

    def _copy_xpath(self):
        xpath = self.input_xpath.toPlainText().strip()
        if xpath:
            clipboard = QApplication.clipboard()
            if clipboard is not None:
                clipboard.setText(xpath)
            self._show_toast("XPath 복사됨", "success", 1500)
        else:
            self._show_toast("복사할 XPath가 없습니다.", "warning")

    def _copy_css(self):
        css = self.input_css.text().strip()
        if css:
            clipboard = QApplication.clipboard()
            if clipboard is not None:
                clipboard.setText(css)
            self._show_toast("CSS 복사됨", "success", 1500)
        else:
            self._show_toast("복사할 CSS 선택자가 없습니다.", "warning")

    def _show_context_menu(self, pos):
        index = self.table.indexAt(pos)
        if not index.isValid():
            return
        self.table.selectRow(index.row())
        item = self._get_current_table_item()
        if item is None:
            return

        menu = QMenu(self)

        copy_action = QAction(icon("copy"), "XPath 복사", menu)
        copy_action.triggered.connect(lambda: self._copy_from_table_context(0))
        menu.addAction(copy_action)

        favorite_action = QAction(
            icon("star"),
            "즐겨찾기 해제" if item.is_favorite else "즐겨찾기 추가",
            menu,
        )
        favorite_action.triggered.connect(lambda: self._toggle_favorite(item))
        menu.addAction(favorite_action)

        menu.addSeparator()
        delete_action = QAction(icon("trash", tokens.ERROR), "삭제\tDel", menu)
        delete_action.triggered.connect(self._delete_selected)
        menu.addAction(delete_action)

        viewport = self.table.viewport()
        if viewport is not None:
            menu.exec(viewport.mapToGlobal(pos))

    def _copy_from_table_context(self, type_idx):
        _ = type_idx
        item = self._get_current_table_item()
        if item:
            clipboard = QApplication.clipboard()
            if clipboard is not None:
                clipboard.setText(item.xpath)
            self._show_toast("복사되었습니다.", "success")

    def _delete_selected(self):
        item = self._get_current_table_item()
        if item:
            self._delete_item(item.name)

    def _show_shortcuts(self):
        shortcuts = [
            ("Ctrl+N", "새 설정 (목록 초기화)"),
            ("Ctrl+O", "설정 열기"),
            ("Ctrl+S", "설정 저장"),
            ("Ctrl+Shift+N", "새 항목 작성"),
            ("Ctrl+Enter", "편집한 항목을 목록에 저장"),
            ("Delete", "선택한 항목 삭제 (목록)"),
            ("Ctrl+Z / Ctrl+Y", "실행 취소 / 다시 실행"),
            ("Ctrl+F", "목록 검색"),
            ("Ctrl+L", "주소 입력"),
            ("Ctrl+T", "현재 XPath 테스트"),
            ("F5", "전체 유효성 검사"),
            ("Esc", "진행 중인 검증/배치 취소"),
            ("Ctrl+H", "XPath 히스토리"),
            ("Ctrl++ / Ctrl+- / Ctrl+0", "글꼴 크게 / 작게 / 초기화"),
        ]
        rows = "".join(
            f"<tr><td style='padding:3px 24px 3px 0'><b>{key}</b></td>"
            f"<td style='padding:3px 0'>{label}</td></tr>"
            for key, label in shortcuts
        )
        QMessageBox.information(self, "단축키 목록", f"<table>{rows}</table>")

    def _show_about(self):
        QMessageBox.about(
            self,
            "정보",
            f"{APP_TITLE}\n\n티켓 예매 사이트 자동화를 위한 XPath 도구입니다.",
        )

# pyright: reportAttributeAccessIssue=false, reportCallIssue=false, reportArgumentType=false, reportRedeclaration=false
# -*- coding: utf-8 -*-
"""XPath Explorer mixin module (auto-split from legacy main file)."""

from typing import Any, Dict, cast

from PySide6.QtWidgets import QMessageBox

from xpath_explorer.ui.components.helpers import show_result
from xpath_explorer.workers.background import (
    ValidateWorker,
)


class ExplorerBrowserValidationMixin:
    def _test_xpath(self):
        """XPath 단일 테스트"""
        xpath = self.input_xpath.toPlainText().strip()
        if not xpath:
            self._notify_xpath_required()
            return

        engine_browser, engine_name = self._active_validation_browser()
        if (
            engine_browser is None
            or not getattr(engine_browser, "is_alive", lambda: False)()
        ):
            if engine_name == "playwright":
                self._show_toast(
                    "Playwright 브라우저가 연결되어 있지 않습니다.", "error"
                )
            else:
                self._show_toast("브라우저가 연결되지 않았습니다.", "error")
            return

        self._show_toast("XPath 검색 중...", "info")
        if engine_name != "playwright" and not self._ensure_window_context_for_action():
            error_msg = str(
                getattr(self.browser, "last_error", "") or "대상 창을 찾을 수 없습니다."
            )
            show_result(self.txt_result, f"검증 실패\n{error_msg}", "error")
            self._show_toast(error_msg, "error")
            return

        original_frame = getattr(engine_browser, "current_frame_path", "") or ""

        target_frame = self._resolve_active_frame_path()

        try:
            if engine_name == "playwright":
                if target_frame:
                    switch = getattr(engine_browser, "switch_to_frame", None)
                    if callable(switch):
                        switch(target_frame)
                result = cast(Dict[str, Any], engine_browser.validate_xpath(xpath))
            else:
                result = self._validate_xpath_for_ui(xpath, target_frame)
            success = bool(result.get("found"))
            name = self.input_name.text().strip()
            self._record_validation_outcome(name, xpath, success, result)

            if success:
                msg = f"검증 성공: 요소 {result.get('count', 1)}개"
                detail = (
                    f"태그: {result.get('tag')}\n"
                    f"텍스트: {result.get('text')}\n"
                    f"창: {result.get('window_title') or result.get('window_handle') or '-'}\n"
                    f"프레임: {result.get('frame_path')}"
                )
                show_result(self.txt_result, msg + "\n" + detail, "success")
                self._show_toast("요소를 찾았습니다.", "success")

                # 하이라이트
                self._highlight_on_browser(
                    engine_browser, xpath, result.get("frame_path") or target_frame
                )
            else:
                error_msg = str(
                    result.get("msg")
                    or getattr(engine_browser, "last_error", "")
                    or "요소를 찾을 수 없습니다."
                )
                show_result(self.txt_result, f"검증 실패\n{error_msg}", "error")
                self._show_toast(error_msg, "error")
            self._refresh_table()
        finally:
            # 프레임 복구 (항상 원복)
            try:
                switch_back = getattr(
                    engine_browser, "switch_to_frame_by_path", None
                ) or getattr(engine_browser, "switch_to_frame", None)
                if callable(switch_back):
                    switch_back(original_frame if original_frame else "main")
            except Exception:
                pass

    def _notify_xpath_required(self):
        self._show_toast("XPath를 먼저 입력하세요.", "warning")
        self.right_tabs.setCurrentIndex(0)
        self.input_xpath.setFocus()

    def _highlight_xpath(self):
        """현재 XPath 하이라이트"""
        xpath = self.input_xpath.toPlainText().strip()
        if not xpath:
            self._notify_xpath_required()
            return
        engine_browser, engine_name = self._active_validation_browser()
        if (
            engine_browser is None
            or not getattr(engine_browser, "is_alive", lambda: False)()
        ):
            if engine_name == "playwright":
                self._show_toast(
                    "Playwright 브라우저가 연결되어 있지 않습니다.", "warning"
                )
            else:
                self._show_toast("브라우저가 연결되지 않았습니다.", "warning")
            return
        if engine_name != "playwright" and not self._ensure_window_context_for_action():
            last_error = getattr(self.browser, "last_error", "")
            self._show_toast(last_error or "대상 창을 찾을 수 없습니다.", "error")
            return
        frame_path = self._resolve_active_frame_path()
        if not self._highlight_on_browser(engine_browser, xpath, frame_path):
            last_error = getattr(engine_browser, "last_error", "")
            self._show_toast(last_error or "하이라이트 실패", "error")

    def _confirm_click_test(self) -> bool:
        """실클릭 전 확인. 테스트 용이성을 위해 별도 메서드로 분리."""
        reply = QMessageBox.question(
            self,
            "클릭 테스트",
            "실제 브라우저에서 요소를 클릭합니다.\n"
            "예매·결제·삭제 등 상태 변경으로 이어질 수 있습니다.\n"
            "계속할까요?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        return reply == QMessageBox.StandardButton.Yes

    def _click_test_xpath(self):
        """현재 XPath 요소 클릭 테스트 (Selenium/Playwright 공용)."""
        xpath = self.input_xpath.toPlainText().strip()
        if not xpath:
            self._show_toast("XPath를 먼저 입력하세요.", "warning")
            return
        engine_browser, engine_name = self._active_validation_browser()
        if (
            engine_browser is None
            or not getattr(engine_browser, "is_alive", lambda: False)()
        ):
            if engine_name == "playwright":
                self._show_toast(
                    "Playwright 브라우저가 연결되어 있지 않습니다.", "error"
                )
            else:
                self._show_toast("브라우저가 연결되지 않았습니다.", "error")
            return
        if engine_name != "playwright" and not self._ensure_window_context_for_action():
            error_msg = str(
                getattr(self.browser, "last_error", "") or "대상 창을 찾을 수 없습니다."
            )
            show_result(self.txt_result, f"클릭 실패\n{error_msg}", "error")
            self._show_toast(error_msg, "error")
            return
        if not self._confirm_click_test():
            return
        frame_path = self._resolve_active_frame_path()
        click = getattr(engine_browser, "click_element", None)
        if not callable(click):
            self._show_toast("현재 엔진에서 클릭을 지원하지 않습니다.", "error")
            return
        self._show_toast("요소 클릭 시도 중...", "info")
        try:
            try:
                ok = bool(
                    click(xpath, frame_path=frame_path) if frame_path else click(xpath)
                )
            except TypeError:
                ok = bool(click(xpath))
        except Exception as e:
            ok = False
            try:
                engine_browser.last_error = str(e)
            except Exception:
                pass
        if ok:
            show_result(self.txt_result, f"클릭 성공\n{xpath}", "success")
            self._show_toast("요소를 클릭했습니다.", "success")
            if engine_name != "playwright":
                try:
                    self._refresh_windows()
                except Exception:
                    pass
        else:
            last_error = str(getattr(engine_browser, "last_error", "") or "클릭 실패")
            show_result(self.txt_result, f"클릭 실패\n{last_error}", "error")
            self._show_toast(last_error, "error")

    def _validate_all(self):
        """전체 검증 시작"""
        if not self.config.items:
            self._show_toast("검증할 항목이 없습니다.", "warning")
            return

        if not self.browser.is_alive() and not (
            getattr(self, "pw_manager", None) is not None and self.pw_manager.is_alive()
        ):
            self._show_toast("브라우저를 먼저 연결해주세요.", "warning")
            return
        if self._abort_if_driver_busy("전체 검증"):
            return
        self._stop_live_preview_sync()

        self._task_cancelled = False
        self._begin_task(f"항목 {len(self.config.items)}개 검증 준비 중...")

        # 현재 열린 모든 윈도우 핸들 수집 (워커에 전달용)
        windows = []
        if self.browser.is_alive():
            windows = [w["handle"] for w in self.browser.get_windows()]

        worker = ValidateWorker(
            self.browser,
            self.config.items,
            windows,
            playwright=getattr(self, "pw_manager", None),
        )
        self.validate_worker = worker
        worker.progress.connect(self._update_task)
        worker.validated.connect(self._on_validated)
        worker.finished.connect(self._on_validate_finished)
        worker.start()

    def _on_validated(self, name, result):
        """개별 검증 결과 처리"""
        item = self.config.get_item(name)
        if not item:
            return
        self._record_validation_outcome(
            name, item.xpath, bool(result.get("found")), result
        )

    def _record_validation_outcome(
        self, name: str, xpath: str, success: bool, result: Dict[str, Any]
    ):
        """단일/전체/배치 검증 결과 공통 처리."""
        item = self.config.get_item(name)
        if not item:
            return

        item.is_verified = success
        item.record_test(success)

        frame_path = (result or {}).get("frame_path", "") or ""
        window_handle = str((result or {}).get("window_handle", "") or "")
        window_title = str((result or {}).get("window_title", "") or "")
        window_url = str((result or {}).get("window_url", "") or "")
        if success:
            item.element_tag = (result or {}).get("tag", "") or item.element_tag
            item.found_window = window_handle or item.found_window
            item.found_window_title = window_title or item.found_window_title
            item.found_window_url = window_url or item.found_window_url
            item.found_frame = frame_path or item.found_frame
            current_item = self._get_current_item()
            if (
                current_item is not None
                and current_item.name == item.name
                and not getattr(self, "_window_selection_explicit", False)
                and window_handle
            ):
                self._set_window_combo_handle(window_handle, explicit=False)
            if (
                current_item is not None
                and current_item.name == item.name
                and not getattr(self, "_frame_selection_explicit", False)
                and frame_path
            ):
                self._set_frame_combo_path(frame_path, explicit=False)

        if self.stats_manager:
            self.stats_manager.record_test(
                name,
                xpath,
                success,
                frame_path=frame_path,
                error_msg=(result or {}).get("msg", "") if not success else "",
            )

        if not success:
            if self.table_model is not None:
                self.table_model.notify_item_changed(name)
            return

        # Playwright 엔진 항목은 Selenium 스냅샷 경로를 타지 않는다.
        # Selenium 단독 종료 상태에서도 검증 성공 표시·통계는 유지된다.
        # is_alive가 없는 테스트 더블은 기존 동작대로 살아 있다고 본다.
        selenium_alive = True
        is_alive = getattr(self.browser, "is_alive", None)
        if callable(is_alive):
            try:
                selenium_alive = bool(is_alive())
            except Exception:
                selenium_alive = False
        if str(getattr(item, "source_engine", "") or "").lower() == "playwright" or not selenium_alive:
            if self.table_model is not None:
                self.table_model.notify_item_changed(name)
            return

        has_snapshot = False
        if self.diff_analyzer and hasattr(self.diff_analyzer, "has_snapshot"):
            has_snapshot = bool(self.diff_analyzer.has_snapshot(name))
        need_snapshot = (not has_snapshot) or not bool(item.element_attributes)

        try:
            info = self.browser.get_element_info(
                xpath,
                frame_path=frame_path,
                include_attributes=need_snapshot,
            )
        except TypeError:
            # 구 시그니처 호환
            info = self.browser.get_element_info(xpath, frame_path=frame_path)
        except Exception:
            info = None

        if not info or not info.get("found"):
            if self.table_model is not None:
                self.table_model.notify_item_changed(name)
            return

        item.element_tag = info.get("tag", item.element_tag) or item.element_tag
        item.found_window = str(
            info.get("window_handle", "") or item.found_window or ""
        )
        item.found_window_title = str(
            info.get("window_title", "") or item.found_window_title or ""
        )
        item.found_window_url = str(
            info.get("window_url", "") or item.found_window_url or ""
        )
        item.found_frame = (
            info.get("frame_path", frame_path or item.found_frame) or item.found_frame
        )

        attrs = info.get("attributes", {})
        if need_snapshot and isinstance(attrs, dict):
            item.element_attributes = dict(attrs)
            snapshot_payload = {
                "xpath": xpath,
                "tag": info.get("tag", ""),
                "id": info.get("id", ""),
                "class": info.get("class", ""),
                "text": info.get("text", ""),
                "attributes": item.element_attributes,
            }
            if self.diff_analyzer and hasattr(self.diff_analyzer, "save_snapshot"):
                self.diff_analyzer.save_snapshot(name, snapshot_payload)

        if self.table_model is not None:
            self.table_model.notify_item_changed(name)

    def _on_validate_finished(self, found, total):
        """검증 완료"""
        self._end_task()
        self._refresh_table()
        if getattr(self, "_task_cancelled", False):
            self._show_toast(
                f"검증을 취소했습니다. 취소 전까지 {found}개 성공", "warning"
            )
        else:
            self._show_toast(
                f"검증 완료: {found}/{total} 성공",
                "success" if found == total else "warning",
            )
        self.validate_worker = None

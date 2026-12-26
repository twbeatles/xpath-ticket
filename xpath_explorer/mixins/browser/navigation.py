# pyright: reportAttributeAccessIssue=false, reportCallIssue=false, reportArgumentType=false, reportRedeclaration=false
# -*- coding: utf-8 -*-
"""XPath Explorer mixin module (auto-split from legacy main file)."""

from typing import List

from xpath_explorer.core.constants import (
    WORKER_WAIT_TIMEOUT,
)
from xpath_explorer.core.perf import perf_span
from xpath_explorer.qt_compat import QApplication, Qt
from xpath_explorer.ui.components.helpers import repolish, set_tone
from xpath_explorer.ui.theme import tokens
from xpath_explorer.ui.theme.icons import icon


class ExplorerBrowserNavigationMixin:
    def _check_browser(self):
        """브라우저 연결 상태 주기적 확인 (popup/window 변화 포함)."""
        is_alive = self.browser.is_alive()
        current_state = getattr(self, "_last_browser_state", None)

        window_count = 0
        if is_alive and self.browser.driver is not None:
            try:
                window_count = len(self.browser.driver.window_handles)
            except Exception:
                window_count = 0

        # 상태는 같아도 popup/window 수 변화가 있으면 목록을 갱신한다.
        if current_state == is_alive:
            last_window_count = getattr(self, "_last_window_count", 0)
            if is_alive and window_count != last_window_count:
                self._last_window_count = window_count
                popup_opened = window_count > last_window_count
                self._refresh_windows(prefer_popup=popup_opened)
                if popup_opened and window_count > 1:
                    self._show_toast("새 팝업 창을 감지했습니다.", "info", 1800)
            return

        self._last_browser_state = is_alive
        self._last_window_count = window_count

        self.status_indicator.set_connected(is_alive)
        self._set_browser_controls_enabled(is_alive)

        if is_alive:
            self.lbl_status.setText("연결됨")
            set_tone(self.lbl_status, "success")
            self._refresh_windows(prefer_popup=True)
        else:
            self.lbl_status.setText("연결 안 됨")
            set_tone(self.lbl_status, "muted")
            self.combo_windows.clear()
            self.combo_frames.clear()
            self._frame_selection_explicit = False
            self._window_selection_explicit = False
            self._last_window_count = 0
            self._set_picker_action_enabled(False)
        self._update_open_button(is_alive)

    def _update_open_button(self, connected: bool):
        """연결 전에는 주 동작으로 강조하고, 연결 후에는 보조 동작으로 낮춘다."""
        if connected:
            self.btn_open.setText("브라우저 닫기")
            self.btn_open.setObjectName("danger")
            self.btn_open.setIcon(icon("x", tokens.ERROR))
            self.btn_open.setToolTip("제어 중인 브라우저를 종료합니다.")
        else:
            self.btn_open.setText("브라우저 열기")
            self.btn_open.setObjectName("primary")
            self.btn_open.setIcon(icon("globe", tokens.ON_ACCENT))
            self.btn_open.setToolTip("크롬 브라우저를 실행합니다.")
        repolish(self.btn_open)

    def _toggle_browser(self):
        """브라우저 열기/닫기"""
        if self.browser.is_alive():
            if self.picker_watcher:
                self.picker_watcher.stop()
                self.picker_watcher.wait(WORKER_WAIT_TIMEOUT)
                self.picker_watcher = None
            self.browser.close()
            self._set_picker_action_enabled(False)
            self._check_browser()
            self._show_toast("브라우저가 종료되었습니다.", "info")
        else:
            # 설정의 URL 사용
            start_url = self.config.login_url or self.config.url
            if not start_url:
                start_url = "about:blank"

            # 드라이버 생성은 UI 스레드를 막으므로, 막히기 전에 상태를 먼저 그린다.
            self.btn_open.setText("브라우저 여는 중...")
            self.btn_open.setEnabled(False)
            QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
            self.btn_open.repaint()
            started = False
            try:
                started = self.browser.create_driver()
                if started:
                    self.browser.navigate(start_url)
                    self.input_url.setText(start_url)
            finally:
                QApplication.restoreOverrideCursor()
                self.btn_open.setEnabled(True)
                self._update_open_button(started)

            if started:
                self._check_browser()
                self._show_toast("브라우저가 실행되었습니다.", "success")
            else:
                last_error = getattr(self.browser, "last_error", "")
                self._show_toast(
                    last_error or "브라우저 실행 실패. 드라이버를 확인하세요.", "error"
                )

    def _navigate(self):
        """URL 이동"""
        from xpath_explorer.core.url_safety import normalize_navigation_url

        url = self.input_url.text().strip()
        ok, normalized = normalize_navigation_url(url)
        if not ok:
            self._show_toast(normalized, "warning")
            return
        url = normalized
        self.input_url.setText(url)

        if self.browser.is_alive():
            self.browser.navigate(url)
            self._show_toast(f"이동 중: {url}", "info")
        else:
            self._show_toast("먼저 '브라우저 열기'를 눌러 연결하세요.", "warning")

    def _browser_back(self):
        if not self.browser.is_alive():
            return
        driver = self.browser.driver
        if driver is not None:
            driver.back()

    def _browser_forward(self):
        if not self.browser.is_alive():
            return
        driver = self.browser.driver
        if driver is not None:
            driver.forward()

    def _browser_refresh(self):
        if not self.browser.is_alive():
            return
        driver = self.browser.driver
        if driver is not None:
            driver.refresh()

    def _refresh_windows(self, prefer_popup: bool = False):
        """윈도우 목록 갱신 (팝업 우선 정렬 + 선택 유지)."""
        selected_handle = self._get_window_combo_handle()

        self.combo_windows.blockSignals(True)
        self.combo_windows.clear()

        windows = self.browser.get_windows()
        handles: List[str] = []
        popup_handle = None
        current_handle = None

        for i, win in enumerate(windows):
            title = win["title"] if win["title"] else f"창 {i + 1}"
            if len(title) > 30:
                title = title[:27] + "..."

            is_popup = bool(win.get("is_popup"))
            label_prefix = "[팝업] " if is_popup else ""
            self.combo_windows.addItem(f"{label_prefix}{title}", win["handle"])
            handles.append(win["handle"])

            if is_popup and popup_handle is None:
                popup_handle = win["handle"]
            if win.get("current"):
                current_handle = win["handle"]

        target_handle = None
        if selected_handle in handles:
            target_handle = selected_handle
        elif prefer_popup and popup_handle:
            target_handle = popup_handle
        elif current_handle in handles:
            target_handle = current_handle
        elif popup_handle:
            target_handle = popup_handle
        elif handles:
            target_handle = handles[0]

        if target_handle in handles:
            self._set_window_combo_handle(
                target_handle,
                explicit=getattr(self, "_window_selection_explicit", False),
            )

        self.combo_windows.blockSignals(False)

        if target_handle:
            try:
                driver = self.browser.driver
                current_driver_handle = (
                    driver.current_window_handle if driver is not None else None
                )
            except Exception:
                current_driver_handle = None

            if target_handle != current_driver_handle:
                self.browser.switch_window(target_handle)

        self._scan_frames()

    def _on_window_changed(self, index):
        """윈도우 전환"""
        if index < 0:
            self._window_selection_explicit = False
            return

        handle = self.combo_windows.itemData(index)
        self._window_selection_explicit = True
        if self.browser.switch_window(handle):
            self._scan_frames()
            self._show_toast("창을 전환했습니다.", "success")
        else:
            self._show_toast("창을 전환하지 못했습니다.", "error")
            self._refresh_windows()

    def _on_frame_changed(self, index):
        """프레임 전환"""
        if index < 0:
            self._frame_selection_explicit = False
            return

        target_frame = self._get_frame_combo_path()
        self._frame_selection_explicit = True

        if not self.browser.is_alive():
            return

        if self.browser.switch_to_frame_by_path(target_frame):
            self._show_toast("프레임이 전환되었습니다.", "success")
        else:
            last_error = getattr(self.browser, "last_error", "")
            self._show_toast(last_error or "프레임 전환 실패", "error")

    def _scan_frames(self, notify: bool = False):
        """iframe 목록 스캔. 자동 갱신 때는 알림을 띄우지 않는다."""
        with perf_span("ui.scan_frames"):
            manual_target = (
                self._get_frame_combo_path()
                if getattr(self, "_frame_selection_explicit", False)
                else None
            )
            self.combo_frames.blockSignals(True)
            try:
                self.combo_frames.clear()
                self.combo_frames.addItem("메인 문서", "main")

                if not self.browser.is_alive():
                    return

                try:
                    frames = self.browser.get_all_frames(force_refresh=True)
                except TypeError:
                    frames = self.browser.get_all_frames()
                for path, identifier in frames:
                    indent = "  " * path.count("/")
                    self.combo_frames.addItem(f"{indent}{identifier}", path)
                if manual_target and self.combo_frames.findData(manual_target) < 0:
                    manual_target = None
                    self._frame_selection_explicit = False
                target_frame = manual_target
                if not target_frame:
                    item = self._get_current_item()
                    item_frame = item.found_frame if item is not None else ""
                    if item_frame and self.combo_frames.findData(item_frame) >= 0:
                        target_frame = item_frame
                    elif (
                        self.browser.current_frame_path
                        and self.combo_frames.findData(self.browser.current_frame_path)
                        >= 0
                    ):
                        target_frame = self.browser.current_frame_path
                    else:
                        target_frame = "main"
                self._set_frame_combo_path(
                    target_frame,
                    explicit=getattr(self, "_frame_selection_explicit", False),
                )
                if notify:
                    self._show_toast(f"{len(frames)}개의 프레임을 찾았습니다.", "info")
            finally:
                self.combo_frames.blockSignals(False)

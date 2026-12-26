# -*- coding: utf-8 -*-
# pyright: reportAttributeAccessIssue=false, reportCallIssue=false, reportArgumentType=false
"""XPath Explorer mixin module (auto-split from legacy main file)."""

from xpath_explorer.core.config import SiteConfig
from xpath_explorer.core.constants import SITE_PRESETS
from xpath_explorer.qt_compat import (
    QMessageBox,
)
from xpath_explorer.ui.theme import tokens
from xpath_explorer.ui.theme.style_sheet import build_style, clamp_font_px


class ExplorerDataSettingsMixin:
    def _on_preset_changed(self, preset_name):
        """프리셋 전환 시 편집 상태를 안전하게 초기화한다."""
        if preset_name == self.config.name:
            return

        had_unsaved = self._is_config_dirty()
        if not self._confirm_discard_unsaved("프리셋 불러오기"):
            self.combo_preset.blockSignals(True)
            self.combo_preset.setCurrentText(self.config.name)
            self.combo_preset.blockSignals(False)
            return

        # 방금 저장 여부를 물었다면 같은 내용을 다시 묻지 않는다.
        if len(self.config.items) > 0 and not had_unsaved:
            reply = QMessageBox.question(
                self,
                "확인",
                f'"{preset_name}" 프리셋을 불러오시겠습니까?\n현재 작성 중인 목록은 초기화됩니다.',
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if reply == QMessageBox.StandardButton.No:
                self.combo_preset.blockSignals(True)
                self.combo_preset.setCurrentText(self.config.name)
                self.combo_preset.blockSignals(False)
                return

        self.config = SiteConfig.from_preset(preset_name)
        getattr(self, "_clear_editor_drafts", lambda: None)()
        self._clear_editor()

        if self.config.login_url:
            self.input_url.setText(self.config.login_url)
        elif self.config.url:
            self.input_url.setText(self.config.url)

        self._table_data_dirty = True
        self._filter_options_dirty = True
        self._refresh_table(refresh_filters=True)
        self._reset_history_baseline()
        self._mark_config_clean()
        self._show_toast(f"{preset_name} 프리셋 로드 완료", "success")

    def _increase_font(self):
        self._apply_font_size(self._font_size + 1)

    def _decrease_font(self):
        self._apply_font_size(self._font_size - 1)

    def _reset_font(self):
        self._apply_font_size(tokens.DEFAULT_FONT_PX)

    def _apply_font_size(self, size, notify: bool = True):
        self._font_size = clamp_font_px(size)
        self.setStyleSheet(build_style(self._font_size))
        self._fit_table_to_font()
        self._fit_editor_to_font()
        self.lbl_font_size.setText(f"글꼴 {self._font_size}")
        if notify:
            self._show_toast(f"글꼴 크기: {self._font_size}", "info", 1000)

    def _load_settings(self):
        """설정 로드"""
        geo = self.settings.value("geometry")
        if geo:
            self.restoreGeometry(geo)

        try:
            font_size = int(self.settings.value("ui/font_size", self._font_size))
        except (TypeError, ValueError):
            font_size = int(getattr(self, "_font_size", 14))
        self._apply_font_size(font_size, notify=False)

        preset_name = str(self.settings.value("ui/last_preset", "") or "").strip()
        if preset_name and preset_name in SITE_PRESETS:
            if hasattr(self, "combo_preset") and self.combo_preset is not None:
                self.combo_preset.blockSignals(True)
                self.combo_preset.setCurrentText(preset_name)
                self.combo_preset.blockSignals(False)
            if preset_name != self.config.name:
                self.config = SiteConfig.from_preset(preset_name)
                if self.config.login_url:
                    self.input_url.setText(self.config.login_url)
                elif self.config.url:
                    self.input_url.setText(self.config.url)
                self._table_data_dirty = True
                self._filter_options_dirty = True

        right_tab_raw = self.settings.value("ui/right_tab_index", 0)
        try:
            right_tab_index = int(right_tab_raw)
        except (TypeError, ValueError):
            right_tab_index = 0
        if hasattr(self, "right_tabs") and self.right_tabs is not None:
            if 0 <= right_tab_index < self.right_tabs.count():
                self.right_tabs.setCurrentIndex(right_tab_index)

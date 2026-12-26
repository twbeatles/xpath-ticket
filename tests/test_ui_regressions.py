"""UI 회귀 테스트: 테마 기준(대비, 하드코딩 금지)과 메인 창 동작."""

import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from xpath_explorer.ui.theme import tokens as t
from xpath_explorer.ui.theme.style_sheet import build_style, clamp_font_px

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "xpath_explorer"
# buttons.py·containers.py 미사용 위젯은 2026-12-26 정리로 삭제했다.
UNUSED_LEGACY = set()


def _ui_sources():
    for folder in (PACKAGE / "mixins", PACKAGE / "ui"):
        for path in folder.rglob("*.py"):
            if "theme" in path.parts or path.name in UNUSED_LEGACY:
                continue
            yield path


def _luminance(color: str) -> float:
    channels = [int(color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [
        c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels
    ]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def _contrast(first: str, second: str) -> float:
    high, low = sorted((_luminance(first), _luminance(second)), reverse=True)
    return (high + 0.05) / (low + 0.05)


@pytest.mark.parametrize("background", [t.WINDOW, t.PANEL, t.RAISED, t.ROW_ALT])
@pytest.mark.parametrize("tone", sorted(t.TONES))
def test_tone_text_contrast(background, tone):
    assert _contrast(t.TONES[tone], background) >= 4.5


def test_placeholder_and_accent_button_contrast():
    assert _contrast(t.PLACEHOLDER, t.WINDOW) >= 4.5
    for fill in (t.ACCENT, t.ACCENT_HOVER, t.ACCENT_PRESSED, t.PICKER, t.PICKER_HOVER):
        assert _contrast(t.ON_ACCENT, fill) >= 4.5
    assert _contrast(t.CONTROL_BORDER, t.PANEL) >= 3.0


def test_stylesheet_follows_font_size_and_clamps():
    assert "font-size: 14px" in build_style(14)
    assert "font-size: 22px" in build_style(22)
    assert "font-size: 14px" not in build_style(22)
    assert clamp_font_px(4) == t.MIN_FONT_PX
    assert clamp_font_px(99) == t.MAX_FONT_PX


def test_ui_code_has_no_hard_coded_colors_or_emoji_icons():
    pattern = re.compile(
        "#[0-9a-fA-F]{6}\\b|[\u2190-\u21ff\u2300-\u25ce\u25d0-\u27bf"
        "\u2b00-\u2bff\ufe0f\U0001f000-\U0001faff]"
    )
    offenders = [
        f"{path.relative_to(ROOT)}:{number}"
        for path in _ui_sources()
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
        if pattern.search(line)
    ]
    assert offenders == []


# QCoreApplication을 만드는 다른 Qt 테스트와 섞이지 않도록 별도 프로세스에서 실행한다.
_WINDOW_SCRIPT = r"""
import sys
from PySide6.QtCore import QSettings, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox
import xpath_explorer.app.main_window as main_window

class IniSettings(QSettings):
    def __init__(self, *names):
        super().__init__(sys.argv[1] + "/" + "_".join(names) + ".ini",
                         QSettings.Format.IniFormat)

main_window.QSettings = IniSettings
app = QApplication([])
assert main_window._install_korean_qt_strings(app)
window = main_window.XPathExplorer()
window.resize(960, 640)
window.show()
app.processEvents()
ctrl = Qt.KeyboardModifier.ControlModifier
shift = Qt.KeyboardModifier.ShiftModifier
toasts = []
window._show_toast = lambda *args, **kwargs: toasts.append(args)

# F-13 편집기는 상한 안에서 내용의 최소 폭을 요구한다.
scroll = window.editor_scroll
required = min(scroll.widget().minimumSizeHint().width(), scroll.MAX_REQUIRED_WIDTH)
assert scroll.minimumSizeHint().width() >= required

# F-01 카테고리 필터
items = window.config.items
expected = sum(item.category == "login" for item in items)
assert 0 < expected < len(items)
window.combo_filter.setCurrentIndex(window.combo_filter.findData("login"))
assert window.table_proxy.rowCount() == expected
window.combo_filter.setCurrentIndex(0)
assert window.table_proxy.rowCount() == len(items)

# F-18 빈 상태와 필터 초기화
window.input_search.setText("no-such-item")
QTest.qWait(400)
assert window.list_stack.currentWidget() is window.list_empty_state
window._on_empty_state_action()
QTest.qWait(400)
assert window.table_proxy.rowCount() == len(items)

# F-05 미검증 / 성공 / 실패 구분
probe = items[0]
from xpath_explorer.ui.table_model import validation_state
states = [validation_state(probe)]
probe.test_count, probe.is_verified = 1, False
states.append(validation_state(probe))
probe.success_count, probe.is_verified = 1, True
states.append(validation_state(probe))
assert len(set(states)) == 3, states

# F-07, F-11 새 항목과 누락 필드 안내
QTest.keyClick(window, Qt.Key.Key_N, ctrl | shift)
assert window.input_xpath.toPlainText() == ""
window._test_xpath()
assert toasts[-1][1] == "warning"
count = len(items)
window.input_xpath.setPlainText("//button[1]")
QTest.keyClick(window.input_xpath, Qt.Key.Key_Return, ctrl)
assert len(window.config.items) == count and toasts[-1][1] == "warning"
window.input_name.setText("new_item")
QTest.keyClick(window.input_name, Qt.Key.Key_Return, ctrl)
assert len(window.config.items) == count + 1

# F-06 Delete 단축키
asked = []
def answer(*args, **kwargs):
    asked.append(args)
    return QMessageBox.StandardButton.Yes
QMessageBox.question = staticmethod(answer)
window.table.selectRow(0)
window.table.setFocus()
QTest.keyClick(window.table, Qt.Key.Key_Delete)
assert len(window.config.items) == count and asked

# F-02 글꼴 확대
before = window.input_name.fontMetrics().height()
window._apply_font_size(22, False)
app.processEvents()
assert window.input_name.fontMetrics().height() > before

# F-08 작업 표시줄
window._begin_task("준비")
assert not window.btn_open.isEnabled() and not window.btn_cancel_task.isHidden()
window._end_task()
assert window.btn_open.isEnabled() and window.btn_cancel_task.isHidden()

# F-04 결과가 없으면 AI 적용이 불가능하고 편집 내용이 유지된다.
from PySide6.QtWidgets import QPushButton
seen = []
def fake_exec(dialog):
    apply_button = next(
        b for b in dialog.findChildren(QPushButton) if b.text() == "편집기에 적용"
    )
    seen.append(apply_button.isEnabled())
    apply_button.click()
    return 0
QDialog.exec = fake_exec
window.input_xpath.setPlainText("//keep")
window._show_ai_assistant()
assert seen == [False] and window.input_xpath.toPlainText() == "//keep"

# F-15 프리셋을 바꾸면 이전 항목이 편집기에 남지 않는다.
window._mark_config_clean()
window.combo_preset.setCurrentIndex(window.combo_preset.count() - 1)
assert window.input_xpath.toPlainText() == ""
print("ui-ok")
import os
sys.stdout.flush()
os._exit(0)
"""


@pytest.mark.qt
def test_main_window_behaviour(tmp_path):
    pytest.importorskip("PySide6.QtWidgets")
    env = dict(
        os.environ,
        QT_QPA_PLATFORM="offscreen",
        HOME=str(tmp_path),
        USERPROFILE=str(tmp_path),
        PYTHONPATH=str(ROOT),
        PYTHONIOENCODING="utf-8",
        PYTHONUTF8="1",
    )
    result = subprocess.run(
        [sys.executable, "-c", _WINDOW_SCRIPT, str(tmp_path)],
        env=env,
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
    )
    assert result.returncode == 0 and "ui-ok" in result.stdout, result.stderr[-3000:]

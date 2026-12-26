# -*- coding: utf-8 -*-
"""편집 입력 임시보관과 F5 Playwright 단독 검증 회귀 테스트."""

import pytest
from PySide6.QtCore import QCoreApplication

from xpath_explorer.core.config import SiteConfig, XPathItem
from xpath_explorer.mixins.data_mixin import ExplorerDataMixin
from xpath_explorer.workers.background import ValidateWorker


class _LineEdit:
    def __init__(self, value=""):
        self._value = value

    def text(self):
        return self._value

    def setText(self, value):
        self._value = value

    def clear(self):
        self._value = ""


class _PlainTextEdit(_LineEdit):
    def toPlainText(self):
        return self._value

    def setPlainText(self, value):
        self._value = value


class _ComboBox:
    def __init__(self, data="common", text="공통"):
        self._data = data
        self._text = text

    def currentData(self):
        return self._data

    def currentText(self):
        return self._text

    def findData(self, data):
        return 0 if data == self._data else -1

    def setCurrentIndex(self, _index):
        pass

    def setCurrentText(self, text):
        self._text = text
        self._data = text


class _EditorHost(ExplorerDataMixin):
    def __init__(self, items):
        self.config = SiteConfig(name="test", url="https://example.com", items=list(items))
        self.input_name = _LineEdit()
        self.input_xpath = _PlainTextEdit()
        self.input_desc = _LineEdit()
        self.input_css = _LineEdit()
        self.input_tags = _LineEdit()
        self.input_category = _ComboBox()
        self.txt_result = _PlainTextEdit()
        self._editing_original_name = ""
        self._editor_drafts = {}
        self.toasts = []

    def _show_toast(self, message, toast_type="info", duration=3000):
        self.toasts.append((str(message), str(toast_type)))


def _item(name, xpath):
    return XPathItem(name=name, xpath=xpath, category="common", description=f"desc-{name}")


def _require_item(host, name):
    item = host.config.get_item(name)
    assert item is not None
    return item


def test_editor_dirty_input_is_stashed_and_restored():
    host = _EditorHost([_item("alpha", "//a"), _item("beta", "//b")])
    host._editing_original_name = "alpha"
    host._load_to_editor(_require_item(host, "alpha"))
    # 저장하지 않고 XPath만 고친다.
    host.input_xpath.setPlainText("//a-edited")

    assert host._is_editor_dirty() is True
    assert host._stash_editor_draft() is True
    assert "alpha" in host._editor_drafts

    # 다른 항목으로 이동했다가 돌아오면 임시 보관분이 복원된다.
    host._load_to_editor(_require_item(host, "beta"))
    assert host._restore_editor_draft("alpha") is True
    assert host.input_xpath.toPlainText() == "//a-edited"

    # 저장 시(_save_item 말미) 보관분이 비워진다.
    host._discard_editor_draft("alpha")
    assert "alpha" not in host._editor_drafts


def test_editor_clean_state_is_not_stashed():
    host = _EditorHost([_item("alpha", "//a")])
    host._editing_original_name = "alpha"
    host._load_to_editor(_require_item(host, "alpha"))

    assert host._is_editor_dirty() is False
    assert host._stash_editor_draft() is False
    assert host._editor_drafts == {}


class _DeadSelenium:
    driver = None
    current_frame_path = ""

    def is_alive(self):
        return False


class _AlivePlaywright:
    def is_alive(self):
        return True

    def validate_xpath(self, xpath, preferred_frame=None, session=None):
        return {
            "found": True,
            "msg": "",
            "frame_path": preferred_frame or "main",
            "window_handle": "pw-page-1",
            "window_title": "Playwright",
            "window_url": "https://example.com",
            "tag": "button",
        }


def _ensure_qt_app():
    app = QCoreApplication.instance()
    if app is None:
        app = QCoreApplication([])
    return app


@pytest.mark.qt
def test_validate_worker_runs_with_playwright_only():
    _ensure_qt_app()
    item = _item("pw_item", "//button")
    item.source_engine = "playwright"
    worker = ValidateWorker(_DeadSelenium(), [item], [], playwright=_AlivePlaywright())

    out = {}
    validated = {}
    worker.finished.connect(lambda found, total: out.update(found=found, total=total))
    worker.validated.connect(lambda name, result: validated.update({name: result}))
    worker.run()

    assert out == {"found": 1, "total": 1}
    assert validated["pw_item"]["found"] is True

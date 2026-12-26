# -*- coding: utf-8 -*-
"""팝업 대기 취소·원자적 쓰기 스레드 분리 회귀 테스트."""

import json
import threading
import time

import pytest
from PySide6.QtCore import QCoreApplication

from xpath_explorer.core.paths import atomic_write_json
from xpath_explorer.workers.background import BatchScenarioWorker

pytestmark = pytest.mark.qt


def _ensure_qt_app():
    app = QCoreApplication.instance()
    if app is None:
        app = QCoreApplication([])
    return app


class _BlockingPopupBrowser:
    """팝업이 뜨지 않는 브라우저 흉내. 호출당 최대 0.2초 블로킹한다."""

    def __init__(self):
        self.calls = 0

    def is_alive(self):
        return True

    def wait_for_popup(self, timeout_seconds=5.0, title=""):
        self.calls += 1
        time.sleep(min(max(0.0, float(timeout_seconds)), 0.2))
        return None

    @property
    def last_error(self):
        return ""


class _PopupOnSecondCallBrowser(_BlockingPopupBrowser):
    def wait_for_popup(self, timeout_seconds=5.0, title=""):
        self.calls += 1
        if self.calls >= 2:
            return {"handle": "popup-1", "title": "P", "url": "https://x.example"}
        return None


def _make_worker(browser):
    _ensure_qt_app()
    return BatchScenarioWorker(browser, [], {"name": "t", "steps": []})


def test_wait_for_popup_returns_promptly_on_cancel():
    worker = _make_worker(_BlockingPopupBrowser())
    outcome = {}

    def run_action():
        outcome.update(
            worker._run_window_action("wait_for_popup", "", 60.0)
        )

    thread = threading.Thread(target=run_action)
    started = time.monotonic()
    thread.start()
    time.sleep(0.3)
    worker.cancel()
    thread.join(timeout=15)
    elapsed = time.monotonic() - started

    assert not thread.is_alive()
    assert elapsed < 10
    assert outcome.get("success") is False
    assert outcome.get("error_type") == "cancelled"


def test_wait_for_popup_finds_popup_without_cancel():
    worker = _make_worker(_PopupOnSecondCallBrowser())
    outcome = worker._run_window_action("wait_for_popup", "", 60.0)

    assert outcome.get("success") is True
    assert outcome.get("window_handle") == "popup-1"


def test_wait_for_popup_zero_timeout_fails_fast():
    worker = _make_worker(_BlockingPopupBrowser())
    started = time.monotonic()
    outcome = worker._run_window_action("wait_for_popup", "", 0)
    elapsed = time.monotonic() - started

    assert outcome.get("success") is False
    assert elapsed < 5


def test_atomic_write_json_concurrent_same_path_stays_valid(tmp_path):
    target = tmp_path / "shared.json"
    payloads = [{"n": i, "pad": "x" * 100} for i in range(4)]

    def write_many(payload):
        for _ in range(25):
            atomic_write_json(target, payload, backup=False)

    threads = [threading.Thread(target=write_many, args=(p,)) for p in payloads]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=60)

    assert not any(True for _ in threads if _.is_alive())
    data = json.loads(target.read_text(encoding="utf-8"))
    assert data in payloads
    assert list(tmp_path.glob("*.tmp")) == []
    assert list(tmp_path.glob(".*.tmp")) == []

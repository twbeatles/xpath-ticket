# -*- coding: utf-8 -*-
"""XPath Explorer worker support imports."""

import logging
import time
from threading import Event
from typing import Any, Dict, List, Optional

from xpath_explorer.core.config import XPathItem
from xpath_explorer.core.constants import (
    SCENARIO_MAX_RETRIES,
    SCENARIO_MAX_WAIT_SECONDS,
)
from xpath_explorer.qt_compat import QThread, Signal
from xpath_explorer.workers.worker_shared import (
    _engine_browser_for_item,
    _get_browser_frame_path,
    _get_browser_window_metadata,
    _restore_browser_context,
    _switch_browser_to_item_window,
)

logger = logging.getLogger("XPathExplorer")


#: Maximum slice for one blocking wait_for_popup call. The worker polls the
#: stop event between slices so Esc/cancel takes effect promptly.
_POPUP_POLL_SLICE_SECONDS = 0.5

#: Actions that always run against the Selenium browser. Playwright exposes no
#: popup/window-switch API, so these steps require a live Selenium session.
SELENIUM_ONLY_ACTIONS = frozenset(
    {
        "wait_for_popup",
        "switch_latest_popup",
        "switch_window_by_title",
        "switch_root_window",
    }
)


def _engine_alive(engine: Any) -> bool:
    """Return True when the engine exposes a working is_alive()."""
    is_alive = getattr(engine, "is_alive", None)
    if not callable(is_alive):
        return False
    try:
        return bool(is_alive())
    except Exception:
        return False


class BatchScenarioWorker(QThread):
    """JSON 기반 배치 시나리오 실행 워커."""

    progress = Signal(int, str)
    step_completed = Signal(dict)
    completed = Signal(list, bool, str)  # results, cancelled, scenario_name
    failed = Signal(str)

    def __init__(
        self,
        browser: Any,
        items: List[XPathItem],
        scenario: Dict[str, Any],
        playwright: Any = None,
    ):
        super().__init__()
        self.browser = browser
        self.playwright = playwright
        self.items = list(items or [])
        self.scenario = scenario if isinstance(scenario, dict) else {}
        self._stop_event = Event()
        self._item_map = {item.name: item for item in self.items}

    def cancel(self):
        self._stop_event.set()

    @staticmethod
    def _to_float(value: Any, default: float = 0.0) -> float:
        try:
            return float(value)
        except (TypeError, ValueError):
            return default

    @staticmethod
    def _to_int(value: Any, default: int = 0) -> int:
        try:
            return int(value)
        except (TypeError, ValueError):
            return default

    @staticmethod
    def _to_bool(value: Any, default: bool = False) -> bool:
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            lowered = value.strip().lower()
            if lowered in {"true", "1", "yes", "y", "on"}:
                return True
            if lowered in {"false", "0", "no", "n", "off", ""}:
                return False
        if isinstance(value, (int, float)):
            return bool(value)
        return default

    @classmethod
    def _normalize_steps(cls, raw_steps: Any) -> List[Dict[str, Any]]:
        if not isinstance(raw_steps, list):
            return []

        steps: List[Dict[str, Any]] = []
        for idx, raw in enumerate(raw_steps, start=1):
            if not isinstance(raw, dict):
                continue
            action = str(raw.get("action") or "").strip().lower()
            if not action:
                continue

            wait_seconds = cls._to_float(
                raw.get("seconds", raw.get("wait_seconds", raw.get("wait", 0.0))),
                default=0.0,
            )
            step = {
                "index": idx,
                "name": str(raw.get("name") or f"step_{idx}"),
                "action": action,
                "item_name": str(raw.get("item") or raw.get("item_name") or ""),
                "xpath": str(raw.get("xpath") or ""),
                "frame_path": str(raw.get("frame_path") or ""),
                "title": str(raw.get("title") or ""),
                "wait_seconds": min(SCENARIO_MAX_WAIT_SECONDS, max(0.0, wait_seconds)),
                "retries": min(
                    SCENARIO_MAX_RETRIES,
                    max(0, cls._to_int(raw.get("retries", 0), default=0)),
                ),
            }
            steps.append(step)
        return steps

    def _wait_with_cancel(self, seconds: float):
        remaining = max(0.0, float(seconds))
        while remaining > 0 and not self._stop_event.is_set():
            tick = min(0.1, remaining)
            self._stop_event.wait(timeout=tick)
            remaining -= tick

    def _run_validate(
        self, xpath: str, preferred_frame: str, session: Any, browser: Any = None
    ) -> Dict[str, Any]:
        target = browser if browser is not None else self.browser
        try:
            try:
                result = target.validate_xpath(
                    xpath,
                    preferred_frame=preferred_frame or None,
                    session=session,
                )
            except TypeError:
                result = target.validate_xpath(xpath)
        except Exception as e:
            window_meta = _get_browser_window_metadata(target)
            return {
                "success": False,
                "msg": str(e),
                "frame_path": preferred_frame or "",
                "count": 0,
                "tag": "",
                "error_type": "exception",
                "window_handle": str(window_meta.get("handle", "") or ""),
                "window_title": str(window_meta.get("title", "") or ""),
                "window_url": str(window_meta.get("url", "") or ""),
            }

        success = bool(result.get("found", False))
        msg = str(result.get("msg", "")) or ("Found" if success else "Not found")
        window_meta = _get_browser_window_metadata(target)
        return {
            "success": success,
            "msg": msg,
            "frame_path": str(result.get("frame_path", "") or preferred_frame or ""),
            "count": int(result.get("count", 1 if success else 0) or 0),
            "tag": str(result.get("tag", "") or ""),
            "error_type": str(result.get("error_type", "") or ""),
            "window_handle": str(
                result.get("window_handle", "") or window_meta.get("handle", "") or ""
            ),
            "window_title": str(
                result.get("window_title", "") or window_meta.get("title", "") or ""
            ),
            "window_url": str(
                result.get("window_url", "") or window_meta.get("url", "") or ""
            ),
        }

    def _run_validate_with_retry(
        self,
        xpath: str,
        preferred_frame: str,
        session: Any,
        retries: int,
        browser: Any = None,
    ) -> Dict[str, Any]:
        max_attempts = max(1, int(retries) + 1)
        current_frame = preferred_frame or ""
        last_outcome = {
            "success": False,
            "msg": "validation not executed",
            "frame_path": current_frame,
            "count": 0,
            "tag": "",
            "error_type": "",
            "window_handle": "",
            "window_title": "",
            "window_url": "",
        }
        _attempt = 1

        for _attempt in range(1, max_attempts + 1):
            if self._stop_event.is_set():
                last_outcome = {
                    "success": False,
                    "msg": "cancelled",
                    "frame_path": current_frame,
                    "count": 0,
                    "tag": "",
                    "error_type": "cancelled",
                    "window_handle": "",
                    "window_title": "",
                    "window_url": "",
                }
                break

            outcome = self._run_validate(xpath, current_frame, session, browser=browser)
            current_frame = str(outcome.get("frame_path", "") or current_frame)
            last_outcome = {
                "success": bool(outcome.get("success")),
                "msg": str(outcome.get("msg", "")),
                "frame_path": current_frame,
                "count": int(outcome.get("count", 0) or 0),
                "tag": str(outcome.get("tag", "") or ""),
                "error_type": str(outcome.get("error_type", "") or ""),
                "window_handle": str(outcome.get("window_handle", "") or ""),
                "window_title": str(outcome.get("window_title", "") or ""),
                "window_url": str(outcome.get("window_url", "") or ""),
            }
            if last_outcome["success"]:
                break

        last_outcome["attempt"] = _attempt
        last_outcome["max_attempts"] = max_attempts
        last_outcome["retry_count"] = max(0, _attempt - 1)
        return last_outcome

    def _run_window_action(
        self, action: str, title: str, timeout_seconds: float
    ) -> Dict[str, Any]:
        # Window/popup actions are Selenium-only (see SELENIUM_ONLY_ACTIONS).
        if not _engine_alive(self.browser):
            return {
                "success": False,
                "msg": "Selenium 브라우저가 연결되어 있지 않아 창 액션을 수행할 수 없습니다.",
            }
        if action == "wait_for_popup":
            wait_for_popup = getattr(self.browser, "wait_for_popup", None)
            if not callable(wait_for_popup):
                return {"success": False, "msg": "wait_for_popup not supported"}
            # Blocking call ignores cancel for up to timeout_seconds, so
            # slice the wait and poll the stop event between slices.
            deadline = time.monotonic() + max(0.0, float(timeout_seconds))
            while True:
                if self._stop_event.is_set():
                    return {
                        "success": False,
                        "msg": "취소되었습니다.",
                        "error_type": "cancelled",
                    }
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    break
                popup = wait_for_popup(
                    timeout_seconds=min(_POPUP_POLL_SLICE_SECONDS, remaining),
                    title=title,
                )
                if isinstance(popup, dict):
                    return {
                        "success": True,
                        "msg": "popup detected",
                        "window_handle": str(popup.get("handle", "") or ""),
                        "window_title": str(popup.get("title", "") or ""),
                        "window_url": str(popup.get("url", "") or ""),
                    }
            return {
                "success": False,
                "msg": str(
                    getattr(self.browser, "last_error", "") or "popup not found"
                ),
            }

        if action == "switch_latest_popup":
            switch_latest_popup = getattr(self.browser, "switch_to_latest_popup", None)
            if not callable(switch_latest_popup):
                return {"success": False, "msg": "switch_to_latest_popup not supported"}
            ok = bool(switch_latest_popup())
            return {
                "success": ok,
                "msg": ""
                if ok
                else str(
                    getattr(self.browser, "last_error", "") or "popup switch failed"
                ),
            }

        if action == "switch_window_by_title":
            switch_window_by_title = getattr(
                self.browser, "switch_to_window_by_title", None
            )
            if not callable(switch_window_by_title):
                return {
                    "success": False,
                    "msg": "switch_to_window_by_title not supported",
                }
            if not title:
                return {"success": False, "msg": "title is required"}
            ok = bool(switch_window_by_title(title))
            return {
                "success": ok,
                "msg": ""
                if ok
                else str(
                    getattr(self.browser, "last_error", "") or "window switch failed"
                ),
            }

        if action == "switch_root_window":
            switch_root_window = getattr(self.browser, "switch_to_root_window", None)
            if not callable(switch_root_window):
                return {"success": False, "msg": "switch_to_root_window not supported"}
            ok = bool(switch_root_window())
            return {
                "success": ok,
                "msg": ""
                if ok
                else str(
                    getattr(self.browser, "last_error", "")
                    or "root window switch failed"
                ),
            }

        return {"success": False, "msg": f"unsupported action: {action}"}

    def _missing_required_engine(self, steps: List[Dict[str, Any]]) -> str:
        """Name the dead engine a scenario needs, or "" when runnable.

        Raw XPath steps and window/popup actions always use Selenium.
        Item steps use the item's source engine, except Playwright items fall
        back to Selenium through _engine_browser_for_item, so a dead
        Playwright session alone never blocks them.
        """
        selenium_needed = False
        for step in steps:
            action = str(step.get("action", ""))
            if action in ("validate_item", "item"):
                item = self._item_map.get(str(step.get("item_name", "")))
                if item is None:
                    continue
                engine = str(getattr(item, "source_engine", "") or "").lower()
                if engine == "playwright" and _engine_alive(self.playwright):
                    continue
                selenium_needed = True
            elif action in ("validate_xpath", "xpath", "validate"):
                selenium_needed = True
            elif action in SELENIUM_ONLY_ACTIONS:
                selenium_needed = True
        if selenium_needed and not _engine_alive(self.browser):
            return (
                "Selenium 브라우저가 연결되어 있지 않습니다. "
                "일반 XPath·팝업/창 전환 스텝에 필요합니다. "
                "Playwright 항목만 실행하려면 해당 스텝만 남기세요."
            )
        return ""

    def run(self):
        scenario_name = str(self.scenario.get("name") or "시나리오")
        steps = self._normalize_steps(self.scenario.get("steps"))
        leave_context = self._to_bool(
            self.scenario.get("leave_context", False), default=False
        )
        results: List[Dict[str, Any]] = []
        cancelled = False

        if not steps:
            self.completed.emit(results, False, scenario_name)
            return
        missing_engine = self._missing_required_engine(steps)
        if missing_engine:
            self.failed.emit(missing_engine)
            return

        original_window = _get_browser_window_metadata(self.browser)
        original_frame = _get_browser_frame_path(self.browser)
        begin_session = getattr(self.browser, "begin_validation_session", None)
        end_session = getattr(self.browser, "end_validation_session", None)
        session: Optional[Dict[str, Any]] = None
        total = len(steps)
        restored_context = False
        try:
            if callable(begin_session):
                maybe_session = begin_session()
                if isinstance(maybe_session, dict):
                    session = maybe_session
            for idx, step in enumerate(steps, start=1):
                if self._stop_event.is_set():
                    cancelled = True
                    break

                self.progress.emit(
                    int(((idx - 1) / max(1, total)) * 100),
                    f"시나리오 실행 중: {step['name']} ({idx}/{total})",
                )

                started = time.perf_counter()
                action = step["action"]
                item_name = step.get("item_name", "")
                xpath = step.get("xpath", "")
                frame_path = step.get("frame_path", "")
                title = step.get("title", "")
                target = ""
                success = False
                msg = ""
                count = 0
                tag = ""
                error_type = ""
                retries = max(0, self._to_int(step.get("retries", 0), default=0))
                attempt = 1
                max_attempts = 1
                retry_count = 0
                outcome: Dict[str, Any] = {}

                if action in ("wait", "sleep"):
                    wait_seconds = float(step.get("wait_seconds", 0.0))
                    target = f"{wait_seconds:.2f}s"
                    self._wait_with_cancel(wait_seconds)
                    success = not self._stop_event.is_set()
                    msg = f"waited {wait_seconds:.2f}s"
                    error_type = "" if success else "cancelled"
                elif action in ("validate_item", "item"):
                    item = self._item_map.get(item_name)
                    if item is None:
                        target = item_name
                        success = False
                        msg = f"item not found: {item_name}"
                        error_type = "item_not_found"
                    else:
                        engine_browser, engine_name = _engine_browser_for_item(
                            self.browser, self.playwright, item
                        )
                        xpath = item.xpath
                        if not frame_path:
                            frame_path = item.found_frame or ""
                        target = xpath
                        if engine_browser is None:
                            success = False
                            msg = "Playwright 브라우저가 연결되어 있지 않습니다."
                            error_type = "browser_not_connected"
                        else:
                            ok, error_msg = _switch_browser_to_item_window(
                                engine_browser, item
                            )
                            if not ok:
                                success = False
                                msg = error_msg
                                error_type = "window_context"
                            else:
                                item_session = (
                                    session if engine_name != "playwright" else None
                                )
                                outcome = self._run_validate_with_retry(
                                    xpath,
                                    frame_path,
                                    item_session,
                                    retries=retries,
                                    browser=engine_browser,
                                )
                                success = bool(outcome["success"])
                                msg = str(outcome["msg"])
                                frame_path = str(outcome["frame_path"])
                                count = int(outcome["count"])
                                tag = str(outcome.get("tag", "") or "")
                                error_type = str(outcome.get("error_type", "") or "")
                                attempt = int(outcome["attempt"])
                                max_attempts = int(outcome["max_attempts"])
                                retry_count = int(outcome["retry_count"])
                elif action in ("validate_xpath", "xpath", "validate"):
                    if not xpath:
                        success = False
                        msg = "xpath is empty"
                        error_type = "empty_xpath"
                    else:
                        target = xpath
                        outcome = self._run_validate_with_retry(
                            xpath, frame_path, session, retries=retries
                        )
                        success = bool(outcome["success"])
                        msg = str(outcome["msg"])
                        frame_path = str(outcome["frame_path"])
                        count = int(outcome["count"])
                        tag = str(outcome.get("tag", "") or "")
                        error_type = str(outcome.get("error_type", "") or "")
                        attempt = int(outcome["attempt"])
                        max_attempts = int(outcome["max_attempts"])
                        retry_count = int(outcome["retry_count"])
                elif action in (
                    "wait_for_popup",
                    "switch_latest_popup",
                    "switch_window_by_title",
                    "switch_root_window",
                ):
                    target = title or action
                    outcome = self._run_window_action(
                        action,
                        str(title or ""),
                        float(step.get("wait_seconds", 0.0) or 0.0),
                    )
                    success = bool(outcome.get("success"))
                    msg = str(outcome.get("msg", ""))
                    error_type = "" if success else "window_action_failed"
                    post_window_meta = _get_browser_window_metadata(self.browser)
                    outcome.setdefault(
                        "window_handle", post_window_meta.get("handle", "")
                    )
                    outcome.setdefault(
                        "window_title", post_window_meta.get("title", "")
                    )
                    outcome.setdefault("window_url", post_window_meta.get("url", ""))
                else:
                    success = False
                    msg = f"unsupported action: {action}"
                    error_type = "unsupported_action"

                duration_ms = int((time.perf_counter() - started) * 1000)
                window_meta = _get_browser_window_metadata(self.browser)
                row_window_handle = str(
                    outcome.get("window_handle", "")
                    or window_meta.get("handle", "")
                    or ""
                )
                row_window_title = str(
                    outcome.get("window_title", "")
                    or window_meta.get("title", "")
                    or ""
                )
                row_window_url = str(
                    outcome.get("window_url", "") or window_meta.get("url", "") or ""
                )
                row = {
                    "step": idx,
                    "name": step["name"],
                    "action": action,
                    "item_name": item_name,
                    "xpath": xpath,
                    "target": target,
                    "frame_path": frame_path,
                    "count": count,
                    "tag": tag,
                    "success": success,
                    "msg": msg,
                    "error_type": error_type
                    or str(outcome.get("error_type", "") or ""),
                    "duration_ms": duration_ms,
                    "attempt": attempt,
                    "max_attempts": max_attempts,
                    "retry_count": retry_count,
                    "window_handle": row_window_handle,
                    "window_title": row_window_title,
                    "window_url": row_window_url,
                }
                results.append(row)
                self.step_completed.emit(row)

                if self._stop_event.is_set():
                    cancelled = True
                    break

            if not leave_context:
                _restore_browser_context(
                    self.browser,
                    window_handle=str(original_window.get("handle", "") or ""),
                    frame_path=original_frame,
                )
                restored_context = True
            self.progress.emit(100, "시나리오 실행 완료")
            self.completed.emit(results, cancelled, scenario_name)
        except Exception as e:
            logger.error(f"시나리오 워커 실행 실패: {e}")
            self.failed.emit(str(e))
        finally:
            if callable(end_session):
                try:
                    end_session(session)
                except Exception:
                    pass
            if not leave_context and not restored_context:
                _restore_browser_context(
                    self.browser,
                    window_handle=str(original_window.get("handle", "") or ""),
                    frame_path=original_frame,
                )
            self._stop_event.clear()

# -*- coding: utf-8 -*-
# pyright: reportAttributeAccessIssue=false, reportCallIssue=false, reportArgumentType=false
"""XPath Explorer mixin module (auto-split from legacy main file)."""

from xpath_explorer.core.perf import perf_span
from xpath_explorer.qt_compat import (
    QComboBox,
    QDialog,
    QFormLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QVBoxLayout,
)
from xpath_explorer.ui.components.helpers import (
    dialog_footer,
    make_button,
    set_tone,
)
from xpath_explorer.workers.background import (
    AIGenerateWorker,
)


class ExplorerAIToolsMixin:
    def _show_ai_assistant(self):
        """AI XPath 추천 다이얼로그"""
        dialog = QDialog(self)
        dialog.setWindowTitle("AI XPath 추천")
        dialog.resize(600, 450)

        layout = QVBoxLayout(dialog)

        # API 상태
        if self.ai_assistant.is_available():
            provider = (self.ai_assistant._provider or "openai").capitalize()
            status_text = f"{provider} API 연결됨"
            status_tone = "success"
        else:
            status_text = "API 키가 없어 규칙 기반으로 추천합니다."
            status_tone = "warning"

        lbl_status = QLabel(status_text)
        set_tone(lbl_status, status_tone)
        layout.addWidget(lbl_status)

        # 입력
        layout.addWidget(QLabel("찾고자 하는 요소를 설명하세요"))
        self._ai_input = QPlainTextEdit()
        self._ai_input.setMaximumHeight(80)
        self._ai_input.setTabChangesFocus(True)
        self._ai_input.setAccessibleName("요소 설명")
        self._ai_input.setPlaceholderText(
            "예: 로그인 버튼, 이메일 입력창, 예매하기 링크..."
        )
        layout.addWidget(self._ai_input)

        # 생성 버튼
        btn_generate = make_button("XPath 생성", role="primary")
        layout.addWidget(btn_generate)

        # 결과 영역
        layout.addWidget(QLabel("추천 결과"))
        self._ai_result_text = QPlainTextEdit()
        self._ai_result_text.setReadOnly(True)
        self._ai_result_text.setObjectName("code")
        self._ai_result_text.setAccessibleName("추천 결과")
        layout.addWidget(self._ai_result_text)

        # 신뢰도 라벨
        self._ai_confidence_label = QLabel("")
        layout.addWidget(self._ai_confidence_label)

        def _apply_ai_result(result):
            self._ai_last_xpath = result.xpath or ""
            output = f"추천 XPath:\n{result.xpath}\n\n"
            if result.alternative_xpaths:
                output += (
                    "대안:\n"
                    + "\n".join(f"  - {x}" for x in result.alternative_xpaths)
                    + "\n\n"
                )
            output += f"설명:\n{result.explanation}"
            self._ai_result_text.setPlainText(output)
            btn_apply.setEnabled(bool(self._ai_last_xpath))

            conf = result.confidence * 100
            if conf >= 70:
                self._ai_confidence_label.setText(f"신뢰도: {conf:.0f}% (높음)")
                set_tone(self._ai_confidence_label, "success")
            elif conf >= 40:
                self._ai_confidence_label.setText(f"신뢰도: {conf:.0f}% (보통)")
                set_tone(self._ai_confidence_label, "warning")
            else:
                self._ai_confidence_label.setText(f"신뢰도: {conf:.0f}% (낮음)")
                set_tone(self._ai_confidence_label, "error")

        def _on_ai_generated(request_id: int, result):
            if request_id != self._ai_request_id:
                return
            _apply_ai_result(result)

        def _on_ai_failed(request_id: int, error: str):
            if request_id != self._ai_request_id:
                return
            self._ai_last_xpath = ""
            self._ai_result_text.setPlainText(f"생성 실패:\n{error}")
            self._ai_confidence_label.setText("")

        def _on_ai_worker_finished(worker):
            if self.ai_worker is worker:
                self.ai_worker = None
            btn_generate.setEnabled(True)

        def generate():
            with perf_span("ui.ai_generate_click"):
                desc = self._ai_input.toPlainText().strip()
                if not desc:
                    self._show_toast("설명을 입력하세요.", "warning")
                    return

                self._ai_request_id += 1
                request_id = self._ai_request_id

                if self.ai_worker and self.ai_worker.isRunning():
                    self.ai_worker.cancel()

                btn_generate.setEnabled(False)
                btn_apply.setEnabled(False)
                self._ai_last_xpath = ""
                self._ai_result_text.setPlainText("생성 중...")
                self._ai_confidence_label.setText("")

                worker = AIGenerateWorker(self.ai_assistant, desc, request_id)
                worker.generated.connect(_on_ai_generated)
                worker.failed.connect(_on_ai_failed)
                worker.finished.connect(lambda w=worker: _on_ai_worker_finished(w))
                self.ai_worker = worker
                worker.start()

        btn_generate.clicked.connect(generate)

        # 적용 버튼
        def apply_to_editor():
            if not self._ai_last_xpath:
                return
            self.input_xpath.setPlainText(self._ai_last_xpath)
            self.right_tabs.setCurrentIndex(0)
            self._show_toast("추천 XPath를 편집기에 적용했습니다.", "success")
            dialog.accept()

        btn_apply = make_button("편집기에 적용")
        # 결과가 없을 때 누르면 편집 중인 XPath가 지워지던 문제를 막는다.
        btn_apply.setEnabled(False)
        btn_apply.clicked.connect(apply_to_editor)

        btn_settings = make_button("API 설정", "settings")
        btn_settings.clicked.connect(lambda: self._configure_ai_api(dialog))

        btn_close = make_button("닫기")
        btn_close.clicked.connect(dialog.reject)
        layout.addLayout(dialog_footer(btn_close, btn_apply, left=[btn_settings]))
        self._ai_last_xpath = ""
        dialog.finished.connect(
            lambda _=None: (
                self.ai_worker.cancel()
                if self.ai_worker and self.ai_worker.isRunning()
                else None
            )
        )
        dialog.exec()

    def _configure_ai_api(self, parent_dialog):
        """AI API 설정 (Provider 지원)"""
        dialog = QDialog(parent_dialog)
        dialog.setWindowTitle("AI 설정")
        dialog.resize(400, 300)

        layout = QVBoxLayout(dialog)

        # Provider 선택
        form = QFormLayout()
        form.setSpacing(8)
        combo_provider = QComboBox()
        combo_provider.addItems(["openai", "gemini"])
        combo_provider.setCurrentText(self.ai_assistant._provider)
        form.addRow("AI 제공자", combo_provider)

        # API 키 입력
        input_key = QLineEdit()
        input_key.setEchoMode(QLineEdit.EchoMode.Password)
        if self.ai_assistant._provider == "openai":
            input_key.setText(self.ai_assistant._config.get("openai_api_key", ""))
        else:
            input_key.setText(self.ai_assistant._config.get("gemini_api_key", ""))
        form.addRow("API 키", input_key)

        # Model 입력
        input_model = QLineEdit()
        input_model.setText(self.ai_assistant._model)
        form.addRow("모델", input_model)
        layout.addLayout(form)

        # 힌트
        lbl_hint = QLabel(
            "앱 기본 OpenAI 모델: gpt-5.4\n"
            "예시 Gemini 모델: gemini-flash-latest, gemini-pro"
        )
        lbl_hint.setObjectName("info_label")
        layout.addWidget(lbl_hint)
        layout.addStretch()

        # Provider 변경 시 처리
        def on_provider_change(text):
            input_key.clear()
            if text == "openai":
                input_key.setText(self.ai_assistant._config.get("openai_api_key", ""))
                input_model.setText("gpt-5.4")
            else:
                input_key.setText(self.ai_assistant._config.get("gemini_api_key", ""))
                input_model.setText("gemini-flash-latest")

        combo_provider.currentTextChanged.connect(on_provider_change)

        # 버튼 레이아웃
        btn_save = make_button("저장", role="primary")

        def save():
            provider = combo_provider.currentText()
            key = input_key.text().strip()
            model = input_model.text().strip()

            if not key:
                self._show_toast("API 키를 입력하세요.", "warning")
                input_key.setFocus()
                return

            result = self.ai_assistant.configure(key, model, provider)
            if not result.ok:
                self._show_toast(result.message, "error")
                return

            if result.config_saved:
                self._show_toast(
                    f"{provider} 설정이 저장되었습니다. ({result.storage_source})",
                    "success",
                )
            else:
                self._show_toast(result.message, "warning", 5000)
            dialog.accept()

        btn_save.clicked.connect(save)

        btn_close = make_button("닫기")
        btn_close.clicked.connect(dialog.reject)
        layout.addLayout(dialog_footer(btn_close, btn_save))

        dialog.exec()

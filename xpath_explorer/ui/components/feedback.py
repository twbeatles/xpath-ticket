# -*- coding: utf-8 -*-
"""Toast, connection indicator, and empty-state widgets."""

import sys

from PySide6.QtCore import (
    QEasingCurve,
    QParallelAnimationGroup,
    QPoint,
    QPropertyAnimation,
    Qt,
    QTimer,
)
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QFrame,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

from xpath_explorer.ui.components.helpers import make_icon_button
from xpath_explorer.ui.theme import tokens
from xpath_explorer.ui.theme.icons import icon


def animations_enabled() -> bool:
    """Follow the Windows "애니메이션 효과" accessibility setting."""
    if sys.platform != "win32":
        return True
    try:
        import ctypes

        enabled = ctypes.c_int(1)
        spi_get_client_area_animation = 0x1042
        ctypes.windll.user32.SystemParametersInfoW(
            spi_get_client_area_animation, 0, ctypes.byref(enabled), 0
        )
        return bool(enabled.value)
    except Exception:
        return True


class ToastWidget(QFrame):
    """화면 상단 알림. 열려 있는 다이얼로그가 있으면 그 위에 표시한다."""

    BOTTOM_MARGIN = 96
    DURATION_MS = 180
    MIN_ERROR_MS = 6000

    ICONS = {
        "success": ("check", tokens.SUCCESS),
        "warning": ("alert", tokens.WARNING),
        "error": ("alert", tokens.ERROR),
        "info": ("info", tokens.ACCENT),
    }

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("toast_widget")
        self._home = parent
        self._pending = ("", "info", 3000)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 8, 8, 8)
        layout.setSpacing(8)

        self.lbl_icon = QLabel()
        layout.addWidget(self.lbl_icon)

        self.label = QLabel()
        self.label.setTextFormat(Qt.TextFormat.PlainText)
        self.label.setWordWrap(True)
        layout.addWidget(self.label, 1)

        self.btn_close = make_icon_button("x", "알림 닫기")
        self.btn_close.clicked.connect(self._close_toast)
        layout.addWidget(self.btn_close)

        self.hide()

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._start_fade_out)

        # 알림 직후 다이얼로그가 닫히는 경우가 있어, 닫힌 뒤의 창 상태로 위치를 정한다.
        self._present_timer = QTimer(self)
        self._present_timer.setSingleShot(True)
        self._present_timer.setInterval(0)
        self._present_timer.timeout.connect(self._present)

        self._animation = None

    def show_toast(self, message: str, toast_type: str = "info", duration: int = 3000):
        """duration이 0이면 자동으로 닫지 않는다. 오류는 읽을 시간을 더 준다."""
        if toast_type not in self.ICONS:
            toast_type = "info"
        if toast_type == "error" and duration > 0:
            duration = max(duration, self.MIN_ERROR_MS)
        self._pending = (message, toast_type, duration)
        self._present_timer.start()

    def _find_host(self):
        modal = QApplication.activeModalWidget()
        if isinstance(modal, QDialog) and not isinstance(modal, QMessageBox):
            if modal.isVisible() and modal.width() >= 360:
                return modal
        return self._home

    def _attach(self, host):
        if host is self.parentWidget():
            return
        self.setParent(host)
        if isinstance(host, QDialog):
            host.finished.connect(lambda _=0, h=host: self._detach_from(h))

    def _detach_from(self, host):
        if self.parentWidget() is host:
            self._timer.stop()
            self._stop_animation()
            self.hide()
            self.setParent(self._home)

    def _present(self):
        message, toast_type, duration = self._pending
        self._timer.stop()
        self._stop_animation()
        self._attach(self._find_host())

        icon_name, color = self.ICONS[toast_type]
        self.setStyleSheet(
            f"QFrame#toast_widget {{ background-color: {tokens.RAISED};"
            f" border: 1px solid {color}; border-radius: 8px; }}"
        )
        self.lbl_icon.setPixmap(icon(icon_name, color).pixmap(18, 18))
        self.label.setText(message)
        self.label.setAccessibleName(message)

        self._resize_to_host()
        self._update_position()
        self.show()
        self.raise_()
        self._animate(showing=True)
        if duration > 0:
            self._timer.start(duration)

    def _resize_to_host(self):
        parent = self.parentWidget()
        available = parent.width() - 32 if parent is not None else 560
        text_width = self.label.fontMetrics().horizontalAdvance(self.label.text())
        width = max(min(text_width + 100, 560, available), min(280, available))
        self.setFixedWidth(width)
        layout = self.layout()
        height = layout.heightForWidth(width) if layout is not None else -1
        self.setFixedHeight(max(height, self.minimumSizeHint().height()))

    def _update_position(self):
        """부모 창의 아래쪽 가운데로 이동. 도구 줄과 하단 버튼을 가리지 않는다."""
        parent = self.parentWidget()
        if parent is None:
            return
        y = parent.height() - self.height() - self.BOTTOM_MARGIN
        self.move((parent.width() - self.width()) // 2, max(8, y))

    def _animate(self, showing: bool):
        if not animations_enabled():
            if not showing:
                self.hide()
            return

        effect = QGraphicsOpacityEffect(self)
        effect.setOpacity(0.0 if showing else 1.0)
        self.setGraphicsEffect(effect)
        rest = self.pos()
        lowered = rest + QPoint(0, 8)
        curve = QEasingCurve.Type.OutCubic if showing else QEasingCurve.Type.InCubic

        group = QParallelAnimationGroup(self)
        fade = QPropertyAnimation(effect, b"opacity", group)
        fade.setStartValue(0.0 if showing else 1.0)
        fade.setEndValue(1.0 if showing else 0.0)
        slide = QPropertyAnimation(self, b"pos", group)
        slide.setStartValue(lowered if showing else rest)
        slide.setEndValue(rest if showing else lowered)
        for animation in (fade, slide):
            animation.setDuration(self.DURATION_MS)
            animation.setEasingCurve(curve)
            group.addAnimation(animation)
        group.finished.connect(self._on_shown if showing else self._on_hidden)
        self._animation = group
        group.start()

    def _stop_animation(self):
        if self._animation is not None:
            self._animation.stop()
            self._animation.deleteLater()
            self._animation = None
        self.setGraphicsEffect(None)  # type: ignore[arg-type]

    def _on_shown(self):
        self._stop_animation()

    def _on_hidden(self):
        self._stop_animation()
        self.hide()

    def _start_fade_out(self):
        self._stop_animation()
        self._animate(showing=False)

    def _close_toast(self):
        self._timer.stop()
        self._start_fade_out()


class StatusIndicator(QFrame):
    """연결 상태 점. 상태 문구와 함께 사용한다."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(10, 10)
        self._connected = False
        self._update_style()

    def set_connected(self, connected: bool):
        if self._connected != connected:
            self._connected = connected
            self._update_style()

    def is_connected(self) -> bool:
        return self._connected

    def _update_style(self):
        color = tokens.SUCCESS if self._connected else tokens.DISABLED
        self.setStyleSheet(
            f"QFrame {{ background-color: {color}; border: none; border-radius: 5px; }}"
        )


# 이전 이름 호환. 계속 깜빡이던 효과는 상태 정보를 더하지 않아 제거했다.
AnimatedStatusIndicator = StatusIndicator


class EmptyStateWidget(QFrame):
    """빈 화면 안내: 무엇이 비었는지와 다음에 할 일."""

    def __init__(
        self,
        title: str = "표시할 항목이 없습니다",
        message: str = "",
        action_text: str | None = None,
        parent=None,
    ):
        super().__init__(parent)
        self.setObjectName("empty_state_widget")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 24, 16, 24)
        layout.setSpacing(8)
        layout.addStretch()

        self.lbl_title = QLabel(title)
        self.lbl_title.setObjectName("empty_title")
        self.lbl_message = QLabel(message)
        self.lbl_message.setProperty("tone", "muted")
        for label in (self.lbl_title, self.lbl_message):
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            label.setWordWrap(True)
            layout.addWidget(label)

        self.btn_action = QPushButton(action_text or "")
        self.btn_action.setVisible(bool(action_text))
        layout.addWidget(self.btn_action, 0, Qt.AlignmentFlag.AlignCenter)
        layout.addStretch()

    def set_content(self, title: str, message: str, action_text: str = ""):
        self.lbl_title.setText(title)
        self.lbl_message.setText(message)
        self.btn_action.setText(action_text)
        self.btn_action.setVisible(bool(action_text))

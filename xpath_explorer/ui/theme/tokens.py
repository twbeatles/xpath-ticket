# -*- coding: utf-8 -*-
"""Color tokens (Catppuccin Mocha). UI code must not hard-code colors."""

WINDOW = "#181825"
PANEL = "#1e1e2e"
RAISED = "#313244"
RAISED_HOVER = "#45475a"
SELECTION = "#33415e"
ROW_ALT = "#222233"

LINE = "#313244"
CONTROL_BORDER = "#6c7086"

TEXT = "#cdd6f4"
MUTED = "#a6adc8"
PLACEHOLDER = "#9399b2"
DISABLED = "#7f849c"
ON_ACCENT = "#11111b"

ACCENT = "#89b4fa"
ACCENT_HOVER = "#b4befe"
ACCENT_PRESSED = "#74c7ec"
PICKER = "#cba6f7"
PICKER_HOVER = "#dcc2fa"

SUCCESS = "#a6e3a1"
WARNING = "#fab387"
ERROR = "#f38ba8"

# set_tone()에서 쓰는 이름 -> 글자색
TONES = {
    "default": TEXT,
    "muted": MUTED,
    "info": ACCENT,
    "success": SUCCESS,
    "warning": WARNING,
    "error": ERROR,
}

DEFAULT_FONT_PX = 14
MIN_FONT_PX = 10
MAX_FONT_PX = 24

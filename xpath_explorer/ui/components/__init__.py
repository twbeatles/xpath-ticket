# -*- coding: utf-8 -*-
"""Split UI widget components."""

from xpath_explorer.qt_compat import QT_AVAILABLE

# helpers는 Qt가 없는 환경에서도 가져올 수 있어야 하므로 위젯만 조건부로 불러온다.
if QT_AVAILABLE:
    from xpath_explorer.ui.components.feedback import (
        AnimatedStatusIndicator,
        EmptyStateWidget,
        StatusIndicator,
        ToastWidget,
    )
    from xpath_explorer.ui.components.inputs import (
        ModernSearchInput,
        NoWheelComboBox,
        NoWheelDoubleSpinBox,
        NoWheelSpinBox,
    )

__all__ = [
    "NoWheelComboBox",
    "NoWheelSpinBox",
    "NoWheelDoubleSpinBox",
    "ModernSearchInput",
    "ToastWidget",
    "StatusIndicator",
    "AnimatedStatusIndicator",
    "EmptyStateWidget",
]

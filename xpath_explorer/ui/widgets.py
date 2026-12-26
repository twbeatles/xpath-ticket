# -*- coding: utf-8 -*-
"""Compatibility facade for split UI widgets."""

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

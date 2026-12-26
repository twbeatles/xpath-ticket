# -*- coding: utf-8 -*-
"""Application stylesheet, generated from tokens and the UI font size.

Qt gives later rules priority when specificity is equal, so the transparent
``QWidget`` base rule must stay above every surface rule.
"""

from xpath_explorer.qt_compat import QT_AVAILABLE
from xpath_explorer.ui.theme import tokens as t

if QT_AVAILABLE:
    # :/xpath_theme/*.svg 등록 (theme/assets/style_assets.qrc 에서 생성)
    from xpath_explorer.ui.theme import style_assets_rc  # noqa: F401


def clamp_font_px(size: int) -> int:
    return max(t.MIN_FONT_PX, min(int(size), t.MAX_FONT_PX))


def build_style(font_px: int = t.DEFAULT_FONT_PX) -> str:
    base = clamp_font_px(font_px)
    small = max(t.MIN_FONT_PX, base - 1)
    title = round(base * 1.2)
    # 글꼴이 커지면 체크박스 등 고정 크기 부품도 함께 커진다.
    box = round(base * 1.15)

    return f"""
* {{
    font-family: 'Pretendard', 'Segoe UI', 'Malgun Gothic', sans-serif;
    font-size: {base}px;
}}
QWidget {{ background-color: transparent; color: {t.TEXT}; }}

/* Surfaces */
QMainWindow, QDialog, QWidget#app_root {{ background-color: {t.WINDOW}; }}
QScrollArea {{ border: none; }}
QSplitter::handle {{ background-color: {t.LINE}; }}
QSplitter::handle:horizontal {{ width: 1px; margin: 0 6px; }}
QSplitter::handle:hover {{ background-color: {t.ACCENT}; }}
QFrame#separator {{
    background-color: {t.RAISED_HOVER};
    border: none; min-width: 1px; max-width: 1px; margin: 5px 4px;
}}
QFrame#footer {{ border: none; border-top: 1px solid {t.LINE}; }}

/* Tabs */
QTabWidget::pane {{ border: none; border-top: 1px solid {t.LINE}; }}
QTabBar {{ qproperty-drawBase: 0; }}
QTabBar::tab {{
    color: {t.MUTED};
    padding: 8px 14px;
    border: none;
    border-bottom: 2px solid transparent;
}}
QTabBar::tab:selected {{ color: {t.TEXT}; border-bottom-color: {t.ACCENT}; }}
QTabBar::tab:hover:!selected {{ color: {t.TEXT}; background-color: {t.RAISED}; }}
QTabBar::tab:focus {{ background-color: {t.RAISED}; }}

/* Sections */
QGroupBox {{
    background-color: {t.PANEL};
    border: 1px solid {t.LINE};
    border-radius: 8px;
    margin-top: {base + 12}px;
    padding: 10px;
    font-weight: 600;
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    subcontrol-position: top left;
    padding: 0 2px 4px 2px;
    color: {t.TEXT};
}}

/* Inputs */
QLineEdit, QPlainTextEdit, QTextEdit, QComboBox, QSpinBox, QDoubleSpinBox {{
    background-color: {t.WINDOW};
    border: 1px solid {t.CONTROL_BORDER};
    border-radius: 6px;
    padding: 5px 8px;
    color: {t.TEXT};
    placeholder-text-color: {t.PLACEHOLDER};
    selection-background-color: {t.ACCENT};
    selection-color: {t.ON_ACCENT};
}}
QLineEdit:hover, QPlainTextEdit:hover, QTextEdit:hover, QComboBox:hover,
QSpinBox:hover, QDoubleSpinBox:hover {{ border-color: {t.MUTED}; }}
QLineEdit:focus, QPlainTextEdit:focus, QTextEdit:focus, QComboBox:focus,
QSpinBox:focus, QDoubleSpinBox:focus {{ border-color: {t.ACCENT}; }}
QLineEdit:disabled, QPlainTextEdit:disabled, QComboBox:disabled,
QSpinBox:disabled {{ color: {t.DISABLED}; border-color: {t.RAISED_HOVER}; }}
QPlainTextEdit#code, QTextEdit#code {{
    font-family: 'Cascadia Mono', 'Consolas', 'Malgun Gothic', monospace;
}}

QComboBox {{ padding-right: 24px; }}
QComboBox::drop-down {{ border: none; width: 24px; }}
QComboBox::down-arrow {{
    image: url(:/xpath_theme/chevron-down.svg); width: 12px; height: 12px;
}}
QComboBox QLineEdit {{ border: none; padding: 0; }}
QComboBox QAbstractItemView {{
    background-color: {t.PANEL};
    border: 1px solid {t.CONTROL_BORDER};
    color: {t.TEXT};
    selection-background-color: {t.SELECTION};
    selection-color: {t.TEXT};
    outline: none;
}}
QComboBox QAbstractItemView::item {{ padding: 5px 8px; }}
QSpinBox::up-button, QSpinBox::down-button,
QDoubleSpinBox::up-button, QDoubleSpinBox::down-button {{
    border: none; width: 18px;
}}
QSpinBox::up-arrow, QDoubleSpinBox::up-arrow {{
    image: url(:/xpath_theme/chevron-up.svg); width: 10px; height: 10px;
}}
QSpinBox::down-arrow, QDoubleSpinBox::down-arrow {{
    image: url(:/xpath_theme/chevron-down.svg); width: 10px; height: 10px;
}}

QCheckBox {{ spacing: 7px; padding: 2px; border-radius: 4px; }}
QCheckBox::indicator {{
    width: {box}px; height: {box}px;
    border: 1px solid {t.CONTROL_BORDER};
    border-radius: 4px;
    background-color: {t.WINDOW};
}}
QCheckBox::indicator:hover, QCheckBox::indicator:focus {{
    border-color: {t.ACCENT};
}}
QCheckBox::indicator:checked {{
    background-color: {t.ACCENT};
    border-color: {t.ACCENT};
    image: url(:/xpath_theme/check.svg);
}}
QCheckBox:focus {{ background-color: {t.RAISED}; }}

/* Buttons */
QPushButton, QToolButton {{
    background-color: {t.RAISED};
    border: 1px solid {t.RAISED_HOVER};
    border-radius: 6px;
    padding: 5px 12px;
    color: {t.TEXT};
}}
QPushButton:hover, QToolButton:hover {{ background-color: {t.RAISED_HOVER}; }}
QPushButton:pressed, QToolButton:pressed {{ background-color: {t.WINDOW}; }}
QPushButton:focus, QToolButton:focus {{ border-color: {t.ACCENT}; }}
QPushButton:disabled, QToolButton:disabled {{
    background-color: {t.PANEL}; color: {t.DISABLED}; border-color: {t.LINE};
}}
QToolButton::menu-indicator {{
    image: url(:/xpath_theme/chevron-down.svg);
    subcontrol-origin: padding; subcontrol-position: center right;
    width: 10px; height: 10px; right: 6px;
}}
QToolButton#menu_button {{ padding-right: 22px; }}

QPushButton#primary, QPushButton#picker {{
    color: {t.ON_ACCENT}; font-weight: 600;
}}
QPushButton#primary {{ background-color: {t.ACCENT}; border-color: {t.ACCENT}; }}
QPushButton#primary:hover {{ background-color: {t.ACCENT_HOVER}; }}
QPushButton#primary:pressed {{ background-color: {t.ACCENT_PRESSED}; }}
QPushButton#picker {{
    background-color: {t.PICKER}; border-color: {t.PICKER}; padding: 9px 12px;
}}
QPushButton#picker:hover {{ background-color: {t.PICKER_HOVER}; }}
QPushButton#primary:focus, QPushButton#picker:focus {{ border-color: {t.TEXT}; }}
QPushButton#primary:disabled, QPushButton#picker:disabled {{
    background-color: {t.PANEL}; color: {t.DISABLED}; border-color: {t.LINE};
}}
QPushButton#danger {{ color: {t.ERROR}; }}
QPushButton#icon_btn {{
    background-color: transparent; border-color: transparent; padding: 5px;
}}
QPushButton#icon_btn:hover {{ background-color: {t.RAISED_HOVER}; }}
QPushButton#icon_btn:focus {{ border-color: {t.ACCENT}; }}
QPushButton#row_btn {{ padding: 1px 8px; margin: 2px; }}

/* Tables and lists */
QTableView, QListWidget {{
    background-color: {t.PANEL};
    alternate-background-color: {t.ROW_ALT};
    border: 1px solid {t.LINE};
    border-radius: 6px;
    gridline-color: {t.LINE};
    selection-background-color: {t.SELECTION};
    selection-color: {t.TEXT};
    outline: none;
}}
QTableView:focus, QListWidget:focus {{ border-color: {t.ACCENT}; }}
QTableView::item, QListWidget::item {{ padding: 4px 6px; }}
QTableView::item:hover:!selected, QListWidget::item:hover:!selected {{
    background-color: {t.RAISED};
}}
QTableView::item:selected, QListWidget::item:selected {{
    background-color: {t.SELECTION}; color: {t.TEXT};
}}
QHeaderView {{ background-color: {t.PANEL}; }}
QHeaderView::section {{
    background-color: {t.PANEL};
    color: {t.MUTED};
    padding: 6px;
    border: none;
    border-bottom: 1px solid {t.RAISED_HOVER};
    font-size: {small}px;
    font-weight: 600;
}}
QTableCornerButton::section {{ background-color: {t.PANEL}; border: none; }}

/* Scrollbars */
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 0; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 0; }}
QScrollBar::handle {{ background-color: {t.CONTROL_BORDER}; border-radius: 4px; }}
QScrollBar::handle:vertical {{ min-height: 32px; margin: 1px; }}
QScrollBar::handle:horizontal {{ min-width: 32px; margin: 1px; }}
QScrollBar::handle:hover {{ background-color: {t.MUTED}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}

/* Menus */
QMenuBar {{ background-color: {t.WINDOW}; border-bottom: 1px solid {t.LINE}; }}
QMenuBar::item {{ padding: 6px 10px; }}
QMenuBar::item:selected {{ background-color: {t.RAISED}; }}
QMenu {{
    background-color: {t.PANEL};
    border: 1px solid {t.CONTROL_BORDER};
    padding: 4px;
}}
QMenu::item {{ padding: 6px 24px 6px 12px; border-radius: 4px; }}
QMenu::item:selected {{ background-color: {t.SELECTION}; color: {t.TEXT}; }}
QMenu::item:disabled {{ color: {t.DISABLED}; }}
QMenu::separator {{ height: 1px; background-color: {t.LINE}; margin: 4px 8px; }}

/* Labels and feedback */
QLabel#title {{ font-size: {title}px; font-weight: 700; }}
QLabel#empty_title {{ font-weight: 600; }}
QLabel#summary {{ font-weight: 600; padding: 4px 0; }}
QLabel#info_label {{ color: {t.MUTED}; font-size: {small}px; }}
QLabel[tone="muted"] {{ color: {t.MUTED}; }}
QLabel[tone="info"] {{ color: {t.ACCENT}; }}
QLabel[tone="success"] {{ color: {t.SUCCESS}; }}
QLabel[tone="warning"] {{ color: {t.WARNING}; }}
QLabel[tone="error"] {{ color: {t.ERROR}; }}
QTextEdit[tone="success"] {{ border-color: {t.SUCCESS}; }}
QTextEdit[tone="error"] {{ border-color: {t.ERROR}; }}

QProgressBar {{
    border: none; border-radius: 3px;
    background-color: {t.RAISED};
    min-height: 6px; max-height: 6px;
}}
QProgressBar::chunk {{ background-color: {t.ACCENT}; border-radius: 3px; }}
QToolTip {{
    background-color: {t.PANEL};
    border: 1px solid {t.CONTROL_BORDER};
    color: {t.TEXT};
    padding: 5px 8px;
}}
QDialogButtonBox QPushButton {{ min-width: 72px; }}
"""


STYLE = build_style()

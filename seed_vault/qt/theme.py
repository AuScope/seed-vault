"""Application look: black text on plain white, whatever the desktop theme is."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication

WHITE, BLACK = "#ffffff", "#000000"
BORDER = "#c4c4c4"       # lines and widget outlines
SELECTED = "#e4e4e4"     # selected rows / text
DISABLED = "#8a8a8a"
ERROR = "#b00020"
WARNING = "#8a4b00"

STYLESHEET = f"""
QPushButton {{ background: {WHITE}; border: 1px solid {BORDER}; border-radius: 3px; padding: 4px 10px; }}
QPushButton:hover {{ border-color: {BLACK}; }}
QPushButton:pressed {{ background: {SELECTED}; }}
QPushButton:disabled {{ color: {DISABLED}; }}
QPushButton[primary="true"] {{ border-color: {BLACK}; font-weight: bold; }}
QPushButton[primary="true"]:disabled {{ border-color: {BORDER}; }}
QTabBar::tab {{ background: {WHITE}; border: none; border-bottom: 2px solid transparent; padding: 6px 14px; }}
QTabBar::tab:hover {{ border-bottom-color: {BORDER}; }}
QTabBar::tab:selected {{ border-bottom-color: {BLACK}; font-weight: bold; }}
QTabWidget::pane {{ border: none; border-top: 1px solid {BORDER}; }}
QHeaderView::section {{ background: {WHITE}; border: none; border-right: 1px solid {BORDER};
                        border-bottom: 1px solid {BORDER}; padding: 3px 5px; }}
QTableView QTableCornerButton::section {{ background: {WHITE}; border: none; }}
QScrollArea {{ border: none; }}
QSplitter::handle {{ background: {WHITE}; }}
QFrame[frameShape="4"] {{ border: none; background: {BORDER}; max-height: 1px; }}
QToolTip {{ background: {WHITE}; color: {BLACK}; border: 1px solid {BORDER}; }}
"""


def apply_theme(app: QApplication) -> None:
    app.setStyle("Fusion")
    hints = app.styleHints()
    if hasattr(hints, "setColorScheme"):    # Qt >= 6.8: ignore a dark desktop theme
        hints.setColorScheme(Qt.ColorScheme.Light)

    pal = QPalette()
    for role, color in (
        (QPalette.Window, WHITE), (QPalette.Base, WHITE), (QPalette.AlternateBase, WHITE),
        (QPalette.Button, WHITE), (QPalette.ToolTipBase, WHITE), (QPalette.Light, WHITE),
        (QPalette.Midlight, "#f0f0f0"), (QPalette.Mid, BORDER), (QPalette.Dark, "#9a9a9a"),
        (QPalette.WindowText, BLACK), (QPalette.Text, BLACK), (QPalette.ButtonText, BLACK),
        (QPalette.ToolTipText, BLACK), (QPalette.BrightText, BLACK),
        (QPalette.Link, BLACK), (QPalette.LinkVisited, BLACK),
        (QPalette.Highlight, SELECTED), (QPalette.HighlightedText, BLACK),
        (QPalette.PlaceholderText, DISABLED),
    ):
        pal.setColor(role, QColor(color))
    for role in (QPalette.WindowText, QPalette.Text, QPalette.ButtonText, QPalette.HighlightedText):
        pal.setColor(QPalette.Disabled, role, QColor(DISABLED))
    app.setPalette(pal)
    app.setStyleSheet(STYLESHEET)

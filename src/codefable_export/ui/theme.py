import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

ASSETS = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[3])) / "assets"
paths = {
    "folder": "M3 6 Q3 4 5 4 H10 L12 7 H20 Q22 7 22 9 V18 Q22 20 20 20 H5 Q3 20 3 18 Z M3 10 H22",
    "file": "M6 3 H14 L19 8 V21 H6 Z M14 3 V8 H19 M9 14 H16 M12.5 10.5 V17.5",
    "upload": "M12 16 V3 M6 9 L12 3 L18 9 M3 15 V20 H21 V15",
    "time": "M3 12 A9 9 0 1 0 6 5 L3 8 M3 3 V8 H8 M12 7 V12 L16 14",
    "settings": "M3 7 H8 M12 7 H21 M3 17 H13 M17 17 H21 M8 7 a2 2 0 1 0 4 0 a2 2 0 1 0 -4 0 M13 17 a2 2 0 1 0 4 0 a2 2 0 1 0 -4 0",
    "play": "M4 4 H20 Q22 4 22 6 V18 Q22 20 20 20 H4 Q2 20 2 18 V6 Q2 4 4 4 M10 8 L16 12 L10 16 Z",
    "export": "M10 14 L21 3 M13 3 H21 V11 M10 4 H4 V20 H20 V14",
}


def icon(key: str, color: str) -> QIcon:
    pix = QPixmap(64, 64)
    pix.fill(Qt.GlobalColor.transparent)
    paint = QPainter(pix)
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path stroke="{color}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" fill="none" d="{paths[key]}"/></svg>'
    QSvgRenderer(svg.encode()).render(paint)
    paint.end()
    return QIcon(pix)


def style(dark: bool) -> str:
    bg, card, ink, sub, border, tint, accent, good, bad = (
        (
            "#0D111A",
            "#161D29",
            "#F4F4F0",
            "#BBC5D8",
            "#344156",
            "#1B2B4A",
            "#90B6FF",
            "#64DEB3",
            "#FF9E92",
        )
        if dark
        else (
            "#F4F5F8",
            "#FFFFFF",
            "#050608",
            "#536178",
            "#DCE1EA",
            "#EEF4FF",
            "#0048F7",
            "#087554",
            "#AC3127",
        )
    )
    return f"""
 QWidget {{font: 14px 'Segoe UI';color:{ink};background:transparent;}}
 QDialog,QMessageBox,QMenu,QAbstractItemView,QComboBox QAbstractItemView {{background:{card};}}
 #base,QScrollArea {{background:{bg};border:none;}}
 #card,#bar {{background:{card};border:1px solid {border};border-radius:14px;}}
 #bar {{border-radius:0;}}
 QLabel#brand {{font-size:22px;font-weight:700;}}
 QLabel#title {{font-size:18px;font-weight:650;}}
 QLabel#sub,QCheckBox#sub {{color:{sub};font-size:13px;}}
 QLabel#badge {{background:{tint};color:{accent};border-radius:8px;padding:4px 8px;font-weight:600;}}
 QPushButton,QComboBox,QLineEdit,QSpinBox {{background:{card};border:1px solid {border};border-radius:8px;padding:7px 10px;min-height:20px;}}
 QPushButton {{font-weight:600;}}
 QPushButton:hover,QMenu::item:selected {{background:{tint};color:{accent};}}
 QPushButton#plain {{border:none;background:transparent;color:{accent};}}
 QPushButton#primary {{color:white;background:#0048F7;border:1px solid #0048F7;}}
 QPushButton#primary:hover {{background:#013ACC;}}
 QPushButton:disabled {{background:{border};color:{sub};border-color:{border};}}
 #drop {{background:{tint};border:1px dashed {accent};border-radius:10px;}}
 QCheckBox {{spacing:7px;}}
 QCheckBox::indicator,QTableWidget::indicator {{width:15px;height:15px;border:1px solid {sub};border-radius:4px;background:{card};}}
 QCheckBox::indicator:checked,QTableWidget::indicator:checked {{background:#0048F7;image:url("{(ASSETS / "check.svg").as_posix()}");border-color:#0048F7;}}
 QComboBox::drop-down {{border:0;width:28px;}}
 QComboBox::down-arrow {{image:url("{(ASSETS / "down.svg").as_posix()}");width:16px;height:16px;}}
 QPushButton#primary:disabled {{background:{border};border-color:{border};color:{sub};}}
 QTableWidget {{border:none;selection-background-color:{tint};selection-color:{ink};}}
 QTableWidget::item {{border-bottom:1px solid {border};padding:4px;}}
 QHeaderView::section {{background:{bg};color:{sub};font-size:12px;font-weight:600;border:none;padding:7px 4px;}}
 QProgressBar {{border:none;background:{border};border-radius:3px;max-height:6px;}}
 QProgressBar::chunk {{background:#0048F7;border-radius:3px;}}
 QMenu::item {{padding:8px 16px;}}
 QToolTip {{background:{card};color:{ink};border:1px solid {border};}}
 QPushButton:focus,QLineEdit:focus,QComboBox:focus,QTableWidget:focus,QCheckBox:focus {{border:2px solid {accent};}}
 QLabel#good {{color:{good};}} QLabel#bad {{color:{bad};}}
 """

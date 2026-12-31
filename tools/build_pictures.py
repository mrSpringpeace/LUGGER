"""Nakreslí ikonu a obrázky do manuálu a README. Obrázky okna vznikají z běžícího programu."""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts")

from PySide6.QtCore import QPointF, QRectF, Qt  # noqa: E402
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPainterPath, QPen  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402


def icon() -> None:
    image = QImage(256, 256, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)
    p = QPainter(image)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#1b5da6"))
    p.drawRoundedRect(QRectF(8, 8, 240, 240), 48, 48)
    lug = QPainterPath(QPointF(40, 72))
    lug.lineTo(152, 72)
    lug.arcTo(QRectF(96, 72, 112, 112), 90, -180)
    lug.lineTo(40, 184)
    lug.closeSubpath()
    lug.addEllipse(QPointF(152, 128), 27, 27)
    p.setBrush(QColor("white"))
    p.drawPath(lug)
    pen = QPen(QColor("#8fc0f2"), 6)
    pen.setCapStyle(Qt.PenCapStyle.FlatCap)
    pen.setDashPattern([5, 1.2, 2, 1.2])
    p.setPen(pen)
    p.drawLine(QPointF(24, 128), QPointF(234, 128))
    p.end()
    data = ROOT / "lugger" / "data"
    image.save(str(data / "icon.png"))
    image.save(str(data / "icon.ico"), "ICO")


def windows(app: QApplication) -> None:
    from lugger.gui.main_window import EXAMPLE_DIR, MainWindow
    from lugger.gui.settings import Settings
    docs = ROOT / "docs" / "images"
    docs.mkdir(parents=True, exist_ok=True)
    for lang in ("cs", "en"):
        Settings().set("language", lang)
        Settings().set("theme", "light")
        window = MainWindow()
        window.resize(1440, 900)
        window.show()
        window.open_example(EXAMPLE_DIR / "load_cases.lug")
        window.session.select(1)
        app.processEvents()
        folder = ROOT / "lugger" / "data" / "manual" / lang
        window.grab().save(str(folder / "window.png"))
        if lang == "en":
            window.grab().save(str(docs / "window.png"))
        window.tabs.setCurrentIndex(1)
        window.charts.chart.setCurrentIndex(3)
        app.processEvents()
        window.charts.grab().save(str(folder / "curves.png"))
        window.session.history.mark_saved()
        window.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as config:
        os.environ["LUGGER_CONFIG"] = config
        application = QApplication([])
        application.setStyle("Fusion")
        application.setFont(QFont("Segoe UI", 9))
        icon()
        windows(application)

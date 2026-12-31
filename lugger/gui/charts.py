"""Návrhové křivky s vyznačeným místem odečtu. Kreslí se i do protokolu."""
from __future__ import annotations

import math
from dataclasses import dataclass

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import QHBoxLayout, QSizePolicy, QVBoxLayout, QWidget

from ..calc import curves
from ..calc.lug import Strength
from ..i18n import tr
from ..labels import curve_name
from ..model.project import Lug
from .drawing import _font
from .fields import ChoiceBox
from .session import Session

CHARTS = {"kbr": "k_br: smyk a otlačení", "kt": "k_t: tah v oslabeném průřezu", "C": "C: mez kluzu oka",
          "ktr": "k_tr: příčné zatížení", "gamma": "γ: rozložení otlačení na čepu"}


def source_texts() -> list[str]:
    return list(CHARTS.values())


@dataclass(frozen=True)
class Plot:
    x_title: str
    y_title: str
    x_range: tuple[float, float]
    y_range: tuple[float, float]
    steps: tuple[float, float]
    lines: list[tuple[str, list, bool]]           # popis, body, zvýrazněná
    dashed: list[tuple[str, list]]
    points: list[tuple[str, float, float]]        # popis, x, y


def make_plot(name: str, session: Session, which: str) -> Plot:
    data = curves.DATA
    result = session.result
    lug: Lug = getattr(session.project, which)
    strength: Strength | None = getattr(result, which) if result else None
    points: list[tuple[str, float, float]] = []

    def point(text: str, x: float | None, y: float | None) -> None:
        if x is not None and y is not None:
            points.append((text, x, y))
    if name == "kbr":
        ratio = strength.hole / lug.thickness if strength else None
        lines = [(k, v, False) for k, v in data["kbr"].items()]
        if strength and strength.kbr is not None:
            grid = [0.5 + 0.05 * i for i in range(71)]
            at = max(ratio or 2, 2)
            lines.append((f"D/t = {ratio:.2f}", [(a, curves.across_t_d(a, at, data["kbr"])) for a in grid], True))
            point("k_br", lug.edge / strength.hole, strength.kbr)
        return Plot("a/D", "k_br", (0.5, 4), (0, 3), (0.5, 0.5), lines, [("A", data["kbr_A"]), ("B", data["kbr_B"])], points)
    if name == "kt":
        chosen = strength.kt_curve if strength else None
        if strength:
            point("k_t", strength.width_ratio, strength.kt)
        return Plot("W/D", "k_t", (1, 5), (0, 1.1), (0.5, 0.2), [(k, v, k == chosen) for k, v in data["kt"].items()], [], points)
    if name == "C":
        if strength:
            point("C", strength.yield_x, strength.yield_factor)
        return Plot("(Pu)min / (Abr·Ftu)", "C", (0, 3), (0, 1.2), (0.5, 0.2), [("", data["C"], True)], [], points)
    if name == "gamma":
        case = session.case_result
        lines = [(k, v, False) for k, v in data["gamma"].items()]
        lines.append(("≥ 0.55", [(0, 0), (2, 1)], False))
        if case and case.gamma:
            x, r, value = case.gamma
            grid = [0.02 * i for i in range(1, 101)]
            lines.append((f"r = {r:.2f}", [(g, curves.gamma(g, r).value) for g in grid], True))
            point("γ", x, value)
        return Plot("(Pu)min / (D·t2·Ftu)", "γ", (0, 2), (0, 1.1), (0.2, 0.2), lines, [], points)
    chosen = strength.ktru_curve if strength else None
    lines = [(curve_name(k), v, k == chosen) for k, v in data["ktru"].items()]
    lines.append(("k_try", data["ktry"], True))
    if strength:
        if chosen == "steel" and strength.ktru is not None:
            ftu = lug.material.tension("L")
            lines.append((curve_name("steel"), [(x, curves.ktru_steel(ftu, x).value) for x in (0.05 * i for i in range(29))], True))
        point("k_tru", strength.shape, strength.ktru)
        point("k_try", strength.shape, strength.ktry)
    return Plot("Aav / Abr", "k_tru, k_try", (0, 1.4), (0, 1.8), (0.2, 0.2), lines, [(tr("konzola"), data["cantilever"])], points)


def paint_chart(p: QPainter, area: QRectF, plot: Plot, colors: dict, text: int = 12) -> None:
    p.fillRect(area, QColor(colors["canvas"]))
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setFont(_font(text))
    metrics = p.fontMetrics()
    # v malém grafu by dlouhé popisky nezvýrazněných křivek sebraly místo křivkám
    named = {t for t, _, chosen in plot.lines if chosen or len(t) <= 6 or area.width() > 420}
    labels = max((metrics.horizontalAdvance(t) for t in [*named, *(d[0] for d in plot.dashed)]), default=0)
    box = area.adjusted(text * 4.2, text * 2.2, -labels - 16, -text * 3.4)
    (x0, x1), (y0, y1) = plot.x_range, plot.y_range

    def at(x: float, y: float) -> QPointF:
        return QPointF(box.left() + (x - x0) / (x1 - x0) * box.width(), box.bottom() - (y - y0) / (y1 - y0) * box.height())
    for vertical, (low, high), step in ((True, plot.x_range, plot.steps[0]), (False, plot.y_range, plot.steps[1])):
        room = (box.width() if vertical else box.height()) * step / (high - low)
        every = math.ceil((metrics.horizontalAdvance("0.55") if vertical else text) / max(room, 1))
        for i in range(int((high - low) / step + 1e-6) + 1):
            value = low + i * step
            a, b = (at(value, y0), at(value, y1)) if vertical else (at(x0, value), at(x1, value))
            p.setPen(QPen(QColor(colors["grid"]), 1))
            p.drawLine(a, b)
            p.setPen(QColor(colors["dim"]))
            spot = QRectF(a.x() - 30, a.y() + 4, 60, text * 1.5) if vertical else QRectF(a.x() - 58, a.y() - text, 52, text * 2)
            if i % every == 0:
                p.drawText(spot, Qt.AlignmentFlag.AlignHCenter if vertical
                           else Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, f"{value:.4g}")
    p.setPen(QPen(QColor(colors["axes"]), 1.2))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawRect(box)
    p.setPen(QColor(colors["line"]))
    p.drawText(QRectF(box.left(), box.bottom() + text * 1.7, box.width(), text * 1.6), Qt.AlignmentFlag.AlignCenter, plot.x_title)
    p.drawText(QPointF(area.left() + 6, box.top() - text * 0.8), plot.y_title)

    ends: list[tuple[float, str, bool]] = []
    p.save()
    p.setClipRect(box.adjusted(-1, -1, 1, 1))
    ordered = sorted(plot.lines, key=lambda item: item[2])
    for name, line, chosen in ordered:
        p.setPen(QPen(QColor(colors["chosen" if chosen else "curve"]), 2.2 if chosen else 1.1))
        p.drawPolyline(QPolygonF([at(*q) for q in line]))
        ends.append((at(x1, curves.line(line, x1)).y(), name, chosen))
    for _name, line in plot.dashed:
        p.setPen(QPen(QColor(colors["curve"]), 1.3, Qt.PenStyle.DashLine))
        p.drawPolyline(QPolygonF([at(*q) for q in line]))
    p.restore()
    for name, line in plot.dashed:
        p.setPen(QColor(colors["dim"]))
        p.drawText(at(*line[-1]) + QPointF(4, 4), name)
    # popisky vpravo se nesmějí překrývat: zvýrazněné mají přednost
    taken: list[float] = []
    for y, name, chosen in sorted(ends, key=lambda e: not e[2]):
        y = min(max(y, box.top()), box.bottom())
        if name in named and name and all(abs(y - t) > text * 0.95 for t in taken):
            taken.append(y)
            p.setPen(QColor(colors["chosen" if chosen else "dim"]))
            p.drawText(QPointF(box.right() + 6, y + text * 0.35), name)
    for name, x, y in plot.points:
        outside = not x0 <= x <= x1
        spot = at(min(max(x, x0), x1), min(max(y, y0), y1))
        p.setPen(QPen(QColor(colors["point"]), 1, Qt.PenStyle.DashLine))
        p.drawLine(spot, QPointF(spot.x(), box.bottom()))
        p.drawLine(spot, QPointF(box.left(), spot.y()))
        p.setPen(QPen(QColor(colors["canvas"]), 1.5))
        p.setBrush(QColor(colors["point"]))
        p.drawEllipse(spot, 5, 5)
        p.setFont(_font(text, True))
        words = f"{name} = {y:.3f}" + (f"  ({plot.x_title} = {x:.2f})" if outside else "")
        size = p.fontMetrics().horizontalAdvance(words) + 8
        left = spot.x() + 9 if spot.x() + 9 + size < box.right() else spot.x() - 9 - size
        tag = QRectF(left, spot.y() - text * 1.9, size, text * 1.6)
        p.fillRect(tag, QColor(colors["canvas"]))
        p.setPen(QColor(colors["point"]))
        p.drawText(tag, Qt.AlignmentFlag.AlignCenter, words)
        p.setFont(_font(text))


class ChartCanvas(QWidget):
    def __init__(self, session: Session, colors: dict):
        super().__init__()
        self.session, self.colors = session, colors
        self.name, self.which = "kbr", "lug"
        self.setMinimumSize(420, 320)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        paint_chart(p, QRectF(self.rect()), make_plot(self.name, self.session, self.which), self.colors)
        p.end()


class ChartView(QWidget):
    """Výběr grafu a oka nad plochou s křivkami."""

    def __init__(self, session: Session, colors: dict):
        super().__init__()
        self.canvas = ChartCanvas(session, colors)
        self.chart, self.member = ChoiceBox(), ChoiceBox()
        for key, label in CHARTS.items():
            self.chart.addItem(tr(label), key)
        for key, label in (("lug", tr("Vnitřní oko")), ("clevis", tr("Rameno vidlice"))):
            self.member.addItem(label, key)
        for box in (self.chart, self.member):
            box.currentIndexChanged.connect(self._pick)
        row = QHBoxLayout()
        row.setContentsMargins(8, 6, 8, 2)
        row.addWidget(self.chart, 1)
        row.addWidget(self.member)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addLayout(row)
        layout.addWidget(self.canvas, 1)
        session.changed.connect(self.canvas.update)
        session.case_changed.connect(self.canvas.update)

    def _pick(self) -> None:
        self.canvas.name = self.chart.currentData()
        self.member.setEnabled(self.canvas.name != "gamma")       # špička se počítá jen pro vnitřní oko
        self.canvas.which = "lug" if self.canvas.name == "gamma" else self.member.currentData()
        self.canvas.update()

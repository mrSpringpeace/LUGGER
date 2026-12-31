"""Výkres spoje: vnitřní oko, rameno vidlice a řez čepem. Kreslí se i do protokolu."""
from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QPainter, QPainterPath, QPen, QPolygonF
from PySide6.QtWidgets import QSizePolicy, QWidget

from ..calc.joint import Check
from ..i18n import tr
from ..labels import number
from ..model.project import Lug, Project
from .session import Session

SHANK = 1.15          # délka kresleného dříku v násobcích šířky


def _font(size: int, bold: bool = False) -> QFont:
    font = QFont("Segoe UI")
    font.setPixelSize(size)
    font.setBold(bold)
    return font


class Sheet:
    """Kreslení v milimetrech do výřezu ``origin`` + ``scale``; texty a šipky mají stálou velikost."""

    def __init__(self, p: QPainter, colors: dict, origin: QPointF, scale: float, text: int, room: QRectF):
        self.p, self.c, self.o, self.k, self.text, self.room = p, colors, origin, scale, text, room

    def at(self, x: float, y: float) -> QPointF:
        return QPointF(self.o.x() + x * self.k, self.o.y() - y * self.k)

    def pen(self, color: str, width: float = 1.2, style: Qt.PenStyle = Qt.PenStyle.SolidLine) -> None:
        self.p.setPen(QPen(QColor(self.c[color]), width, style))
        self.p.setBrush(Qt.BrushStyle.NoBrush)

    def line(self, x0: float, y0: float, x1: float, y1: float) -> None:
        self.p.drawLine(self.at(x0, y0), self.at(x1, y1))

    def label(self, where: QPointF, text: str, color: str = "dim", bold: bool = False, back: bool = True) -> None:
        self.p.setFont(_font(self.text, bold))
        box = self.p.fontMetrics().boundingRect(text)
        half = box.width() / 2 + 3                   # popisek nesmí vyjet z výřezu
        where = QPointF(min(max(where.x(), self.room.left() + half + 2), self.room.right() - half - 2), where.y())
        area = QRectF(where.x() - box.width() / 2 - 3, where.y() - box.height() / 2, box.width() + 6, box.height())
        if back:
            self.p.fillRect(area, QColor(self.c["canvas"]))
        self.p.setPen(QColor(self.c[color]))
        self.p.drawText(area, Qt.AlignmentFlag.AlignCenter, text)

    def head(self, tip: QPointF, angle: float, size: float = 7) -> None:
        """Hrot šipky mířící pod úhlem ve stupních (kladně proti směru hodin)."""
        a = math.radians(angle)
        points = [tip] + [QPointF(tip.x() - size * math.cos(a + s), tip.y() + size * math.sin(a + s)) for s in (0.38, -0.38)]
        self.p.setBrush(self.p.pen().color())
        self.p.drawPolygon(QPolygonF(points))
        self.p.setBrush(Qt.BrushStyle.NoBrush)

    def dimension(self, a: tuple[float, float], b: tuple[float, float], shift: float, text: str, drop: float = 0) -> None:
        """Kóta mezi dvěma body na vodorovné nebo svislé čáře, posunutá o ``shift`` pixelů; ``drop`` sníží popisek."""
        p, q = self.at(*a), self.at(*b)
        upright = abs(a[0] - b[0]) < 1e-9
        move = QPointF(shift, 0) if upright else QPointF(0, shift)
        self.pen("dim", 0.8)
        for point in (p, q):
            self.p.drawLine(point, point + move * 1.12)
        p, q = p + move, q + move
        self.p.drawLine(p, q)
        angle = math.degrees(math.atan2(p.y() - q.y(), q.x() - p.x()))
        room = math.hypot(q.x() - p.x(), q.y() - p.y())
        size = min(7.0, room / 3)
        self.head(q, angle, size)
        self.head(p, angle + 180, size)
        middle = (p + q) / 2
        self.p.setFont(_font(self.text))
        wide = self.p.fontMetrics().horizontalAdvance(text) + 8
        if upright:
            narrow = room < self.text + 24
            self.label(middle + QPointF(math.copysign(wide / 2 + 3, shift), drop) if narrow else middle, text)
        else:
            self.label(middle + QPointF(0, math.copysign(self.text, shift)) if room < wide + 16 else middle, text)


def contour(lug: Lug, shank: float) -> QPainterPath:
    """Obrys oka v mm, čelo vpravo, střed díry v počátku; osa y dolů jako na obrazovce."""
    half = lug.width / 2
    path = QPainterPath(QPointF(-shank, -half))
    if lug.end == "square":
        path.lineTo(lug.edge, -half)
        path.lineTo(lug.edge, half)
    else:
        centre = lug.edge - half
        path.lineTo(centre, -half)
        path.arcTo(QRectF(centre - half, -half, lug.width, lug.width), 90, -180)
    path.lineTo(-shank, half)
    wave = lug.width / 10
    path.cubicTo(-shank - wave, half * 0.4, -shank + wave, -half * 0.4, -shank, -half)
    return path


def draw_front(sheet: Sheet, project: Project, which: str, title: str, angle: float, force: str, check: Check | None) -> None:
    lug: Lug = getattr(project, which)
    p, hole, d = sheet.p, project.hole(lug), project.pin.diameter
    shank = lug.width * SHANK
    p.save()
    p.translate(sheet.o)
    p.scale(sheet.k, sheet.k)
    outline = contour(lug, shank)
    pen = QPen(QColor(sheet.c["line"]), 1.6)
    pen.setCosmetic(True)
    p.setPen(pen)
    p.setBrush(QColor(sheet.c[which]))
    p.drawPath(outline)
    if lug.bushing:
        p.setBrush(QColor(sheet.c["bush"]))
        p.drawEllipse(QPointF(0, 0), hole / 2, hole / 2)
    p.setBrush(QColor(sheet.c["pin"]))
    p.drawEllipse(QPointF(0, 0), d / 2, d / 2)
    p.restore()

    half, reach = lug.width / 2, hole / 2
    sheet.pen("axes", 0.9, Qt.PenStyle.DashDotLine)
    sheet.line(-shank * 1.04, 0, lug.edge + half * 0.16, 0)
    sheet.line(0, -half * 1.1, 0, half * 1.1)
    if check:
        _failure(sheet, lug, hole, check.kind, -1 if math.sin(math.radians(angle)) < -1e-9 else 1)

    # směry vláken
    if not lug.material.steel:
        x, size = -shank * 0.72, min(half * 0.55, 34 / sheet.k)
        sheet.pen("line", 1.1)
        sheet.line(x - size, 0, x + size, 0)
        sheet.head(sheet.at(x + size, 0), 0)
        sheet.head(sheet.at(x - size, 0), 180)
        sheet.line(x, -size, x, size)
        sheet.head(sheet.at(x, size), 90)
        sheet.head(sheet.at(x, -size), -90)
        sheet.label(sheet.at(x + size, 0) + QPointF(12, -9), lug.grain, "line", True, False)
        sheet.label(sheet.at(x, size) + QPointF(14, 4), lug.grain_across, "line", True, False)

    # síla
    a, start = math.radians(angle), d * 0.18
    far = max(half, lug.edge) * 1.22 + 14 / sheet.k
    tip = sheet.at(far * math.cos(a), far * math.sin(a))
    sheet.pen("force", 2.4)
    p.drawLine(sheet.at(start * math.cos(a), start * math.sin(a)), tip)
    sheet.head(tip, angle, 12)
    lift = 14.0                                      # u vodorovné síly nad oko, aby text neležel na čarách porušení
    if abs(math.sin(a)) < 0.3 and math.cos(a) > 0:
        lift = max(lift, half * sheet.k + (4 if lug.end == "round" else 10))
    sheet.label(tip + QPointF(0, lift if math.sin(a) < -0.02 else -lift), force, "force", True, False)

    # kóty
    sheet.dimension((-shank, -half), (-shank, half), -26, f"W {lug.width:g}")
    sheet.dimension((0, -half), (lug.edge, -half), 24, f"a {lug.edge:g}")
    text = f"ø{d:g}" + (f" / {tr('pouzdro')} ø{hole:g}" if lug.bushing else "")
    corner = sheet.at(-reach * 0.707, -reach * 0.707)
    end = sheet.at(-reach - half * 0.35, -half) + QPointF(-14, 26)
    sheet.pen("dim", 0.8)
    p.drawLine(corner, end)
    sheet.label(end + QPointF(-8, 7), text)
    p.setFont(_font(sheet.text + 1, True))
    p.setPen(QColor(sheet.c["line"]))
    top = sheet.at(-shank, half) + QPointF(-34, -34)
    p.drawText(top, f"{title}   t = {lug.thickness:g} mm")


def _failure(sheet: Sheet, lug: Lug, hole: float, kind: str, side: int) -> None:
    """Čáry porušení rozhodující kontroly; ``side`` je strana oka, na kterou příčná síla tlačí."""
    half, r = lug.width / 2, hole / 2
    sheet.pen("fail", 2.6)
    if kind in ("tension", "yield", "oblique", "oblique_yield"):
        sheet.line(0, r, 0, half)
        sheet.line(0, -r, 0, -half)
    if kind in ("bearing", "oblique", "yield", "oblique_yield"):
        for sign in (1, -1):
            y = sign * r * math.sin(math.radians(40))
            centre = lug.edge - half
            end = lug.edge if lug.end == "square" else centre + math.sqrt(max(half ** 2 - y ** 2, 0))
            sheet.line(r * math.cos(math.radians(40)), y, end, y)
    if kind in ("transverse", "transverse_yield"):
        x = -r / math.sqrt(2)
        sheet.line(x, -x * side, x, half * side)
        sheet.line(0, r * side, 0, half * side)
        sheet.line(r, 0, lug.edge, 0)


def draw_section(sheet: Sheet, project: Project, arm: float | None) -> None:
    """Řez osou čepu: rameno, oko, rameno."""
    p, d, gap = sheet.p, project.pin.diameter, project.gap
    t1, t2 = project.clevis.thickness, project.lug.thickness
    left, right = project.lug.width * SHANK, project.clevis.width * SHANK
    inner = t2 / 2 + gap

    def slab(lug: Lug, which: str, x0: float, x1: float, y0: float, y1: float) -> None:
        reach = project.hole(lug) / 2
        p.setPen(QPen(QColor(sheet.c["line"]), 1.4))
        p.setBrush(QColor(sheet.c[which]))
        p.drawRect(QRectF(sheet.at(x0, y1), sheet.at(x1, y0)))
        p.setBrush(QBrush(QColor(sheet.c["line"]), Qt.BrushStyle.BDiagPattern))
        p.drawRect(QRectF(sheet.at(x0, y1), sheet.at(x1, y0)))
        if lug.bushing:
            p.setBrush(QColor(sheet.c["bush"]))
            p.drawRect(QRectF(sheet.at(-reach, y1), sheet.at(reach, y0)))
    slab(project.lug, "lug", -left, project.lug.edge, -t2 / 2, t2 / 2)
    for y in (inner, -inner - t1):
        slab(project.clevis, "clevis", -project.clevis.edge, right, y, y + t1)
    over = inner + t1 + max(t1 * 0.25, 5 / sheet.k)
    p.setPen(QPen(QColor(sheet.c["line"]), 1.4))
    p.setBrush(QColor(sheet.c["pin"]))
    p.drawRect(QRectF(sheet.at(-d / 2, over), sheet.at(d / 2, -over)))
    sheet.pen("axes", 0.9, Qt.PenStyle.DashDotLine)
    sheet.line(0, over * 1.12, 0, -over * 1.12)
    sheet.dimension((-left, -t2 / 2), (-left, t2 / 2), -22, f"t2 {t2:g}")
    sheet.dimension((right, inner), (right, inner + t1), 22, f"t1 {t1:g}")
    if gap:
        sheet.dimension((right, t2 / 2), (right, inner), 22, f"δ {gap:g}", 9)
    if arm:
        middle = inner + t1 / 2
        sheet.dimension((project.lug.edge, middle - arm), (project.lug.edge, middle), 20, f"b {arm:.2f}")
    p.setFont(_font(sheet.text + 1, True))
    p.setPen(QColor(sheet.c["line"]))
    p.drawText(sheet.at(-left, over) + QPointF(-34, -4), tr("Řez osou čepu"))


def paint_drawing(p: QPainter, area: QRectF, session: Session, colors: dict, text: int = 12) -> None:
    project = session.project
    p.fillRect(area, QColor(colors["canvas"]))
    if session.problems:
        return
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    result = session.case_result
    case = project.cases[session.case]
    worst = result.governing if result else None
    angles = {"lug": case.angle, "clevis": case.angle if case.clevis_angle is None else case.clevis_angle}
    lugs = {"lug": project.lug, "clevis": project.clevis}
    stack = project.lug.thickness + 2 * (project.gap + project.clevis.thickness)
    # dva pohledy vedle sebe a pod nimi řez; okraje na kóty v pixelech
    tall = max(max(lug.width, 2.4 * max(lug.width / 2, lug.edge)) for lug in lugs.values())
    long = max(lug.width * SHANK + max(lug.edge, lug.width / 2) * 1.22 for lug in lugs.values())
    left, right = project.lug.width * SHANK, project.clevis.width * SHANK
    margin, below = 100, 70
    free = area.height() - margin - below - 24
    scale = min((area.width() / 2 - 112) / long, free * 0.6 / tall)
    if scale <= 0:
        return
    flat = min((area.width() - 150) / (left + right), (free - tall * scale) / (stack * 1.25), 1.6 * scale)
    spare = max(0.0, (free - tall * scale - stack * 1.25 * flat) / 3)
    top = area.top() + spare + 50 + tall * scale / 2
    for i, (which, title) in enumerate((("lug", tr("Vnitřní oko")), ("clevis", tr("Rameno vidlice")))):
        lug = lugs[which]
        half = QRectF(area.left() + i * area.width() / 2, area.top(), area.width() / 2, area.height())
        wide = (lug.width * SHANK + max(lug.edge, lug.width / 2) * 1.22) * scale
        origin = QPointF(half.center().x() - wide / 2 + lug.width * SHANK * scale + 14, top)
        share = result.ultimate / (1 if which == "lug" else 2) if result else 0.0
        force = f"{'Pu' if which == 'lug' else 'Pu/2'} = {number(share)} N"
        draw_front(Sheet(p, colors, origin, scale, text, half), project, which, title, angles[which], force,
                   worst if worst and worst.member == which else None)
    middle = area.top() + spare * 2 + margin + tall * scale + 24 + below / 2 + stack * 0.625 * flat
    origin = QPointF(area.center().x() + (left - right) / 2 * flat, middle)
    arm = next((s.value for s in result.pin_steps if s.symbol.startswith("b =")), None) if result else None
    draw_section(Sheet(p, colors, origin, flat, text, area), project, arm)  # type: ignore[arg-type]


class DrawingView(QWidget):
    def __init__(self, session: Session, colors: dict):
        super().__init__()
        self.session, self.colors = session, colors
        self.setMinimumSize(420, 360)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        session.changed.connect(self.update)
        session.case_changed.connect(self.update)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        paint_drawing(p, QRectF(self.rect()), self.session, self.colors)
        p.end()

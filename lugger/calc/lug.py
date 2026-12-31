"""Únosnost jednoho oka v osovém a příčném směru. Na velikosti síly nezávisí."""
from __future__ import annotations

import math
from dataclasses import dataclass

from ..model.project import Lug, Note, Project
from . import curves, select


@dataclass(frozen=True)
class Step:
    """Řádek výpočtu do protokolu."""
    symbol: str
    value: float | str | None
    unit: str = ""


@dataclass(frozen=True)
class Strength:
    """Únosnosti v N; ``None`` = nespočteno, důvod je v poznámkách."""
    hole: float
    bearing_stress: float | None   # Ftu použitá pro smyk a otlačení
    bearing: float | None          # Pbru
    tension: float | None          # Ptu
    axial_yield: float | None      # Py
    transverse: float | None       # Ptru
    transverse_yield: float | None
    bushing: float | None          # Pbry
    kbr: float | None
    kt: float | None
    kt_curve: str | None
    width_ratio: float             # W/D v průřezu středem díry
    yield_x: float | None          # (Pu)min/(Abr·Ftu)
    yield_factor: float | None     # C
    ktru: float | None
    ktru_curve: str | None
    ktry: float | None
    shape: float                   # Aav/Abr
    axial_notes: tuple[Note, ...]
    transverse_notes: tuple[Note, ...]
    axial_steps: tuple[Step, ...]
    transverse_steps: tuple[Step, ...]
    bushing_steps: tuple[Step, ...]

    @property
    def axial(self) -> float | None:
        return None if self.bearing is None or self.tension is None else min(self.bearing, self.tension)


def edge_distance(lug: Lug, angle: float) -> float:
    """Vzdálenost od středu díry k okraji oka pod úhlem 0–90° od osy."""
    half = lug.width / 2
    a = math.radians(angle)
    c, s = math.cos(a), math.sin(a)
    side = half / s if s > 1e-12 else math.inf
    if lug.end == "square":
        return min(lug.edge / c if c > 1e-12 else math.inf, side)
    centre = lug.edge - half                       # střed oblouku čela o poloměru W/2
    if side * c <= centre:
        return side
    under = half ** 2 - (centre * s) ** 2
    return centre * c + math.sqrt(max(under, 0.0))


def _half_height(lug: Lug, x: float) -> float:
    """Polovina výšky oka v místě ``x`` od středu díry (kladně k čelu)."""
    half = lug.width / 2
    centre = lug.edge - half
    if lug.end == "square" or x <= centre:
        return half
    return math.sqrt(max(half ** 2 - (x - centre) ** 2, 0.0))


def transverse_areas(lug: Lug, hole: float) -> tuple[float, float, float, float]:
    """Průřezy A1–A4 pro příčné zatížení: pod 45° za dírou, středem díry a nejmenší radiální."""
    reach = hole / 2 / math.sqrt(2)
    first = (_half_height(lug, -reach) - reach) * lug.thickness
    second = (_half_height(lug, 0.0) - hole / 2) * lug.thickness
    third = (min(lug.edge, lug.width / 2, _half_height(lug, 0.0)) - hole / 2) * lug.thickness
    return first, second, third, first


def _product(*values: float | None) -> float | None:
    return None if any(v is None for v in values) else math.prod(values)  # type: ignore[arg-type]


def _missing(lug: Lug, what: str, grain: str) -> Note:
    return ("{m}: chybí {what} ve směru {g}.", {"m": lug.material.title, "what": what, "g": grain})


def lug_strength(project: Project, lug: Lug) -> Strength:
    d, t = project.hole(lug), lug.thickness
    bearing_area = d * t
    material = lug.material
    axial_notes: list[Note] = []
    grain = "L" if material.steel else lug.grain
    across = "L" if material.steel else lug.grain_across

    # Osové zatížení
    directions = {"axial": (grain,), "transverse": (across,), "lower": (grain, across)}[project.bearing]
    for g in dict.fromkeys((grain, *directions)):
        if material.tension(g) is None or material.tension_yield(g) is None:
            axial_notes.append(_missing(lug, "Ftu/Fty", g))
    pairs = [(material.tension(g), material.tension_yield(g)) for g in directions]
    known = all(u is not None and y is not None for u, y in pairs)
    ftu_b = min(u for u, _ in pairs) if known else None  # type: ignore[type-var]
    ratio = min(y / u for u, y in pairs) if known else None  # type: ignore[operator]
    letter, cut_notes = select.cutoff(lug)
    kbr = curves.kbr(lug.edge / d, d / t, letter, select.kbr_limit(lug))
    axial_notes += [*kbr.notes, *cut_notes]
    bearing = _product(kbr.value, ftu_b, bearing_area)

    choice = select.Choice(lug.kt_curve) if lug.kt_curve else select.kt_curve(lug)
    axial_notes += choice.notes
    full = 2 * _half_height(lug, 0.0)              # u zaobleného oka s a < W/2 je průřez dírou užší než W
    if full < lug.width - 1e-9:
        axial_notes.append(("Zaoblení začíná před dírou: v průřezu středem díry se počítá se šířkou {w:.1f} mm.", {"w": full}))
    width = min(full, 5 * d)
    if full > 5 * d:
        axial_notes.append(("W/D = {x:.2f} je za grafem k_t, počítá se s šířkou 5·D.", {"x": full / d}))
    kt = curves.kt(choice.curve, max(width / d, 1.0)).value if choice.curve else None
    net = max(width - d, 0.0) * t
    tension = _product(kt, material.tension(grain), net)

    lowest = None if bearing is None or tension is None else min(bearing, tension)
    x = None if lowest is None else lowest / (bearing_area * ftu_b)  # type: ignore[operator]
    factor = None if x is None else curves.yield_factor(x)
    if factor:
        axial_notes += factor.notes
    axial_yield = _product(factor.value if factor else None, ratio, lowest)
    axial_steps = (
        Step("D", d, "mm"), Step("a/D", lug.edge / d), Step("W/D", full / d), Step("D/t", d / t),
        Step("Abr = D·t", bearing_area, "mm²"), Step("Ftu (Pbru)", ftu_b, "MPa"), Step("k_br", kbr.value),
        Step("Pbru = k_br·Ftu·Abr", bearing, "N"), Step("At = (W − D)·t", net, "mm²"),
        Step("Ftu (Ptu)", material.tension(grain), "MPa"), Step("k_t", kt), Step("curve", choice.curve),
        Step("Ptu = k_t·Ftu·At", tension, "N"), Step("(Pu)min/(Abr·Ftu)", x), Step("C", factor.value if factor else None),
        Step("Fty/Ftu", ratio), Step("Py = C·(Fty/Ftu)·(Pu)min", axial_yield, "N"))

    # Příčné zatížení
    areas = transverse_areas(lug, d)
    average = 6 / (3 / areas[0] + 1 / areas[1] + 1 / areas[2] + 1 / areas[3]) if min(areas) > 0 else 0.0
    shape = average / bearing_area
    side = select.ktru_curve(lug)
    notes = list(side.notes)
    ftu_t, fty_t = material.tension(across), material.tension_yield(across)
    if ftu_t is None or fty_t is None:
        notes.append(_missing(lug, "Ftu/Fty", across))
    ktru = ktry = None
    name = side.curve
    if name:
        if name == "steel" and ftu_t is None:
            reading = curves.Reading(None)
        else:
            reading = curves.ktru_steel(ftu_t, shape) if name == "steel" else curves.ktru(name, shape)  # type: ignore[arg-type]
        notes += reading.notes
        ktru, ktry = reading.value, curves.ktry(shape).value
        if ktru is not None and ktru < curves.cantilever(shape):
            notes.append(("k_tru leží pod křivkou konzoly: samostatný výpočet konzoly může dát vyšší únosnost.", {}))
    transverse = _product(ktru, ftu_t, bearing_area)
    transverse_yield = _product(ktry, fty_t, bearing_area)
    transverse_steps = (
        Step("A1 = A4", areas[0], "mm²"), Step("A2", areas[1], "mm²"), Step("A3", areas[2], "mm²"), Step("Aav", average, "mm²"),
        Step("Aav/Abr", shape), Step("Ftu (Ptru)", ftu_t, "MPa"), Step("k_tru", ktru), Step("curve", name),
        Step("Ptru = k_tru·Ftu·Abr", transverse, "N"), Step("Fty", fty_t, "MPa"), Step("k_try", ktry),
        Step("Pty = k_try·Fty·Abr", transverse_yield, "N"))

    # Pouzdro: rozhoduje menší z ploch čep–pouzdro a pouzdro–oko, tedy vždy ta u čepu
    bushing, bushing_steps = None, ()
    if lug.bushing:
        fcy = lug.bushing_material.fcy if lug.bushing_material else None
        area = project.pin.diameter * t
        bushing = _product(1.85, fcy, area)
        bushing_steps = (Step("Abrb = Dp·t", area, "mm²"), Step("Fcy", fcy, "MPa"), Step("Pbry = 1.85·Fcy·Abrb", bushing, "N"))

    return Strength(d, ftu_b, bearing, tension, axial_yield, transverse, transverse_yield, bushing, kbr.value, kt,
                    choice.curve, full / d, x,
                    factor.value if factor else None, ktru, name, ktry, shape, _unique(axial_notes),
                    _unique(notes), axial_steps, transverse_steps, bushing_steps)


def _unique(notes: list[Note]) -> tuple[Note, ...]:
    out: list[Note] = []
    for note in notes:
        if note not in out:
            out.append(note)
    return tuple(out)

"""Odečet součinitelů z návrhových křivek.

Křivky jsou v ``data/curves.json``. Každý odečet vrací hodnotu a poznámky. Mimo rozsah grafu se nikdy nepočítá
dál směrem nahoru: hodnota zůstane na okraji grafu, nebo je ``None`` a kontrola se nespočte.
"""
from __future__ import annotations

import json
from bisect import bisect_right
from dataclasses import dataclass
from pathlib import Path

DATA: dict = json.loads((Path(__file__).parents[1] / "data" / "curves.json").read_text(encoding="utf-8"))
KSI = 6.894757293168
INCH = 25.4

# Od které hodnoty γ je křivka v grafu plná; pod ní je čárkovaná, tedy nedoložená zkouškami.
_GAMMA_TESTED = [(0.04, 0.60), (0.06, 0.60), (0.08, 0.53), (0.10, 0.49), (0.15, 0.45), (0.20, 0.40), (0.25, 0.44), (0.30, 0.46),
                 (0.35, 0.38), (0.40, 0.39), (0.45, 0.39), (0.50, 0.43)]
# Modul lomu v ohybu plného kruhu [ksi]: 125 z tabulky čepů, ostatní z plastického ohybu pro k = 1,7.
_PIN_FB = [(125, 180), (150, 253), (180, 299), (200, 331), (220, 349), (260, 412)]
_STEEL = [(125, "steel125"), (150, "steel150"), (180, "steel180")]


@dataclass(frozen=True)
class Reading:
    value: float | None
    notes: tuple[tuple[str, dict], ...] = ()


def line(points: list, x: float) -> float:
    """Lineární interpolace, za konci drží krajní hodnotu."""
    if x <= points[0][0]:
        return points[0][1]
    if x >= points[-1][0]:
        return points[-1][1]
    i = bisect_right([p[0] for p in points], x)
    (x0, y0), (x1, y1) = points[i - 1], points[i]
    return y0 + (y1 - y0) * (x - x0) / (x1 - x0)


def across_t_d(a_d: float, d_t: float, lines: dict) -> float:
    """Mezi křivkami D/t se interpoluje v převrácené hodnotě t/D; tak nejlépe vychází vynechaná křivka."""
    steps = sorted((1 / float(key), key) for key in lines)
    return line([(t_d, line(lines[key], a_d)) for t_d, key in steps], 1 / d_t)


def kbr(a_d: float, d_t: float, cutoff: str = "", limit: float | None = None) -> Reading:
    """Smyk a otlačení. ``cutoff`` je mezní křivka A nebo B, ``limit`` pevná horní mez."""
    if a_d < 0.5:
        return Reading(None, (("a/D = {x:.2f} je menší než 0,5: díra zasahuje přes okraj oka.", {"x": a_d}),))
    if d_t > 30:
        return Reading(None, (("D/t = {x:.1f} je mimo graf k_br (nejvýš 30).", {"x": d_t}),))
    notes = []
    if d_t < 2:
        notes.append(("D/t = {x:.2f} je pod grafem k_br, použita křivka D/t = 2.", {"x": d_t}))
    if a_d > 4:
        notes.append(("a/D = {x:.2f} je za grafem k_br, použita hodnota pro 4.", {"x": a_d}))
    value = across_t_d(a_d, max(d_t, 2), DATA["kbr"])
    if cutoff:
        edge = line(DATA["kbr_" + cutoff], a_d)
        if edge < value:
            value = edge
            notes.append(("k_br omezuje mezní křivka {c}.", {"c": cutoff}))
    if limit is not None and value > limit:
        value = limit
        notes.append(("k_br omezeno na {x:.2f} (polotovar o tloušťce od 12,7 mm).", {"x": limit}))
    return Reading(value, tuple(notes))


def kt(curve: str, w_d: float) -> Reading:
    return Reading(line(DATA["kt"][curve], w_d))


def ktru(curve: str, x: float) -> Reading:
    return _transverse(DATA["ktru"][curve], x)


def ktru_steel(ftu: float, x: float) -> Reading:
    """Ocel podle pevnosti: 125, 150 a 180 ksi, mezi nimi lineárně."""
    ksi = ftu / KSI
    if ksi > 180.01:                                 # 1241,1 MPa, zaokrouhlených 180 ksi
        return Reading(None, (("Ftu = {f:.0f} MPa je nad rozsahem křivek k_tru pro ocel (1241 MPa). Křivku můžete zvolit ručně.",
                               {"f": ftu}),))
    return Reading(line([(f, line(DATA["ktru"][key], x)) for f, key in _STEEL], ksi), _beyond(x))


def ktry(x: float) -> Reading:
    return _transverse(DATA["ktry"], x)


def cantilever(x: float) -> float:
    return line(DATA["cantilever"], x)


def _beyond(x: float) -> tuple:
    return (("Aav/Abr = {x:.2f} je za grafem, použita hodnota pro 1,4.", {"x": x}),) if x > 1.4 else ()


def _transverse(points: list, x: float) -> Reading:
    return Reading(line(points, x), _beyond(x))


def yield_factor(x: float) -> Reading:
    notes = (("(Pu)min/(Abr·Ftu) = {x:.2f} je za grafem C, použita hodnota pro 3.", {"x": x}),) if x > 3 else ()
    return Reading(line(DATA["C"], x), notes)


def _gamma_line(key: float, x: float) -> float:
    if key == 0:
        return 1.0
    points = DATA["gamma"].get(f"{key:g}")
    floor = min(x / 2, 1.0)
    if points is None or x < points[0][0] or x > points[-1][0]:
        return floor
    return min(max(line(points, x), floor), 1.0)


def gamma(x: float, r: float) -> Reading:
    """Součinitel špičky otlačení na čepu; ``x`` = (Pu)min/(D·t2·Ftu), ``r`` = (e − D/2)/t2."""
    keys = [0.0, *sorted(float(k) for k in DATA["gamma"]), 0.55]
    r = max(r, 0.0)
    if r >= 0.55:
        return Reading(_gamma_line(0.55, x))
    i = bisect_right(keys, r)
    low, high = keys[i - 1], keys[i]
    share = (r - low) / (high - low)
    value = (1 - share) * _gamma_line(low, x) + share * _gamma_line(high, x)
    notes = ()
    if value < line(_GAMMA_TESTED, r) and value > x / 2 + 0.002:
        notes = (("γ = {g:.2f} leží v čárkované části grafu, kterou nedokládají zkoušky.", {"g": value}),)
    return Reading(value, notes)


def pin_bending_modulus(ftu: float) -> float:
    ksi = ftu / KSI
    return (ksi * 1.44 if ksi < 125 else line(_PIN_FB, ksi)) * KSI

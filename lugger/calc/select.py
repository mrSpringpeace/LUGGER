"""Volba křivek podle slitiny, polotovaru, rozměru a směru vláken.

Vychází z legend ke grafům v NASA TM X-73305 a Niu. Co legenda neuvádí, se bere podle nejbližšího materiálu
a výsledek nese poznámku, nebo se křivka nevybere a kontrola se nespočte.
"""
from __future__ import annotations

from dataclasses import dataclass

from ..model.material import Material
from ..model.project import Lug, Note
from .curves import INCH

KT_CURVES = ("1", "2", "3", "4", "5", "6")
KTRU_CURVES = ("1", "2", "3", "4", "5", "2024_thin", "2024_thick", "steel125", "steel150", "steel180")
SIMILAR = {"7075-T73": "7075-T6", "7050-T74": "7075-T6", "2024-T8": "2024-T6"}     # co legenda neuvádí
_HALF, _ONE = 0.5 * INCH + 1e-6, INCH + 1e-6


@dataclass(frozen=True)
class Choice:
    curve: str | None           # None = nejde určit
    notes: tuple[Note, ...] = ()


def _base(material: Material) -> tuple[str, tuple[Note, ...]]:
    """Rodina uvedená v legendě a poznámka, když jde jen o podobný materiál."""
    similar = SIMILAR.get(material.family)
    if similar:
        return similar, (("{m}: legenda křivek ho neuvádí, použita křivka pro {c} stejného polotovaru.",
                          {"m": material.name, "c": similar}),)
    return material.family, ()


def _analogy(material: Material) -> tuple[Note, ...]:
    return (("{m}: legenda křivek tento polotovar neuvádí, použita křivka podobného materiálu.", {"m": material.name}),)


def _area(lug: Lug) -> float:
    return lug.billet_area * 100 / INCH ** 2      # cm² → in²


def _needs_area(lug: Lug) -> Choice | None:
    if lug.material.form == "hand" and lug.billet_area <= 0:
        return Choice(None, (("Pro ruční výkovek zadejte průřez výkovku, podle něj se volí křivka.", {}),))
    return None


def kt_curve(lug: Lug) -> Choice:
    m, grain = lug.material, lug.grain
    if m.steel:
        return Choice("1")
    family, notes = _base(m)
    if grain == "ST":
        if m.form == "extrusion":
            return Choice("3" if family.startswith("2024") else "2", notes)
        return Choice("6", notes)
    if family in ("2024-T3", "2024-T4"):
        return Choice("3" if m.form == "extrusion" else "4", notes)
    if family == "2024-T6":
        return Choice("3", notes if m.form == "plate" else notes + _analogy(m))
    # 2014-T6 a 7075-T6
    if m.form == "plate":
        return Choice("1" if m.stock <= _HALF else "2" if m.stock <= _ONE else "4", notes)
    if m.form == "die":
        return Choice("1" if grain == "L" else "2", notes)
    if m.form == "hand":
        missing = _needs_area(lug)
        if missing:
            return missing
        area = _area(lug)
        if family == "2014-T6":
            curve = ("1" if area <= 144 else "2") if grain == "L" else ("2" if area <= 36 else "5")
        else:
            curve = ("2" if area <= 36 else "4") if grain == "L" else ("4" if area <= 16 else "5")
        return Choice(curve, notes)
    if family == "2014-T6":
        notes += _analogy(m)
    if m.form == "bar":
        return Choice("1" if grain == "L" else "6", notes)
    return Choice("1" if grain == "L" else "2", notes)       # protlačovaný profil


def ktru_curve(lug: Lug) -> Choice:
    """Příčné zatížení. Pro ocel vrací ``"steel"``, křivka se pak bere podle pevnosti."""
    m = lug.material
    if not m.steel and "ST" in (lug.grain, lug.grain_across):      # platí i pro ruční volbu
        return Choice(None, (("Křivky pro příčné zatížení neplatí pro hliník se směrem ST v rovině oka.", {}),))
    if lug.ktru_curve:
        return Choice(lug.ktru_curve)
    if m.steel:
        return Choice("steel")
    family, notes = _base(m)
    if family in ("2024-T3", "2024-T4"):
        if m.form == "extrusion":
            return Choice("3", notes)
        if m.form == "bar":
            return Choice("2024_thick", notes)
        if m.form == "plate":
            return Choice("2024_thin" if m.stock <= _HALF else "2024_thick", notes)
        return Choice("2024_thick", notes + _analogy(m))
    if family == "2024-T6":
        return Choice("3", notes if m.form == "plate" else notes + _analogy(m))
    if m.form == "plate":
        return Choice("1" if m.stock <= _HALF else "2" if m.stock <= _ONE else "4", notes)
    if m.form == "die":
        return Choice("2", notes)
    if m.form == "hand":
        missing = _needs_area(lug)
        if missing:
            return missing
        if family == "2014-T6":
            return Choice("2" if _area(lug) <= 36 else "5", notes)
        return Choice("4" if _area(lug) <= 16 else "5", notes)
    if m.form == "extrusion":
        return Choice("2", notes if family == "7075-T6" else notes + _analogy(m))
    return Choice("4", notes + _analogy(m))                  # tyč


def ktru_choices(material: Material) -> tuple[str, ...]:
    """Křivky k_tru, které jde zvolit ručně: pro ocel ocelové, pro hliník ostatní."""
    return tuple(k for k in KTRU_CURVES if k.startswith("steel") == material.steel)


def cutoff(lug: Lug) -> tuple[str, tuple[Note, ...]]:
    """Mezní křivka A nebo B pro k_br."""
    m = lug.material
    if m.steel:
        return "", ()
    if m.form == "die":
        return ("B", ()) if lug.parting_normal else ("", ())
    if lug.grain_across == "ST":
        return "B", _analogy(m) if m.form == "extrusion" else ()
    if m.form == "hand" and lug.grain_across == "LT":
        return "A", ()
    return "", ()


def kbr_limit(lug: Lug) -> float | None:
    m = lug.material
    return 2.0 if m.form in ("plate", "bar", "hand") and m.stock >= 0.5 * INCH - 0.005 else None

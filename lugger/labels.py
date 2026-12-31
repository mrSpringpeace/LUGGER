"""Názvy kontrol a psaní čísel, společné pro okno i protokol."""
from __future__ import annotations

import math

from .i18n import tr
from .model.project import Note

MEMBERS = {"lug": "Vnitřní oko", "clevis": "Rameno vidlice", "pin": "Čep"}
CHECKS = {
    "bearing": "Smyk a otlačení", "tension": "Tah v oslabeném průřezu", "yield": "Mez kluzu oka",
    "oblique": "Šikmé zatížení", "oblique_yield": "Šikmé zatížení, mez kluzu",
    "transverse": "Příčné zatížení", "transverse_yield": "Příčné zatížení, mez kluzu", "compression": "Tlak k patce",
    "bushing": "Otlačení pouzdra, mez kluzu", "shear": "Střih čepu", "bending": "Ohyb čepu",
    "bending_yield": "Ohyb čepu, mez kluzu"}
FORMS = {"plate": "plech a deska", "bar": "tyč", "extrusion": "protlačovaný profil", "die": "zápustkový výkovek",
         "hand": "ruční výkovek", "steel": "ocel"}
CURVES = {"steel": "ocel podle Ftu", "2024_thin": "2024-T3/T4 ≤ 12,7 mm", "2024_thick": "2024-T3/T4 > 12,7 mm",
          "steel125": "ocel 862 MPa", "steel150": "ocel 1034 MPa", "steel180": "ocel 1241 MPa"}
GAP = "\u202f"


def source_texts() -> list[str]:
    return [*MEMBERS.values(), *CHECKS.values(), *FORMS.values(), *CURVES.values()]


def curve_name(key: str | None) -> str:
    return "–" if key is None else tr(CURVES[key]) if key in CURVES else key


def note_text(note: Note) -> str:
    text, values = note
    if "part" in values:
        values = {**values, "part": tr(MEMBERS[values["part"]])}
    return tr(text, **values)


def rf_text(rf: float | None) -> str:
    """Dvě desetinná místa dolů, aby 0,998 nevypadalo jako 1,00."""
    if rf is None:
        return "–"
    return "> 99" if rf >= 100 else f"{math.floor(rf * 100) / 100:.2f}"


def number(value: float | str | None) -> str:
    """Síly a momenty na celé jednotky s mezerou mezi tisíci, malé hodnoty na tři desetinná místa."""
    if value is None:
        return "–"
    if isinstance(value, str):
        return curve_name(value)
    size = abs(value)
    text = f"{value:,.0f}" if size >= 1000 else f"{value:.1f}" if size >= 100 else f"{value:.2f}" if size >= 10 else f"{value:.3f}"
    return text.replace(",", GAP).replace("-", "−")

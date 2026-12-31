"""Materiály: pevnosti v MPa po směrech vláken a zdroj hodnot."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

GRAINS = ("L", "LT", "ST")
FORMS = ("plate", "bar", "extrusion", "die", "hand", "steel")
# Rodina určuje, podle které legendy se vybírají křivky.
FAMILIES = ("2014-T6", "2024-T3", "2024-T4", "2024-T6", "2024-T8", "7050-T74", "7075-T6", "7075-T73", "steel")


@dataclass(frozen=True)
class Material:
    name: str
    family: str
    form: str
    ftu: tuple[float | None, float | None, float | None]
    fty: tuple[float | None, float | None, float | None]
    fcy: float | None
    fsu: float | None
    stock: float = 0.0     # největší tloušťka polotovaru [mm]
    span: str = ""
    source: str = ""

    @property
    def steel(self) -> bool:
        return self.family == "steel"

    @property
    def title(self) -> str:
        return f"{self.name}, {self.span}" if self.span else self.name

    def tension(self, grain: str) -> float | None:
        return self.ftu[GRAINS.index(grain)]

    def tension_yield(self, grain: str) -> float | None:
        return self.fty[GRAINS.index(grain)]


def material_from(data: dict) -> Material:
    known = {k: v for k, v in data.items() if k in Material.__dataclass_fields__}
    if len(known) != len(Material.__dataclass_fields__) or not all(isinstance(known[k], str) for k in ("name", "span", "source")):
        raise ValueError("material")
    stock = known["stock"]
    if isinstance(stock, bool) or not isinstance(stock, int | float) or not 0 <= stock < 1e5:
        raise ValueError("material")
    known["ftu"], known["fty"] = tuple(known["ftu"]), tuple(known["fty"])
    if len(known["ftu"]) != 3 or len(known["fty"]) != 3 or known["family"] not in FAMILIES or known["form"] not in FORMS:
        raise ValueError("material")
    for value in (*known["ftu"], *known["fty"], known["fcy"], known["fsu"]):
        if value is not None and (isinstance(value, bool) or not isinstance(value, int | float) or not 0 < value < 1e5):
            raise ValueError("material")
    if any((u is None) != (y is None) or u is not None and y > u for u, y in zip(known["ftu"], known["fty"], strict=True)):
        raise ValueError("material")
    if known["family"] == "steel" and (len(set(known["ftu"])) > 1 or len(set(known["fty"])) > 1):
        raise ValueError("material")                 # ocel se počítá jako stejná ve všech směrech
    return Material(**known)


def library() -> list[Material]:
    path = Path(__file__).parents[1] / "data" / "materials.json"
    return [material_from(m) for m in json.loads(path.read_text(encoding="utf-8"))]

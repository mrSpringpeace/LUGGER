"""Zapíše příklady do ``examples``. Rozměry příkladů 1–3 odpovídají řešeným příkladům v Niu, kap. 9.8, převedeným do SI."""
from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lugger.calc.curves import INCH, KSI  # noqa: E402
from lugger.io.lugfile import save  # noqa: E402
from lugger.model.material import Material, library  # noqa: E402
from lugger.model.new import find  # noqa: E402
from lugger.model.project import LoadCase, Lug, Pin, Project  # noqa: E402

KIP = 4448.2216


def mpa(*values: float | None) -> tuple:
    return tuple(None if v is None else round(v * KSI, 1) for v in values)


def book() -> Project:
    source = "Niu, 9.8"
    alloy = Material("7075-T6", "7075-T6", "extrusion", mpa(81, 74, None), mpa(72, 65, None), *mpa(71, 42), 15.0, "", source)
    steel = Material("HT 125", "steel", "steel", mpa(125, 125, 125), mpa(103, 103, 103), *mpa(109, 75), 0.0, "", source)

    def lug(thickness: float) -> Lug:
        return Lug(1.5 * INCH, 0.75 * INCH, thickness * INCH, alloy, bushing=round(0.65 * INCH, 3), bushing_material=steel)
    return Project(lug(0.5), lug(0.25), Pin(0.5 * INCH, steel), (LoadCase("Stav 1", round(15 * KIP)),), gap=round(0.02 * INCH, 3))


def main() -> None:
    folder = ROOT / "examples"
    base = book()
    for name, angle in (("niu_1_axial", 0.0), ("niu_2_transverse", 90.0), ("niu_3_oblique", 45.0)):
        save(folder / f"{name}.lug", replace(base, cases=(replace(base.cases[0], angle=angle),)))
    steel = next(m for m in library() if m.name == "4340 HT 180 ksi")
    save(folder / "steel_lug.lug", Project(Lug(44.0, 24.0, 10.0, steel), Lug(44.0, 24.0, 6.0, steel), Pin(20.0, steel),
                                           (LoadCase("Stav 1", 120000.0), LoadCase("Stav 2", 60000.0, 60.0)), gap=0.2))
    plate, fork = find("7050-T7451", "plate", 50), find("7075-T7351", "plate", 25)
    bush = next(m for m in library() if m.name == "4130 HT 125 ksi")
    save(folder / "load_cases.lug", Project(
        Lug(60.0, 32.0, 20.0, plate, bushing=24.0, bushing_material=bush),
        Lug(60.0, 32.0, 12.0, fork, bushing=24.0, bushing_material=bush), Pin(20.0, steel),
        (LoadCase("Stav 1", 90000.0), LoadCase("Stav 2", 70000.0, 35.0), LoadCase("Stav 3", 45000.0, 90.0),
         LoadCase("Stav 4", 60000.0, -20.0, 10.0)), gap=0.5, ultimate=False))


if __name__ == "__main__":
    main()

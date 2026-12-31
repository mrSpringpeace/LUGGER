"""Zadání spoje. Neměnné, takže historie si drží celé kopie. Rozměry v mm, síly v N, úhly ve stupních."""
from __future__ import annotations

import math
from dataclasses import dataclass

from .material import Material

BEARING_MODES = ("lower", "axial", "transverse")
EPS = 1e-6      # jen zaokrouhlení v počítači: hranice tabulek a křivek jsou ostré
Note = tuple[str, dict]


@dataclass(frozen=True)
class Lug:
    width: float
    edge: float                    # od středu díry k čelu
    thickness: float
    material: Material
    end: str = "round"             # "round" | "square"
    grain: str = "L"               # směr vláken podél osy oka
    grain_across: str = "LT"       # směr vláken napříč v rovině oka
    bushing: float = 0.0           # vnější průměr pouzdra, 0 = bez pouzdra
    bushing_material: Material | None = None
    billet_area: float = 0.0       # průřez výkovku [cm²], jen ruční výkovek
    parting_normal: bool = False   # zápustkový výkovek s dělicí rovinou kolmo k příčnému směru
    kt_curve: str = ""             # prázdné = volba podle materiálu
    ktru_curve: str = ""


@dataclass(frozen=True)
class Pin:
    diameter: float
    material: Material
    fb: float = 0.0                # modul lomu v ohybu, 0 = z pevnosti


@dataclass(frozen=True)
class LoadCase:
    name: str
    force: float
    angle: float = 0.0             # od osy vnitřního oka
    clevis_angle: float | None = None   # od osy vidlice, None = stejný


@dataclass(frozen=True)
class Project:
    lug: Lug
    clevis: Lug                    # jedno ze dvou ramen
    pin: Pin
    cases: tuple[LoadCase, ...]
    gap: float = 0.0
    title: str = ""
    ultimate: bool = True          # síly jsou početní
    safety: float = 1.5
    fitting: float = 1.15
    required: float = 1.0
    bearing: str = "lower"         # směr Ftu pro smyk a otlačení
    pin_yield: bool = False        # posuzovat mez kluzu čepu v ohybu

    def hole(self, lug: Lug) -> float:
        return lug.bushing or self.pin.diameter


def problems(project: Project) -> list[Note]:
    """Chyby v zadání, se kterými nejde počítat."""
    found: list[Note] = []

    def need(ok: bool, text: str, **values: object) -> None:
        if not ok:
            found.append((text, values))

    d = project.pin.diameter
    need(d > 0, "Průměr čepu musí být větší než nula.")
    stock = project.pin.material.stock
    need(not stock or d <= stock + EPS, "Čep {x:g} mm: hodnoty materiálu {m} platí nejvýš do {s:g} mm. Vyberte jiný materiál.",
         x=d, m=project.pin.material.name, s=stock)
    need(project.gap >= 0, "Mezera nesmí být záporná.")
    need(project.fitting >= 1, "Fitting factor musí být aspoň 1.")
    need(project.safety >= 1, "Součinitel bezpečnosti musí být aspoň 1.")
    need(project.required > 0, "Požadované RF musí být větší než nula.")
    need(bool(project.cases), "Zadejte aspoň jeden zatěžovací stav.")
    for which, lug in (("lug", project.lug), ("clevis", project.clevis)):
        hole = project.hole(lug)
        part = {"part": which}
        need(lug.thickness > 0, "{part}: tloušťka musí být větší než nula.", **part)
        need(lug.bushing == 0 or lug.bushing > d, "{part}: vnější průměr pouzdra musí být větší než průměr čepu.", **part)
        if lug.bushing > d and lug.bushing_material and lug.bushing_material.stock:
            wall, limit = (lug.bushing - d) / 2, lug.bushing_material.stock
            need(wall <= limit + EPS, "{part}: stěna pouzdra {x:g} mm je silnější, než pro jakou platí materiál {m} (nejvýš {s:g} mm). "
                 "Vyberte jiný materiál.", x=round(wall, 3), m=lug.bushing_material.name, s=limit, **part)
        need(lug.width > hole, "{part}: šířka musí být větší než průměr díry.", **part)
        half = lug.width / 2
        if lug.end == "round" and hole / 2 < lug.edge < half and lug.width > hole:
            need(math.sqrt(half ** 2 - (half - lug.edge) ** 2) > hole / 2, "{part}: v místě díry je zaoblené oko užší než díra.", **part)
        need(lug.edge > hole / 2, "{part}: vzdálenost k čelu musí být větší než poloměr díry.", **part)
        need(lug.material.steel or lug.material.stock > 0,
             "{part}: materiál {m} nemá zadanou tloušťku polotovaru, podle ní se volí křivky.",
             m=lug.material.name, **part)
        if lug.material.stock:                       # rozměr oka ve směru tloušťky polotovaru
            size = lug.thickness
            if not lug.material.steel:
                size = lug.edge + hole / 2 if lug.grain == "ST" else lug.width if lug.grain_across == "ST" else size
            need(size <= lug.material.stock + EPS, "{part}: rozměr {x:g} mm se nevejde do polotovaru {m} (nejvýš {s:g} mm). "
                 "Vyberte materiál pro tlustší polotovar.", x=size, m=lug.material.name, s=lug.material.stock, **part)
        need(lug.material.steel or lug.grain != lug.grain_across, "{part}: směry vláken podél a napříč musí být různé.", **part)
    for case in project.cases:
        need(math.isfinite(case.force) and case.force > 1e-6, "Stav {name}: síla musí být větší než nula.", name=case.name)
    return found


def fold(angle: float) -> float:
    """Úhel síly od osy oka v rozsahu 0–180°; oko je podél osy souměrné."""
    angle = abs(math.fmod(angle, 360.0))
    return 360.0 - angle if angle > 180.0 else angle

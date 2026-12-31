"""Posouzení spoje: RF všech kontrol ve všech zatěžovacích stavech."""
from __future__ import annotations

import math
from dataclasses import dataclass

from ..model.project import LoadCase, Lug, Note, Project, fold
from . import curves
from .lug import Step, Strength, edge_distance, lug_strength

AXIAL, ACROSS = 1e-6, 90 - 1e-6       # tolerance úhlu [°]


@dataclass(frozen=True)
class Check:
    member: str                 # "lug" | "clevis" | "pin"
    kind: str
    load: float                 # posuzovaná síla nebo moment, bez fitting factoru
    allowable: float | None
    rf: float | None
    limit: bool = False         # porovnává se s provozním zatížením
    unit: str = "N"


@dataclass(frozen=True)
class CaseResult:
    case: LoadCase
    ultimate: float             # početní síla
    checks: tuple[Check, ...]
    notes: tuple[tuple[str, Note], ...]
    pin_steps: tuple[Step, ...]
    gamma: tuple[float, float, float] | None      # (x, r, γ) bod odečtu

    @property
    def governing(self) -> Check | None:
        known = [c for c in self.checks if c.rf is not None]
        return min(known, key=lambda c: c.rf) if known else None

    @property
    def complete(self) -> bool:
        return all(c.rf is not None for c in self.checks)


@dataclass(frozen=True)
class Result:
    project: Project
    lug: Strength
    clevis: Strength
    cases: tuple[CaseResult, ...]

    @property
    def governing(self) -> CaseResult | None:
        known = [c for c in self.cases if c.governing]
        return min(known, key=lambda c: c.governing.rf) if known else None

    @property
    def complete(self) -> bool:
        return all(c.complete for c in self.cases)

    @property
    def passes(self) -> bool | None:
        """``None``: žádná spočtená kontrola nepadla, ale některá spočtená není."""
        worst = self.governing
        if worst is not None and worst.governing.rf < self.project.required:
            return False
        return True if worst is not None and self.complete else None


def solve(project: Project) -> Result:
    lug, clevis = lug_strength(project, project.lug), lug_strength(project, project.clevis)
    return Result(project, lug, clevis, tuple(_case(project, lug, clevis, case) for case in project.cases))


def interaction(axial: float | None, transverse: float | None) -> float | None:
    """(Ra^1,6 + Rtr^1,6)^0,625"""
    if axial is None or transverse is None:
        return None
    return (axial ** 1.6 + transverse ** 1.6) ** 0.625


def _ratio(load: float, allowable: float | None) -> float | None:
    if load <= 0:
        return 0.0
    return None if allowable is None else load / allowable


def _components(force: float, angle: float) -> tuple[float, float]:
    a = math.radians(angle)
    return force * math.cos(a), force * math.sin(a)


def _case(project: Project, lug: Strength, clevis: Strength, case: LoadCase) -> CaseResult:
    ultimate = case.force if project.ultimate else case.force * project.safety
    limit = ultimate / project.safety
    fitting = project.fitting
    checks: list[Check] = []
    notes: list[tuple[str, Note]] = []

    def add(member: str, kind: str, load: float, allowable: float | None, is_limit: bool = False, unit: str = "N") -> None:
        rf = None if allowable is None else allowable / (fitting * load)
        checks.append(Check(member, kind, load, allowable, rf, is_limit, unit))

    angles = {"lug": fold(case.angle), "clevis": fold(case.angle if case.clevis_angle is None else case.clevis_angle)}
    for member, part, strength, share in (("lug", project.lug, lug, 1.0), ("clevis", project.clevis, clevis, 0.5)):
        angle, pu, pl = angles[member], ultimate * share, limit * share
        if angle <= AXIAL:
            add(member, "bearing", pu, strength.bearing)
            add(member, "tension", pu, strength.tension)
            add(member, "yield", pl, strength.axial_yield, True)
        elif angle <= 90 + (90 - ACROSS):
            if angle >= ACROSS:
                add(member, "transverse", pu, strength.transverse)
                add(member, "transverse_yield", pl, strength.transverse_yield, True)
            else:
                add(member, "oblique", pu, _along(angle, strength.axial, strength.transverse))
                add(member, "oblique_yield", pl, _along(angle, strength.axial_yield, strength.transverse_yield), True)
        else:
            across = _components(pu, angle)[1]
            if angle < 180 - AXIAL:
                add(member, "transverse", across, strength.transverse)
                add(member, "transverse_yield", across / project.safety, strength.transverse_yield, True)
            add(member, "compression", abs(_components(pu, angle)[0]), None)
            notes.append((member, ("Síla tlačí čep k patce oka. Tuto složku metoda neposuzuje, ověřte ji zvlášť.", {})))
        if angle < ACROSS:
            notes += [(member, n) for n in strength.axial_notes]
        if AXIAL < angle < 180 - AXIAL:
            notes += [(member, n) for n in strength.transverse_notes]
        if part.bushing:
            add(member, "bushing", pl, strength.bushing, True)
            if strength.bushing is None:
                notes.append((member, ("Chybí Fcy pouzdra.", {})))

    # Čep
    pin = project.pin
    d = pin.diameter
    fsu = pin.material.fsu
    shear = None if fsu is None else 2 * fsu * math.pi * d ** 2 / 4
    add("pin", "shear", ultimate, shear)
    if shear is None:
        notes.append(("pin", ("Chybí Fsu čepu.", {})))
    peak, reading = _peaking(project, project.lug, lug, angles["lug"], notes)
    arm = project.clevis.thickness / 2 + project.gap + peak * project.lug.thickness / 4
    modulus = math.pi * d ** 3 / 32
    ftu, fty = pin.material.tension("L"), pin.material.tension_yield("L")
    fb = pin.fb or (None if ftu is None else curves.pin_bending_modulus(ftu) if pin.material.steel else ftu)
    if not pin.fb and not pin.material.steel:
        notes.append(("pin", ("Pro čep z jiného materiálu než oceli je dovolené ohybové napětí Ftu, bez plastické rezervy.", {})))
    if fb is None:
        notes.append(("pin", ("Chybí Ftu čepu, zadejte ho nebo vyplňte Fb.", {})))
    if fty is None and project.pin_yield:
        notes.append(("pin", ("Chybí Fty čepu.", {})))
    moment = ultimate * arm / 2
    add("pin", "bending", moment, None if fb is None else fb * modulus, unit="N·mm")
    if project.pin_yield:
        add("pin", "bending_yield", moment / project.safety, None if fty is None else fty * modulus, True, "N·mm")
    if fty is not None and fitting * moment / project.safety / modulus > fty:
        notes.append(("pin", ("Při provozním zatížení je ohybové napětí v čepu {s:.0f} MPa, víc než Fty = {f:.0f} MPa.",
                              {"s": fitting * moment / project.safety / modulus, "f": fty})))
    steps = (Step("A = π·Dp²/4", math.pi * d ** 2 / 4, "mm²"), Step("Fsu", fsu, "MPa"), Step("2·Fsu·A", shear, "N"),
             Step("r = (e − D/2)/t2", reading[1] if reading else None), Step("(Pu)min/(D·t2·Ftu)", reading[0] if reading else None),
             Step("γ", peak), Step("b = t1/2 + δ + γ·t2/4", arm, "mm"), Step("M = P·b/2", moment, "N·mm"), Step("Fb", fb, "MPa"),
             Step("Mu = Fb·π·Dp³/32", None if fb is None else fb * modulus, "N·mm"))
    unique = tuple(n for i, n in enumerate(notes) if n not in notes[:i])
    return CaseResult(case, ultimate, tuple(checks), unique, steps, reading)


def _along(angle: float, axial: float | None, transverse: float | None) -> float | None:
    """Únosnost ve směru síly z interakce."""
    a, tr = _components(1.0, angle)
    total = interaction(_ratio(a, axial), _ratio(tr, transverse))
    return None if total is None else 1 / total


def _peaking(project: Project, part: Lug, strength: Strength, angle: float,
             notes: list[tuple[str, Note]]) -> tuple[float, tuple[float, float, float] | None]:
    """γ pro vnitřní oko; bez známé únosnosti ve směru síly se s odlehčením čepu nepočítá."""
    if angle > 90 + (90 - ACROSS):
        lowest = None
    elif angle <= AXIAL:
        lowest = strength.axial
    elif angle >= ACROSS:
        lowest = strength.transverse
    else:
        lowest = _along(angle, strength.axial, strength.transverse)
    if lowest is None or strength.bearing_stress is None:
        notes.append(("pin", ("Rozložení otlačení nejde určit, počítá se γ = 1.", {})))
        return 1.0, None
    r = (edge_distance(part, min(angle, 90.0)) - strength.hole / 2) / part.thickness
    x = lowest / (strength.hole * part.thickness * strength.bearing_stress)
    reading = curves.gamma(x, r)
    notes += [("pin", n) for n in reading.notes]
    return reading.value, (x, r, reading.value)  # type: ignore[return-value]

"""Porovnání s veřejnými příklady jiných autorů.

- USAF: Stress Analysis Manual, AFFDL-TR-69-42 (1969), kap. 9. Metoda je příbuzná, ne stejná: mez pevnosti v otlačení
  omezuje na 1,304 Fty a pro ohyb čepu počítá se zmenšenou účinnou tloušťkou oka i vidlice.
- Abbott: Abbott Aerospace SEZC Ltd., tabulky AA-SM-009-001 až 005 podle NASA TM X-73305. Stejné grafy, nezávisle odečtené.
"""
from dataclasses import replace

import pytest

from lugger.calc import curves
from lugger.calc.curves import INCH, KSI
from lugger.calc.joint import interaction, solve
from lugger.calc.lug import transverse_areas
from lugger.model.material import Material
from lugger.model.project import LoadCase, Lug, Pin, Project, problems

LBF = 4.4482216


def material(family, form, ftu, fty, fcy=None, fsu=None):
    return Material(family, family, form, (ftu * KSI,) * 3, (fty * KSI,) * 3, fcy and fcy * KSI, fsu and fsu * KSI, 2 * INCH)


@pytest.fixture
def usaf():
    """USAF § 9.6: oko 7075-T651, vidlice 2024-T351, bronzová pouzdra, čep 4130."""
    bronze, steel = material("steel", "steel", 110, 60, 60), material("steel", "steel", 125, 103, 103, 82)
    bushed = {"bushing": INCH, "bushing_material": bronze}
    lug = Lug(3 * INCH, 1.5 * INCH, 0.75 * INCH, material("7075-T6", "plate", 77, 66), **bushed)
    clevis = Lug(2.5 * INCH, 1.25 * INCH, 0.5 * INCH, material("2024-T3", "plate", 64, 40), **bushed)
    p = Project(lug, clevis, Pin(0.75 * INCH, steel), (LoadCase("a", 37900 * LBF),), gap=0.1 * INCH, fitting=1.0)
    assert problems(p) == []
    return p


def test_usaf_pin(usaf):
    checks = {c.kind: c for c in solve(usaf).cases[0].checks if c.member == "pin"}
    assert checks["shear"].rf * 37900 == pytest.approx(72400, rel=0.002)
    # USAF: 30 100 lb s rovnoměrným tlakem, 37 900 lb se zmenšenou účinnou tloušťkou oka i ramen.
    # LUGGER zmenšuje jen rameno síly v oku součinitelem γ.
    assert 30100 < checks["bending"].rf * 37900 < 37900


def test_usaf_lugs(usaf):
    r = solve(usaf)
    # USAF: koeficient · Ftu · D · t, u vidlice místo Ftu 1,304 Fty. Po stejném omezení se metody liší do 8 %.
    assert r.lug.bearing / LBF == pytest.approx(1.33 * 77000 * 0.75, rel=0.08)
    assert r.clevis.bearing / LBF * 1.304 * 40 / 64 == pytest.approx(28600, rel=0.08)
    # Čistý průřez: v příručce chybí poloviny a dvojky, tady jsou hodnoty podle jejích vlastních vzorců.
    assert r.lug.tension / LBF == pytest.approx(100485, rel=0.10)
    assert r.clevis.tension / LBF * 1.304 * 40 / 64 == pytest.approx(28949, rel=0.16)
    # Pouzdro: LUGGER počítá 1,85 Fcy podle NASA, USAF 1,304 Fcy.
    assert r.lug.bushing / LBF * 1.304 / 1.85 == pytest.approx(44000, rel=0.002)
    assert r.clevis.bushing / LBF * 1.304 / 1.85 == pytest.approx(29300, rel=0.002)


@pytest.mark.parametrize(("e_d", "expected"), [(0.8, 0.4), (1.0, 0.6), (1.2, 0.8), (1.4, 1.0), (1.6, 1.2), (1.8, 1.4), (2.0, 1.6)])
def test_usaf_average_height_of_a_concentric_lug(usaf, e_d, expected):
    a = transverse_areas(replace(usaf.lug, width=2 * e_d, edge=e_d, thickness=1.0), 1.0)
    assert 6 / (3 / a[0] + 1 / a[1] + 1 / a[2] + 1 / a[3]) == pytest.approx(expected, abs=0.02)


@pytest.mark.parametrize(("a_d", "values"), [
    (1.0, (.84, .84, .84, .84, .84, .83, .83, .83, .83, .58, .43, .28)),
    (1.8, (1.76, 1.74, 1.72, 1.68, 1.62, 1.52, 1.43, 1.34, 1.22, .82, .61, .40)),
    (2.6, (2.32, 2.27, 2.17, 2.05, 1.90, 1.76, 1.59, 1.45, 1.32, .87, .65, .42)),
    (3.4, (2.72, 2.61, 2.40, 2.22, 2.04, 1.83, 1.60, 1.45, 1.32, .87, .65, .42))])
def test_abbott_shear_bearing(a_d, values):
    for d_t, value in zip((2, 3, 4, 5, 6, 7, 8, 9, 10, 15, 20, 30), values, strict=True):
        assert curves.kbr(a_d, d_t).value == pytest.approx(value, abs=0.055), d_t


@pytest.mark.parametrize(("curve", "values"), [
    ("1", (.97, .93, .90, .76)), ("2", (.96, .93, .83, .62)), ("3", (.94, .87, .81, .73)), ("4", (.90, .80, .74, .69)),
    ("5", (.84, .72, .61, .53)),          # u Abbotta 7: do W/D 3,5 je v grafu NASA pod křivkou 5, LUGGER bere tu nižší
    ("6", (.70, .46, .28, .10))])
def test_abbott_net_tension(curve, values):
    for w_d, value in zip((2, 3, 4, 5), values, strict=True):
        assert curves.kt(curve, w_d).value == pytest.approx(value, abs=0.025), w_d


@pytest.mark.parametrize(("curve", "values"), [
    ("steel125", (.57, 1.06, 1.27, 1.67)), ("steel150", (.57, 1.06, 1.27, 1.58)), ("2024_thin", (.47, .83, .96, 1.14)),
    ("2024_thick", (.39, .57, .61, .65)), ("2", (.43, .51, .52, .53)), ("4", (.29, .33, .34, .35)), ("5", (.14, .17, .17, .17))])
def test_abbott_transverse(curve, values):
    for x, value in zip((0.4, 0.8, 1.0, 1.4), values, strict=True):
        assert curves.ktru(curve, x).value == pytest.approx(value, abs=0.025), x


@pytest.mark.parametrize(("x", "r", "value"), [
    (.2, .02, .995), (.5, .06, .927), (.5, .1, .82), (.8, .2, .775), (1.0, .3, .725), (1.0, .5, .54), (1.4, .4, .73), (1.8, .1, .944)])
def test_abbott_pin_load_peaking(x, r, value):
    assert curves.gamma(x, r).value == pytest.approx(value, abs=0.03)


def test_abbott_worked_examples():
    # 001: D 0,889, t 0,07, e 2 in. Abbott interpoluje v D/t, LUGGER v t/D podle rozteče křivek, vychází tedy níž.
    assert curves.kbr(2 / 0.889, 0.889 / 0.07).value == pytest.approx(1.052, abs=0.055)
    # 004: součinitel špičky tlaku na čepu
    assert curves.gamma(0.8783, 0.34).value == pytest.approx(0.647, abs=0.01)
    # 005: šikmé zatížení, využití v ose 0,149 a napříč 0,233 včetně fitting factoru, MS 2,346
    assert curves.kbr(1 / 0.75, 0.75 / 0.375).value == pytest.approx(1.279, abs=0.045)
    assert curves.ktru("2", 0.3044).value == pytest.approx(0.387, abs=0.02)
    assert 1 / interaction(3500 * 1.15 / 26988, 1500 * 1.15 / 7406) == pytest.approx(1 + 2.346, abs=0.005)

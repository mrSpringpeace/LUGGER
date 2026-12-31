"""Porovnání s řešenými příklady v Niu, kap. 9.8 (oko 7075-T6), a s ručním výpočtem."""
import math
from dataclasses import replace

import pytest
from conftest import KIP, ksi

from lugger.calc.curves import INCH, KSI
from lugger.calc.joint import solve
from lugger.calc.lug import edge_distance, transverse_areas
from lugger.model.project import LoadCase, Lug, fold, problems


def rf(result, member, kind, case=0):
    return next(c.rf for c in result.cases[case].checks if (c.member, c.kind) == (member, kind))


def allowable(result, member, kind, case=0):
    return next(c.allowable for c in result.cases[case].checks if (c.member, c.kind) == (member, kind))


def test_example_1_axial(book):
    r = solve(book)
    # Kniha odečítá 0,97. Pro D/t = 1,3 platí horní křivka a na té je při a/D = 1,15 hodnota 1,03.
    assert r.lug.kbr == pytest.approx(1.03, abs=0.01)
    assert r.lug.kt == pytest.approx(0.95, abs=0.01)
    assert r.lug.kt_curve == "1"
    assert r.lug.tension / KIP == pytest.approx(0.95 * 81 * 0.425, rel=0.01)
    assert r.lug.bearing / KIP == pytest.approx(1.03 * 74 * 0.325, rel=0.01)     # nižší z obou směrů
    axial = solve(replace(book, bearing="axial"))
    assert axial.lug.bearing / KIP == pytest.approx(1.03 * 81 * 0.325, rel=0.01)
    assert axial.lug.axial_yield == pytest.approx(1.1 * 72 / 81 * axial.lug.bearing, rel=1e-6)


def test_example_1_bushing_and_pin(book):
    r = solve(book)
    assert r.lug.bushing / KIP == pytest.approx(1.85 * 109 * 0.25, rel=1e-6)
    assert allowable(r, "pin", "shear") / KIP == pytest.approx(29.4, abs=0.1)
    assert rf(r, "pin", "shear") == pytest.approx(29.45 / 15 / 1.15, rel=0.01)
    x, ratio, gamma = r.cases[0].gamma
    assert (ratio, x, gamma) == (pytest.approx(0.85), pytest.approx(1.03, abs=0.01), pytest.approx(x / 2))
    assert allowable(r, "pin", "bending") / KIP / INCH == pytest.approx(2.21, abs=0.01)
    arm = 0.125 + 0.02 + gamma * 0.125
    assert rf(r, "pin", "bending") == pytest.approx(2.209 / (15 * arm / 2) / 1.15, rel=0.01)


def test_example_2_transverse(book):
    r = solve(replace(book, cases=(LoadCase("II", 15 * KIP, 90),)))
    a = [v / INCH ** 2 for v in transverse_areas(book.lug, book.lug.bushing)]
    assert a == pytest.approx([0.26, 0.2125, 0.2125, 0.26], abs=0.001)
    assert r.lug.shape == pytest.approx(0.74, abs=0.01)
    assert r.lug.ktru_curve == "2"
    assert r.lug.transverse / KIP == pytest.approx(12.3, rel=0.03)
    assert r.lug.transverse_yield / KIP == pytest.approx(18.2, rel=0.02)
    assert rf(r, "lug", "transverse") == pytest.approx(1 - 0.29, abs=0.02)


def test_example_3_oblique(book):
    r = solve(replace(book, cases=(LoadCase("III", 15 * KIP, 45),)))
    assert rf(r, "lug", "oblique") == pytest.approx(1 - 0.17, abs=0.03)
    assert rf(r, "lug", "oblique_yield") == pytest.approx(1 + 0.59, abs=0.05)


def test_oblique_joins_the_pure_cases(book):
    cases = tuple(LoadCase(str(a), 15 * KIP, a) for a in (0, 0.01, 89.99, 90))
    r = solve(replace(book, cases=cases))
    assert rf(r, "lug", "oblique", 1) == pytest.approx(min(rf(r, "lug", "bearing"), rf(r, "lug", "tension")), rel=1e-3)
    assert rf(r, "lug", "oblique", 2) == pytest.approx(rf(r, "lug", "transverse", 3), rel=1e-3)
    assert rf(r, "pin", "bending", 1) == pytest.approx(rf(r, "pin", "bending", 0), rel=0.01)
    assert rf(r, "pin", "bending", 2) == pytest.approx(rf(r, "pin", "bending", 3), rel=0.01)


def test_clevis_carries_half(book):
    r = solve(book)
    check = next(c for c in r.cases[0].checks if (c.member, c.kind) == ("clevis", "tension"))
    assert check.load == pytest.approx(7.5 * KIP)
    turned = solve(replace(book, cases=(LoadCase("x", 15 * KIP, 0, 90),)))
    kinds = {(c.member, c.kind) for c in turned.cases[0].checks}
    assert ("lug", "bearing") in kinds and ("clevis", "transverse") in kinds


def test_limit_loads(book):
    ultimate = solve(book)
    limit = solve(replace(book, ultimate=False, cases=(LoadCase("I", 10 * KIP),)))
    assert [c.rf for c in limit.cases[0].checks] == pytest.approx([c.rf for c in ultimate.cases[0].checks])


def test_rf_scales_with_load_and_fitting_factor(book):
    base = solve(book)
    half = solve(replace(book, fitting=1.0, cases=(LoadCase("I", 7.5 * KIP),)))
    assert rf(half, "lug", "tension") == pytest.approx(rf(base, "lug", "tension") * 2 * 1.15)


@pytest.mark.parametrize("angle", [120, 180, -150])
def test_push_towards_the_shank_is_never_a_pass(book, angle):
    r = solve(replace(book, cases=(LoadCase("tlak", 100.0, angle),)))
    assert not r.complete and r.passes is None
    assert r.cases[0].gamma is None and rf(r, "pin", "shear") > 1


def test_angle_is_symmetric(book):
    cases = tuple(LoadCase(str(a), 1000.0, a) for a in (30, -30, 330, 390))
    r = solve(replace(book, cases=cases))
    assert len({round(c.governing.rf, 9) for c in r.cases}) == 1
    assert [fold(a) for a in (0, 90, 180, 270, -90, 360)] == [0, 90, 180, 90, 90, 0]


def test_verdict(book):
    assert solve(book).passes is True
    assert solve(replace(book, required=5.0)).passes is False
    short = replace(book.lug, grain_across="ST")
    unknown = solve(replace(book, lug=short, cases=(LoadCase("I", 1000.0),)))
    assert unknown.passes is None                        # chybí ST, takže se smyk a otlačení nespočetly
    assert any("ST" in str(n) for _, n in unknown.cases[0].notes)


def test_pin_yield_is_optional(book):
    assert not any(c.kind == "bending_yield" for c in solve(book).cases[0].checks)
    r = solve(replace(book, pin_yield=True))
    c = next(c for c in r.cases[0].checks if c.kind == "bending_yield")
    assert c.limit and c.allowable == pytest.approx(103 * KSI * math.pi * (0.5 * INCH) ** 3 / 32)
    heavy = solve(replace(book, cases=(LoadCase("I", 30 * KIP),)))
    assert any("Fty" in n[0] for m, n in heavy.cases[0].notes if m == "pin")


def test_edge_distance():
    steel = Lug(40, 30, 10, None)                        # čelo za středem oblouku o 10 mm
    assert edge_distance(steel, 0) == 30
    assert edge_distance(steel, 90) == pytest.approx(20)
    assert edge_distance(steel, 45) == pytest.approx(10 / math.sqrt(2) + math.sqrt(400 - 50))
    assert edge_distance(Lug(40, 15, 10, None), 90) == pytest.approx(math.sqrt(400 - 25))
    assert edge_distance(Lug(40, 30, 10, None, end="square"), 45) == pytest.approx(20 * math.sqrt(2))


def test_wide_lug_does_not_gain_from_extra_width(book):
    five = solve(replace(book, lug=replace(book.lug, end="square", width=5 * 0.65 * INCH)))
    ten = solve(replace(book, lug=replace(book.lug, end="square", width=10 * 0.65 * INCH)))
    assert ten.lug.tension == pytest.approx(five.lug.tension)
    assert any("W/D" in n[0] for n in ten.lug.axial_notes)


def test_steel_lug(book):
    steel = book.pin.material
    r = solve(replace(book, lug=replace(book.lug, material=steel), cases=(LoadCase("a", 1000.0, 45),)))
    assert r.complete and r.lug.kt_curve == "1" and r.lug.ktru_curve == "steel"
    hard = replace(steel, ftu=ksi(260, 260, 260))
    r = solve(replace(book, lug=replace(book.lug, material=hard), cases=(LoadCase("a", 1000.0, 45),)))
    assert rf(r, "lug", "oblique") is None
    r = solve(replace(book, lug=replace(book.lug, material=hard, ktru_curve="steel180"), cases=(LoadCase("a", 1000.0, 45),)))
    assert rf(r, "lug", "oblique") is not None


def test_problems(book):
    assert problems(book) == []
    bad = replace(book, lug=replace(book.lug, width=10.0, edge=5.0), cases=(LoadCase("x", 0.0),), gap=-1)
    assert len(problems(bad)) == 4
    assert problems(replace(book, cases=()))
    assert problems(replace(book, clevis=replace(book.clevis, bushing=5.0)))


def test_round_end_starting_ahead_of_the_hole(book):
    """R = W/2 a a < W/2: průřez středem díry je užší než W."""
    lug = replace(book.lug, width=60.0, edge=15.0, bushing=0.0)
    r = solve(replace(book, lug=lug))
    width = 2 * math.sqrt(30 ** 2 - 15 ** 2)
    assert r.lug.tension == pytest.approx(r.lug.kt * lug.material.tension("L") * (width - 12.7) * lug.thickness)
    assert r.lug.width_ratio == pytest.approx(width / 12.7) and any("užší" in n[0] or "Zaoblení" in n[0] for n in r.lug.axial_notes)
    square = solve(replace(book, lug=replace(lug, end="square")))
    assert square.lug.width_ratio == pytest.approx(60 / 12.7)


def test_lug_has_to_fit_into_the_stock(book):
    thin = replace(book, lug=replace(book.lug, thickness=16.0))              # polotovar do 15,2 mm
    assert ["polotovaru" in n[0] for n in problems(thin)] == [True]
    unknown = replace(thin, lug=replace(thin.lug, material=replace(thin.lug.material, stock=0.0)))
    assert ["nemá zadanou" in n[0] for n in problems(unknown)] == [True]     # nula by vybrala nejpříznivější křivku
    across = replace(book.lug, grain_across="ST", width=38.0)
    assert any(n[1].get("x") == 38.0 for n in problems(replace(book, lug=across)))


def test_manual_curve_does_not_lift_the_st_restriction(book):
    lug = replace(book.lug, grain_across="ST", ktru_curve="2",
                  material=replace(book.lug.material, ftu=ksi(81, 74, 70), fty=ksi(72, 65, 60)))
    r = solve(replace(book, lug=lug, cases=(LoadCase("a", 100.0, 90),)))
    assert r.passes is None and any("ST" in n[0] for _, n in r.cases[0].notes)


def test_missing_pin_strengths_are_explained(book):
    bare = replace(book.pin.material, ftu=(None,) * 3, fty=(None,) * 3)
    r = solve(replace(book, pin=replace(book.pin, material=bare), pin_yield=True))
    text = " ".join(n[0] for m, n in r.cases[0].notes if m == "pin")
    assert "Ftu čepu" in text and "Fty čepu" in text and r.passes is not True


def test_pin_yield_note_stays_with_the_check(book):
    heavy = replace(book, cases=(LoadCase("I", 30 * KIP),))
    for on in (False, True):
        notes = solve(replace(heavy, pin_yield=on)).cases[0].notes
        assert any("ohybové napětí v čepu" in n[0] for _, n in notes)


def test_steel_curves_end_at_180_ksi():
    from lugger.calc.curves import ktru_steel
    assert ktru_steel(1241.1, 0.8).value is not None and ktru_steel(1241.7, 0.8).value is None


def test_tiny_force_does_not_break_the_interaction(book):
    r = solve(replace(book, cases=(LoadCase("a", 1e-210, 45), LoadCase("b", 1000.0, 45))))
    assert r.cases[0].governing.rf > r.cases[1].governing.rf
    assert problems(replace(book, cases=(LoadCase("a", 1e-210, 45),))) != []

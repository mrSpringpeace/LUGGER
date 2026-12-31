from dataclasses import replace

import pytest

from lugger.calc import select
from lugger.model.material import library
from lugger.model.project import LoadCase, Lug, Pin, Project, problems

LIB = library()
IN2 = 6.4516          # cm² na čtvereční palec


def pick(name, form, stock):
    return next(m for m in LIB if m.name == name and m.form == form and m.stock >= stock - 0.1)


def lug(material, **kw):
    return Lug(50, 25, 10, material, **kw)


@pytest.mark.parametrize(("name", "form", "stock", "grain", "area", "expected"), [
    ("7075-T651", "plate", 12, "L", 0, "1"), ("7075-T651", "plate", 12, "LT", 0, "1"), ("7075-T651", "plate", 25.4, "L", 0, "2"),
    ("7075-T651", "plate", 50, "LT", 0, "4"), ("7075-T651", "plate", 60, "ST", 0, "6"), ("2014-T651", "plate", 25, "L", 0, "2"),
    ("7075-T651", "bar", 50, "L", 0, "1"), ("7075-T651", "bar", 50, "LT", 0, "6"),
    ("7075-T6511", "extrusion", 30, "L", 0, "1"), ("7075-T6511", "extrusion", 30, "LT", 0, "2"),
    ("2024-T351", "plate", 12, "L", 0, "4"), ("2024-T62", "plate", 12, "LT", 0, "3"), ("2024-T351", "bar", 25, "LT", 0, "4"),
    ("2024-T3511", "extrusion", 25, "LT", 0, "3"), ("7075-T6", "die", 25, "L", 0, "1"), ("2014-T6", "die", 25, "LT", 0, "2"),
    ("7075-T6", "hand", 50, "L", 36, "2"), ("7075-T6", "hand", 50, "L", 37, "4"), ("7075-T6", "hand", 50, "LT", 16, "4"),
    ("7075-T6", "hand", 50, "LT", 17, "5"), ("2014-T6", "hand", 50, "L", 144, "1"), ("2014-T6", "hand", 50, "L", 145, "2"),
    ("2014-T6", "hand", 50, "LT", 36, "2"), ("2014-T6", "hand", 50, "LT", 37, "5")])
def test_kt_follows_the_legend(name, form, stock, grain, area, expected):
    choice = select.kt_curve(lug(pick(name, form, stock), grain=grain, billet_area=area * IN2))
    assert choice.curve == expected and not choice.notes


@pytest.mark.parametrize(("name", "form", "stock", "area", "expected"), [
    ("7075-T651", "plate", 12, 0, "1"), ("2014-T651", "plate", 25, 0, "2"), ("7075-T651", "plate", 50, 0, "4"),
    ("7075-T6511", "extrusion", 30, 0, "2"), ("7075-T6", "die", 30, 0, "2"), ("2024-T62", "plate", 12, 0, "3"),
    ("2024-T3511", "extrusion", 12, 0, "3"), ("2024-T351", "plate", 12, 0, "2024_thin"),
    ("2024-T351", "plate", 25, 0, "2024_thick"), ("2024-T351", "bar", 25, 0, "2024_thick"),
    ("2014-T6", "hand", 50, 36, "2"), ("2014-T6", "hand", 50, 37, "5"),
    ("7075-T6", "hand", 50, 16, "4"), ("7075-T6", "hand", 50, 17, "5")])
def test_ktru_follows_the_legend(name, form, stock, area, expected):
    choice = select.ktru_curve(lug(pick(name, form, stock), billet_area=area * IN2))
    assert choice.curve == expected and not choice.notes


def test_similar_materials_are_flagged():
    for name in ("7075-T7351", "7050-T7451"):
        assert select.kt_curve(lug(pick(name, "plate", 30))).notes
        assert select.ktru_curve(lug(pick(name, "plate", 30))).notes
    assert select.ktru_curve(lug(pick("7075-T651", "bar", 30))).notes


def test_short_transverse_has_no_transverse_curve():
    m = pick("7075-T651", "plate", 60)
    assert select.ktru_curve(lug(m, grain="ST")).curve is None
    assert select.ktru_curve(lug(m, grain_across="ST")).curve is None


def test_hand_forging_needs_area():
    m = pick("7075-T6", "hand", 50)
    assert select.kt_curve(lug(m)).curve is None and select.kt_curve(lug(m)).notes


def test_cutoffs():
    plate, hand, die = pick("7075-T651", "plate", 60), pick("7075-T6", "hand", 60), pick("7075-T6", "die", 25)
    assert select.cutoff(lug(plate))[0] == ""
    assert select.cutoff(lug(plate, grain_across="ST"))[0] == "B"
    assert select.cutoff(lug(hand))[0] == "A"
    assert select.cutoff(lug(hand, grain_across="ST"))[0] == "B"
    assert select.cutoff(lug(die))[0] == "" and select.cutoff(lug(die, parting_normal=True))[0] == "B"
    assert select.kbr_limit(lug(pick("7075-T651", "plate", 12))) is None
    assert select.kbr_limit(lug(pick("7075-T651", "plate", 25))) == 2.0
    assert select.kbr_limit(lug(pick("7075-T6511", "extrusion", 25))) is None


def test_every_library_material_gets_curves():
    for m in LIB:
        part = lug(m, billet_area=100.0)
        assert select.kt_curve(part).curve in select.KT_CURVES
        assert select.ktru_curve(part).curve
        assert m.source
        for pair in zip(m.ftu, m.fty, strict=True):
            assert (pair[0] is None) == (pair[1] is None)
            assert pair[0] is None or pair[0] > pair[1]
        assert replace(m) == m


def test_2024_tempers():
    for name, form, stock, kt, ktru in (("2024-T3 Alclad", "plate", 3, "4", "2024_thin"), ("2024-T4", "plate", 6, "4", "2024_thin"),
                                        ("2024-T42", "plate", 25, "4", "2024_thick"), ("2024-T4", "bar", 12, "4", "2024_thick"),
                                        ("2024-T42", "extrusion", 12, "3", "3")):
        part = lug(pick(name, form, stock))
        assert select.kt_curve(part) == select.Choice(kt) and select.ktru_curve(part) == select.Choice(ktru)
    aged = lug(pick("2024-T851", "plate", 12))
    for choice in (select.kt_curve(aged), select.ktru_curve(aged)):
        assert choice.curve == "3" and choice.notes[0][1]["c"] == "2024-T6"


def test_steels_are_limited_by_hardening_depth():
    steels = {m.name: m for m in LIB if m.steel and m.span[0] == "≤"}
    assert steels["4130 HT 180 ksi"].stock == 12.7 and steels["4340 HT 180 ksi"].stock == 63.5
    assert "4130 HT 200 ksi" not in steels and steels["4130 HT 125 ksi"].tension("L") == 861.8

    def found(material, thickness, pin):
        part = Lug(60, 30, thickness, material, grain="ST", grain_across="ST")    # směr vláken u oceli nic neznamená
        return [text for text, _ in problems(Project(part, part, Pin(pin, material), (LoadCase("a", 1.0),)))]
    assert found(steels["4130 HT 180 ksi"], 12.7, 12.7) == []
    assert len(found(steels["4130 HT 180 ksi"], 14, 12.7)) == 2 and len(found(steels["4130 HT 180 ksi"], 10, 16)) == 1

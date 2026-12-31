import pytest

from lugger.calc import curves


@pytest.mark.parametrize(("a_d", "d_t", "expected"), [
    (2.0, 2, 1.88), (2.0, 5, 1.80), (2.0, 10, 1.22), (2.0, 30, 0.44), (4.0, 2, 2.96), (1.0, 20, 0.43), (0.5, 5, 0.0)])
def test_kbr_reads_the_chart(a_d, d_t, expected):
    assert curves.kbr(a_d, d_t).value == pytest.approx(expected, abs=0.02)


def test_kbr_between_curves_matches_the_drawn_curve():
    lines = curves.DATA["kbr"]
    without_15 = curves.across_t_d(1.5, 15, {k: v for k, v in lines.items() if k != "15"})
    assert without_15 == pytest.approx(curves.kbr(1.5, 15).value, abs=0.03)


def test_kbr_outside_the_chart():
    assert curves.kbr(5.0, 5).value == curves.kbr(4.0, 5).value and curves.kbr(5.0, 5).notes
    assert curves.kbr(2.0, 1.2).value == curves.kbr(2.0, 2).value and curves.kbr(2.0, 1.2).notes
    assert curves.kbr(2.0, 31).value is None
    assert curves.kbr(0.4, 5).value is None


def test_cutoffs_limit_kbr():
    assert curves.kbr(1.8, 3, cutoff="B").value == pytest.approx(1.109, abs=0.01)
    assert curves.kbr(1.8, 3, cutoff="A").value == pytest.approx(1.448, abs=0.01)
    assert curves.kbr(3.0, 3, cutoff="B").value == pytest.approx(1.113, abs=0.01)
    assert curves.kbr(3.5, 3, limit=2.0).value == 2.0


@pytest.mark.parametrize(("curve", "w_d", "expected"), [
    ("1", 2.31, 0.95), ("2", 4.15, 0.80), ("3", 5.0, 0.737), ("6", 1.0, 1.0)])
def test_kt(curve, w_d, expected):
    assert curves.kt(curve, w_d).value == pytest.approx(expected, abs=0.015)


def test_transverse_values_from_the_book_example():
    assert curves.ktru("2", 0.74).value == pytest.approx(0.51, abs=0.02)
    assert curves.ktry(0.74).value == pytest.approx(0.86, abs=0.02)
    assert curves.ktru("2", 1.8).value == curves.ktru("2", 1.4).value and curves.ktru("2", 1.8).notes


def test_steel_transverse_interpolates_with_strength():
    at = [curves.ktru_steel(f * curves.KSI, 1.3).value for f in (95, 125, 137.5, 150, 165, 180)]
    assert at[0] == at[1] > at[2] > at[3] > at[4] > at[5]
    assert curves.ktru_steel(220 * curves.KSI, 1.3).value is None


def test_yield_factor():
    assert curves.yield_factor(0.8).value == 1.1
    assert curves.yield_factor(1.6).value == pytest.approx(1.011, abs=0.005)


def test_peaking_factor():
    assert curves.gamma(0.86, 0.85).value == pytest.approx(0.43)          # pod posledni krivkou plati x/2
    assert curves.gamma(1.0, 0.20).value == pytest.approx(0.81, abs=0.02)
    assert curves.gamma(0.3, 0.02).value == pytest.approx(0.99, abs=0.02)
    assert curves.gamma(0.1, 0.4).value == pytest.approx(0.05)
    assert curves.gamma(0.7, 0.225).value == pytest.approx((curves.gamma(0.7, 0.2).value + curves.gamma(0.7, 0.25).value) / 2)
    assert curves.gamma(0.5, 0.0).value == 1.0


def test_gamma_never_falls_with_load_and_never_rises_with_edge_distance():
    for r in (0.01, 0.03, 0.07, 0.12, 0.22, 0.33, 0.42, 0.52, 0.8):
        values = [curves.gamma(x / 50, r).value for x in range(1, 100)]
        assert all(b >= a - 1e-9 for a, b in zip(values, values[1:], strict=False))
        assert all(0 < v <= 1 for v in values)
    for x in (0.2, 0.6, 1.0, 1.5):
        values = [curves.gamma(x, r / 100).value for r in range(0, 80)]
        assert all(b <= a + 1e-9 for a, b in zip(values, values[1:], strict=False))


def test_pin_bending_modulus():
    assert curves.pin_bending_modulus(125 * curves.KSI) == pytest.approx(180 * curves.KSI)
    assert curves.pin_bending_modulus(100 * curves.KSI) == pytest.approx(144 * curves.KSI)
    assert curves.pin_bending_modulus(300 * curves.KSI) == pytest.approx(412 * curves.KSI)

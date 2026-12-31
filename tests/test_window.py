"""Okno: zadávání, zpět a znovu, zatěžovací stavy, soubory, vzhled."""
from dataclasses import replace

import pytest
from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QWheelEvent
from PySide6.QtWidgets import QApplication, QComboBox, QLabel, QMessageBox

from lugger.gui import fitting, main_window
from lugger.gui.charts import CHARTS
from lugger.gui.main_window import EXAMPLE_DIR, EXAMPLES
from lugger.model.project import LoadCase


def enter(field, text):
    field.setText(text)
    field.submit()


@pytest.fixture
def warned(monkeypatch):
    shown = []
    monkeypatch.setattr(main_window.MainWindow, "_complain", lambda self, text, why: shown.append((text, why)))
    return shown


def test_field_changes_the_model_and_undo_returns_it(window):
    field = window.inputs.lug.width
    enter(field, "45,5")
    assert window.session.project.lug.width == 45.5 and field.text() == "45.5"
    window.act_undo.trigger()
    assert window.session.project.lug.width == pytest.approx(38.1) and field.text() == "38.1"
    window.act_redo.trigger()
    assert window.session.project.lug.width == 45.5


@pytest.mark.parametrize("text", ["abc", "", "nan", "inf", "1..2"])
def test_wrong_number_stays_marked_and_blocks_saving(window, warned, tmp_path, text):
    field = window.inputs.lug.width
    enter(field, text)
    assert field.is_rejected and window.session.project.lug.width == pytest.approx(38.1)
    assert not window._save_to(tmp_path / "a.lug") and warned
    field.revert()
    assert window._save_to(tmp_path / "a.lug")


def test_rejected_text_does_not_survive_another_project(window):
    enter(window.inputs.lug.width, "45x")
    window.session.reset(window.session.project)
    assert window.inputs.lug.width.text() == "38.1" and not window.inputs.lug.width.is_rejected


def test_impossible_dimensions_show_the_reason_instead_of_results(window):
    enter(window.inputs.lug.width, "10")
    assert window.session.result is None and window.errors.isVisible()
    assert "šířka" in window.errors.text() and window.results.badge.text() == "Bez výsledků"
    assert not window.act_report.isEnabled()
    window.grab()
    enter(window.inputs.lug.width, "38.1")
    assert not window.errors.isVisible() and window.session.result


def test_removing_the_bushing(window):
    enter(window.inputs.lug.bushing, "")
    assert window.session.project.lug.bushing == 0
    assert not window.inputs.lug.bushed[1].isVisible()
    assert not any(c.kind == "bushing" and c.member == "lug" for c in window.session.case_result.checks)


def test_new_material_drops_a_manual_curve(window, monkeypatch):
    from lugger.gui import input_panel
    box = window.inputs.lug.kt
    box.setCurrentIndex(box.findData("4"))
    box.activated.emit(box.currentIndex())
    assert window.session.project.lug.kt_curve == "4" and window.session.result.lug.kt_curve == "4"
    steel = window.session.project.pin.material

    class Picked:
        def __init__(self, *_args):
            self.chosen = steel

        def exec(self):
            return True
    monkeypatch.setattr(input_panel, "MaterialDialog", Picked)
    window.inputs.lug.material.click()
    lug = window.session.project.lug
    assert lug.material == steel and lug.kt_curve == ""
    assert not window.inputs.lug.grain.isVisible()


def test_load_cases(window):
    table = window.inputs.cases
    window.act_add.trigger()
    assert table.rowCount() == 2 and window.session.case == 1
    table.item(1, 2).setText("90")
    assert window.session.project.cases[1].angle == 90
    table.item(1, 1).setText("moc")
    assert window.session.project.cases[1].force == window.session.project.cases[0].force
    assert table.item(1, 1).text() == "moc" and not window.finish_editing()      # chyba zůstane vidět
    table.item(1, 1).setText("150,000")
    assert not window.finish_editing()                   # 150, nebo 150 tisíc?
    table.item(1, 1).setText("66723")
    assert window.finish_editing()
    window.results.cases.selectRow(0)
    assert window.session.case == 0 and table.currentRow() in (0, 1)
    window.session.select(1)
    window.act_remove.trigger()
    assert len(window.session.project.cases) == 1
    window.inputs.cases.remove_cases()
    assert len(window.session.project.cases) == 1        # poslední stav zůstane


def test_paste_from_excel(window, monkeypatch):
    table, said = window.inputs.cases, []
    monkeypatch.setattr(type(table), "complain", lambda self, text: said.append(text))
    monkeypatch.setattr(type(table), "ask_named", lambda self: False)

    def paste(text):
        QApplication.clipboard().setText(text)
        done = table.paste()
        return done and window.session.project.cases
    assert paste("Název\tSíla\tÚhel\tÚhel vidlice\nA\t1 500,5\t30\nB\t2000\t45\t60\n\n") == (
        LoadCase("A", 1500.5, 30.0), LoadCase("B", 2000.0, 45.0, 60.0))
    assert paste("101\t140000\t90\t0") == (LoadCase("101", 140000.0, 90.0, 0.0),)
    assert paste("1000\n2000\n") == (LoadCase("Stav 1", 1000.0), LoadCase("Stav 2", 2000.0))
    # sloupce podle záhlaví, i v jiném pořadí nebo s mezerou
    assert paste("Force\tAngle\tClevis angle\t\n150000\t90\t0\t\n") == (LoadCase("Stav 1", 150000.0, 90.0, 0.0),)
    assert paste("Case\tForce\tAngle\t\tClevis angle\nA\t100000\t0\t\t90") == (LoadCase("A", 100000.0, 0.0, 90.0),)
    assert paste("Load case\tα oka [°]\tSíla [N]\n7\t30\t500") == (LoadCase("7", 500.0, 30.0),)
    monkeypatch.setattr(type(table), "ask_named", lambda self: True)
    assert paste("7\t1000\t10") == (LoadCase("7", 1000.0, 10.0),)
    monkeypatch.setattr(type(table), "ask_named", lambda self: None)
    before = window.session.project
    for text in ("7\t1000\t10", "nic", "", "A\t1000\t0\nB\t150,000.00\t0", "A\t150,000\t0", "A\t1000\tx\nB\t5\t5",
                 "A\t1000\t10\nB\t2000", "A\t1000\t\t0", "A\t#N/A\t\nB\t1000\t0",
                 "Force\tAngle\tClevis angle\n150000\t90\t0\n#N/A\t10\t0", "A\t1000\t0\t\t90", "P\t#N/A\nB\t1000",
                 "Force\tAngle\tPozn\n1000\t0\t5", "Case\tForce\t\nA\t1000\t45", "150000\t90\t0\n#N/A\t10\t0",
                 "Název\tSíla\tÚhel\nA\t1000\t45\t60"):
        assert not paste(text) and window.session.project == before
    assert len(said) == 12


def test_verdict_badge(window):
    state = window.results.badge.property
    assert state("state") == "ok"
    window.session.change("", lambda p: replace(p, required=9.0))
    assert state("state") == "bad"
    window.session.change("", lambda p: replace(p, required=1.0, cases=(LoadCase("t", 100.0, 180.0),)))
    assert state("state") == "open"


def test_copied_table(window):
    lines = window.results.table_text().splitlines()
    assert len(lines) == 1 + len(window.session.case_result.checks)
    assert all(line.count("\t") == 6 for line in lines)


def test_copied_rf_is_never_rounded_up(window):
    check = window.session.case_result.governing
    force = window.session.project.cases[0].force * check.rf * 1.0001
    window.session.change("", lambda p: replace(p, cases=(LoadCase("a", force),)))
    assert 0.999 < window.session.case_result.governing.rf < 1
    copied = [float(line.split("\t")[6].replace(",", ".")) for line in window.results.table_text().splitlines()[1:]]
    assert min(copied) == 0.999


def test_failed_calculation_keeps_the_open_project(window, monkeypatch):
    from lugger.gui import session
    before = window.session.project
    monkeypatch.setattr(session, "solve", lambda _p: 1 / 0)
    with pytest.raises(ZeroDivisionError):
        window.session.reset(replace(before, title="x"))
    assert window.session.project == before and window.session.result.project == before


def test_rejected_force_survives_other_changes(window):
    table = window.inputs.cases
    window.act_add.trigger()
    table.item(1, 1).setText("150,000.00")
    window.act_add.trigger()                             # nejdřív oprava
    assert table.rowCount() == 2 and table.item(1, 1).text() == "150,000.00" and not window.finish_editing()
    window.session.select(0)
    table.selectRow(0)
    table.remove_cases()
    assert table.rowCount() == 1 and table.item(0, 1).text() == "150,000.00" and not window.finish_editing()
    before = window.session.project
    window.act_undo.trigger()                            # zruší jen odmítnutou hodnotu
    assert window.session.project == before and window.finish_editing()


@pytest.mark.parametrize("text", [
    "Case\tForce [kN]\tAngle\nA\t150\t90", "Stav\tSíla [N]\tÚhel [rad]\nA\t150000\t1,57", "Case\tForce\tAngle\n\tkN\tdeg\nA\t150\t90",
    "Case\tForce, lbf\tAngle\tClevis angle\nA\t150\t90\t0", "150,000.00\t90\t0\n125,000.00\t45\t10", "#N/A\t90\t0",
    "150,000.00\t90\t0\t5", "#HODNOTA!\t1000\t0\t0"])
@pytest.mark.parametrize("answer", [True, False, None])
def test_doubtful_paste_is_never_taken_silently(window, monkeypatch, text, answer):
    table, asked = window.inputs.cases, []
    monkeypatch.setattr(type(table), "complain", lambda self, _t: None)
    monkeypatch.setattr(type(table), "ask_named", lambda self: asked.append(1) or answer)
    before = window.session.project
    QApplication.clipboard().setText(text)
    if table.paste():                                    # jen když člověk sám řekl, že první sloupec jsou názvy
        assert asked and answer
    else:
        assert window.session.project == before


def test_header_words(window):
    from lugger.gui.input_panel import _header
    assert _header(["Force", "Load case angle [deg]"]) == ["force", "angle"]
    assert _header(["Load case", "Load [N]", "Angle [°]"]) == ["name", "force", "angle"]
    assert _header(["Stav", "Síla [N]", "α oka [°]", "α vidlice [°]"]) == ["name", "force", "angle", "clevis"]
    assert _header(["Case", "Force [N]", "α lug [°]", "α clevis [°]"]) == ["name", "force", "angle", "clevis"]
    assert _header(["A", "1000", "0"]) is None and _header(["P", "#N/A"]) is None


def test_language_waits_for_the_rejected_value(window, monkeypatch):
    said = []
    monkeypatch.setattr(type(window), "_complain", lambda self, *a: said.append(a))
    language = window.settings.text("language", "en")
    window.inputs.cases.item(0, 1).setText("150,000.00")
    window.set_look("language", "en" if language == "cs" else "cs")
    assert said and window.settings.text("language", "en") == language
    assert window.inputs.cases.item(0, 1).text() == "150,000.00"
    assert [v for a, k, v, _ in window._looks if k == "language" and a.isChecked()] == [language]
    window.inputs.cases.revert()


def test_failed_change_keeps_input_and_results_together(window, monkeypatch):
    from lugger.gui import session
    before, result = window.session.project, window.session.result
    monkeypatch.setattr(session, "solve", lambda _p: 1 / 0)
    with pytest.raises(ZeroDivisionError):
        window.session.change("x", lambda p: replace(p, gap=9.0))
    assert window.session.project == before and window.session.result is result


def test_rf_just_below_one_is_not_shown_as_one():
    from lugger.labels import rf_text
    assert rf_text(0.9999999999999012) == "0.99" and rf_text(1.0) == "1.00"


def test_files(window, warned, tmp_path):
    path = tmp_path / "závěs.lug"
    enter(window.inputs.lug.width, "50")
    assert window.isWindowModified()
    assert window._save_to(path) and not window.isWindowModified()
    before = window.session.project
    window.session.reset(replace(before, title="x"))
    assert window.open_path(path) and window.session.project == before
    assert window.settings.recent() == [str(path)]
    broken = tmp_path / "b.lug"
    broken.write_text("{}", encoding="utf-8")
    assert not window.open_path(broken) and window.session.project == before
    assert not window.open_path(tmp_path / "missing.lug") and len(warned) == 2


def test_unsaved_work_is_not_lost(window, monkeypatch):
    enter(window.inputs.lug.width, "50")
    monkeypatch.setattr(QMessageBox, "exec", lambda self: None)       # zavřený dialog = zůstat
    window.new()
    assert window.session.project.lug.width == 50
    window.close()
    assert window.isVisible()


@pytest.mark.parametrize("name", EXAMPLES)
def test_examples(window, name):
    window.session.history.mark_saved()
    assert window.open_example(EXAMPLE_DIR / name)
    assert window.session.path is None and window.session.result.complete
    window.tabs.setCurrentIndex(1)
    for i in range(len(CHARTS)):
        window.charts.chart.setCurrentIndex(i)
        assert not window.grab().isNull()


@pytest.mark.parametrize("theme", ["grey", "light", "dark"])
@pytest.mark.parametrize("language", ["cs", "en"])
def test_look(window, app, theme, language):
    window.set_look("theme", theme)
    window.set_look("language", language)
    app.processEvents()
    enter(window.inputs.lug.width, "44")
    assert window.session.project.lug.width == 44 and window.act_undo.isEnabled()
    assert window.tabs.tabText(0) == {"cs": "Výkres", "en": "Drawing"}[language]
    assert not window.grab().isNull()


def test_fitting_factor_by_joint(window, monkeypatch):
    def pick(dialog):
        assert not dialog.use.isEnabled()            # 1,15 patří dvěma druhům spoje
        dialog.table.selectRow(dialog.table.rowCount() - 1)
        dialog.accept()
        return dialog.result()
    monkeypatch.setattr(fitting.FittingDialog, "exec", pick)
    window.inputs._pick_fitting()
    assert window.session.project.fitting == 4.45
    window.session.undo()
    assert window.session.project.fitting == 1.15


def test_wheel_keeps_every_choice(window, app):
    before = window.session.project
    boxes = [b for b in window.findChildren(QComboBox) if b.count() > 1]
    assert len(boxes) > 8
    for box in boxes:
        box.setFocus()
        for turn in (-120, 120):
            chosen, middle = box.currentIndex(), box.rect().center()
            wheel = QWheelEvent(QPointF(middle), QPointF(box.mapToGlobal(middle)), QPoint(), QPoint(0, turn),
                                Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier, Qt.ScrollPhase.NoScrollPhase, False)
            app.sendEvent(box, wheel)
            assert box.currentIndex() == chosen
            assert not wheel.isAccepted()            # nepřijatou událost dostane panel pod ním a posune se
    assert window.session.project == before


def test_units_stand_next_to_the_names(window):
    texts = {label.text() for label in window.inputs.findChildren(QLabel)}
    assert {"Šířka W [mm]", "Průřez výkovku [cm²]", "Dovolené ohybové napětí Fb [MPa]"} <= texts
    assert not texts & {"mm", "cm²", "MPa"}


def test_long_material_name_does_not_push_fields_out(window, app):
    before = window.inputs.widget().minimumSizeHint().width()
    window.session.change("", lambda p: replace(p, lug=replace(p.lug, material=replace(p.lug.material, name="x" * 200))))
    app.processEvents()
    assert "x" * 200 in window.inputs.lug.material.toolTip()
    assert window.inputs.widget().minimumSizeHint().width() == before


def test_factors_reach_the_prescribed_totals():
    factors = {kind: factor * fitting.SAFETY for kind, factor, _ in fitting.KINDS}
    assert factors["Závěs kormidla"] >= 6.67 and factors["Pohyblivý spoj v řízení táhly"] >= 3.33 - 1e-9
    assert factors["Pohyblivý spoj v lanovém řízení"] >= 2.0

import json

import pytest
from PySide6.QtWidgets import QMessageBox

from lugger.gui import materials
from lugger.gui.materials import MaterialDialog, MaterialEditor, own_materials, save_own
from lugger.gui.settings import materials_file
from lugger.model.material import library


def test_filter_and_choice(app):
    current = next(m for m in library() if m.form == "plate" and m.name.startswith("7075"))
    dialog = MaterialDialog(current)
    assert dialog.current()[0] == current
    dialog.search.setText("7050 T7451")
    assert dialog.shown and all("7050-T7451" in m.name for m, _ in dialog.shown)
    dialog.table.selectRow(0)
    dialog.accept()
    assert dialog.chosen.name == "7050-T7451"


def test_own_material_is_saved_and_offered(app, monkeypatch):
    dialog = MaterialDialog(None)
    dialog.table.selectRow(0)

    def fill(editor):
        editor.name.setText("Moje 7075")
        editor.fields["Ftu L"].setText("555,5")
        editor.accept()
        return bool(editor.result())
    monkeypatch.setattr(MaterialEditor, "exec", fill)
    dialog.copy_material()
    assert dialog.current()[1] and own_materials()[0].tension("L") == 555.5
    assert MaterialDialog(None).shown[0][0].name == "Moje 7075"
    monkeypatch.setattr(QMessageBox, "question", lambda *a: QMessageBox.StandardButton.Yes)
    dialog.drop_material()
    assert own_materials() == []


@pytest.mark.parametrize(("field", "text"), [("Ftu L", "x"), ("Ftu L", "-5"), ("Fty L", "9000"), ("Fty L", "")])
def test_wrong_values_keep_the_editor_open(app, field, text):
    editor = MaterialEditor(library()[0])
    editor.fields[field].setText(text)
    editor.accept()
    assert not editor.result() and editor.material == library()[0]


def test_damaged_library_is_reported_and_kept(app, monkeypatch):
    shown = []
    monkeypatch.setattr(materials.QMessageBox, "warning", lambda *a: shown.append(a))
    save_own([library()[0]])
    path = materials_file()
    path.write_text(json.dumps([{"name": "x"}]), encoding="utf-8")
    dialog = MaterialDialog(None)
    dialog.table.selectRow(0)
    dialog._selection()
    assert shown and not dialog.copy.isEnabled() and json.loads(path.read_text(encoding="utf-8")) == [{"name": "x"}]


def test_steel_has_one_strength(app):
    steel = next(m for m in library() if m.steel)
    editor = MaterialEditor(steel)
    editor.fields["Ftu LT"].setText("900")
    editor.accept()
    assert not editor.result()                           # různé hodnoty se tiše nepřepíšou
    for grain in ("L", "ST"):
        editor.fields[f"Ftu {grain}"].clear()
        editor.fields[f"Fty {grain}"].clear()
    editor.fields["Fty LT"].setText("800")
    editor.accept()
    assert editor.material.ftu == (900, 900, 900) and editor.material.fty == (800, 800, 800)


def test_aluminium_needs_the_stock_thickness(app):
    editor = MaterialEditor(next(m for m in library() if m.name == "7075-T651"))
    editor.stock.clear()
    editor.accept()
    assert not editor.result()
    editor.stock.setText("50.8")
    editor.accept()
    assert editor.result() and editor.material.stock == 50.8


def test_search_never_moves_the_selection_to_another_material(app):
    current = next(m for m in library() if m.name == "7075-T651")
    dialog = MaterialDialog(current)
    dialog.search.setText("4130")
    assert dialog.shown and dialog.current() is None and not dialog.use.isEnabled()
    dialog.search.setText("7075")
    dialog.select(current)
    dialog.search.setText("7075-T651")
    assert dialog.current()[0] == current


def test_ampersand_in_a_name_is_shown(window):
    from dataclasses import replace

    from PySide6.QtWidgets import QPushButton
    steel = next(m for m in library() if m.name == "4130 N&T" and m.stock)
    window.session.change("m", lambda p: replace(p, lug=replace(p.lug, material=steel)))
    assert "4130 N&&T, ≤ 4.77 mm" in [b.text() for b in window.findChildren(QPushButton)]      # && = jeden znak & v popisku

"""Knihovna materiálů: výběr, vlastní materiály a jejich úprava."""
from __future__ import annotations

import json
import os
from collections.abc import Callable
from dataclasses import asdict

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..i18n import tr
from ..labels import FORMS
from ..model.material import FAMILIES, GRAINS, Material, library, material_from
from ..model.material import FORMS as FORM_KEYS
from .fields import mark_invalid, number_from, number_text
from .settings import materials_file


class DamagedLibrary(ValueError):
    pass


def own_materials() -> list[Material]:
    """Vlastní materiály. Poškozený soubor se nesmí tiše přepsat, proto se chyba pouští dál."""
    path = materials_file()
    if not path.exists():
        return []
    try:
        return [material_from(m) for m in json.loads(path.read_text(encoding="utf-8"))]
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        raise DamagedLibrary(str(path)) from e


def save_own(materials: list[Material]) -> None:
    path = materials_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    draft = path.with_suffix(".tmp")
    draft.write_text(json.dumps([asdict(m) for m in materials], ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(draft, path)


def _value(value: float | None) -> str:
    return "–" if value is None else f"{value:.0f}"


class MaterialEditor(QDialog):
    """Hodnoty vlastního materiálu. Prázdná pevnost znamená, že ji zdroj neuvádí."""

    def __init__(self, material: Material, parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle(tr("Vlastní materiál"))
        self.material = material
        form = QFormLayout()
        self.name = QLineEdit(material.name)
        self.span = QLineEdit(material.span)
        self.family, self.form = QComboBox(), QComboBox()
        for key in FAMILIES:
            self.family.addItem(tr("ocel") if key == "steel" else key, key)
        for key in FORM_KEYS:
            self.form.addItem(tr(FORMS[key]), key)
        self.family.setCurrentIndex(self.family.findData(material.family))
        self.form.setCurrentIndex(self.form.findData(material.form))
        self.stock = QLineEdit(number_text(material.stock) if material.stock else "")
        self.source = QLineEdit(material.source)
        form.addRow(tr("Název"), self.name)
        form.addRow(tr("Rozsah tloušťky (popis)"), self.span)
        form.addRow(tr("Křivky podle"), self.family)
        form.addRow(tr("Polotovar"), self.form)
        form.addRow(tr("Největší tloušťka polotovaru [mm]"), self.stock)
        grid = QGridLayout()
        for i, head in enumerate(("L", "LT", "ST")):
            grid.addWidget(QLabel(head), 0, i + 1)
        self.fields: dict[str, QLineEdit] = {}
        for row, (key, values) in enumerate((("Ftu", material.ftu), ("Fty", material.fty)), 1):
            grid.addWidget(QLabel(f"{key} [MPa]"), row, 0)
            for i, value in enumerate(values):
                self.fields[f"{key} {GRAINS[i]}"] = field = QLineEdit("" if value is None else number_text(value))
                grid.addWidget(field, row, i + 1)
        for row, (key, value) in enumerate((("Fcy", material.fcy), ("Fsu", material.fsu)), 3):
            grid.addWidget(QLabel(f"{key} [MPa]"), row, 0)
            self.fields[key] = field = QLineEdit("" if value is None else number_text(value))
            grid.addWidget(field, row, 1)
        buttons = QDialogButtonBox()
        ok = buttons.addButton(tr("Uložit"), QDialogButtonBox.ButtonRole.AcceptRole)
        ok.setDefault(True)
        buttons.addButton(tr("Zrušit"), QDialogButtonBox.ButtonRole.RejectRole)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        box = QVBoxLayout(self)
        box.addLayout(form)
        box.addLayout(grid)
        source = QFormLayout()
        source.addRow(tr("Zdroj hodnot"), self.source)
        box.addLayout(source)
        note = QLabel(tr("Rodina a polotovar určují jen volbu křivek. Prázdná pevnost se bere jako neznámá."), objectName="hint")
        note.setWordWrap(True)
        box.addWidget(note)
        box.addWidget(buttons)

    def _read(self, field: QLineEdit, empty: float | None) -> float | None:
        text = field.text().strip()
        if not text:
            return empty
        value = number_from(text)
        if not 0 < value < 1e5:
            raise ValueError(text)
        return value

    def accept(self) -> None:
        good = bool(self.name.text().strip())
        mark_invalid(self.name, None if good else tr("Zadejte název."))
        numbers: dict[str, float | None] = {}
        for key, field in {**self.fields, "stock": self.stock}.items():
            try:
                numbers[key] = self._read(field, 0.0 if key == "stock" else None)
                mark_invalid(field, None)
            except ValueError:
                mark_invalid(field, tr("Zadejte kladné číslo."))
                good = False
        for grain in GRAINS:
            u, y = numbers.get(f"Ftu {grain}"), numbers.get(f"Fty {grain}")
            if good and ((u is None) != (y is None) or u is not None and y > u):
                mark_invalid(self.fields[f"Fty {grain}"], tr("Fty musí být zadané spolu s Ftu a nesmí být větší."))
                good = False
        if good and self.family.currentData() != "steel" and not numbers["stock"]:
            mark_invalid(self.stock, tr("Podle tloušťky polotovaru se volí křivky, u hliníku ji zadejte."))
            good = False
        if good and self.family.currentData() == "steel":
            # ocel se počítá jako stejná ve všech směrech
            same = {(numbers[f"Ftu {g}"], numbers[f"Fty {g}"]) for g in GRAINS} - {(None, None)}
            if len(same) > 1:
                mark_invalid(self.fields["Ftu L"], tr("Ocel má jednu pevnost pro všechny směry, zadejte nejnižší."))
                good = False
            for g in GRAINS if len(same) == 1 else ():
                numbers[f"Ftu {g}"], numbers[f"Fty {g}"] = next(iter(same))
        if not good:
            return
        self.material = Material(
            self.name.text().strip(), self.family.currentData(), self.form.currentData(),
            tuple(numbers[f"Ftu {g}"] for g in GRAINS), tuple(numbers[f"Fty {g}"] for g in GRAINS),  # type: ignore[arg-type]
            numbers["Fcy"], numbers["Fsu"], numbers["stock"] or 0.0, self.span.text().strip(), self.source.text().strip())
        super().accept()


class MaterialDialog(QDialog):
    """Tabulka materiálů s filtrem. Vybraný materiál je v ``chosen``."""
    HEAD = ("Materiál", "Polotovar", "Tloušťka", "Ftu L", "Ftu LT", "Ftu ST", "Fty L", "Fty LT", "Fty ST", "Fcy", "Fsu", "Zdroj")

    def __init__(self, current: Material | None, steel_first: bool = False, parent: QWidget | None = None,
                 browse: bool = False):
        super().__init__(parent)
        self.setWindowTitle(tr("Materiály"))
        self.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint)
        self.resize(1080, 620)
        self.chosen: Material | None = None
        self.damaged = False
        try:
            self.own = own_materials()
        except DamagedLibrary as e:
            self.own, self.damaged = [], True
            QMessageBox.warning(parent, "LUGGER", tr("Soubor s vlastními materiály {path} je poškozený. Program ho nezmění.", path=str(e)))
        self.base = library()
        self.shown: list[tuple[Material, bool]] = []
        self.search = QLineEdit(placeholderText=tr("Hledat, například 7075 nebo výkovek"), clearButtonEnabled=True)
        self.search.textChanged.connect(self.fill)
        self.form = QComboBox()
        self.form.addItem(tr("všechny polotovary"), "")
        for key in FORM_KEYS:
            self.form.addItem(tr(FORMS[key]), key)
        if steel_first:
            self.form.setCurrentIndex(self.form.findData("steel"))
        self.browse = browse                         # jen prohlížení a úpravy vlastních
        self.form.currentIndexChanged.connect(self.fill)
        self.table = QTableWidget(0, len(self.HEAD))
        self.table.setHorizontalHeaderLabels([tr(h) for h in self.HEAD])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().hide()
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.itemSelectionChanged.connect(self._selection)
        self.table.itemDoubleClicked.connect(lambda _i: self.accept())
        top = QHBoxLayout()
        top.addWidget(self.search, 1)
        top.addWidget(self.form)
        self.copy = QPushButton(tr("Upravit kopii…"))
        self.edit = QPushButton(tr("Upravit…"))
        self.drop = QPushButton(tr("Smazat"))
        self.use = QPushButton(tr("Použít"), objectName="primary")
        self.use.setDefault(True)
        self.use.setVisible(not browse)
        cancel = QPushButton(tr("Zavřít") if browse else tr("Zrušit"))
        for button, run in ((self.copy, self.copy_material), (self.edit, self.edit_material), (self.drop, self.drop_material),
                            (self.use, self.accept), (cancel, self.reject)):
            button.clicked.connect(lambda _=False, run=run: run())
        bottom = QHBoxLayout()
        for w in (self.copy, self.edit, self.drop):
            bottom.addWidget(w)
        bottom.addStretch(1)
        bottom.addWidget(cancel)
        bottom.addWidget(self.use)
        note = QLabel(tr("Pevnosti v MPa. MIL-HDBK-5J je zrušená příručka, pro průkaz použijte platné hodnoty."), objectName="hint")
        note.setWordWrap(True)
        box = QVBoxLayout(self)
        box.addLayout(top)
        box.addWidget(self.table, 1)
        box.addWidget(note)
        box.addLayout(bottom)
        self.fill()
        self.select(current)

    def fill(self) -> None:
        words = self.search.text().lower().split()
        form = self.form.currentData()
        now = self.current()
        self.shown = []
        for material, own in [*((m, True) for m in self.own), *((m, False) for m in self.base)]:
            text = f"{material.name} {material.span} {tr(FORMS[material.form])} {material.source}".lower()
            if (not form or material.form == form) and all(w in text for w in words):
                self.shown.append((material, own))
        self.table.setRowCount(len(self.shown))
        for row, (m, own) in enumerate(self.shown):
            cells = [m.name + (" *" if own else ""), tr(FORMS[m.form]), m.span, *map(_value, m.ftu), *map(_value, m.fty), _value(m.fcy),
                     _value(m.fsu), m.source]
            for column, text in enumerate(cells):
                item = QTableWidgetItem(text)
                if 3 <= column <= 10:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                if own and column == 0:
                    item.setToolTip(tr("Vlastní materiál"))
                self.table.setItem(row, column, item)
        self.table.clearSelection()                  # jinak by zůstal označený řádek, na kterém je teď jiný materiál
        self.select(now[0] if now else None)
        self._selection()

    def current(self) -> tuple[Material, bool] | None:
        rows = self.table.selectionModel().selectedRows() if self.table.selectionModel() else []
        return self.shown[rows[0].row()] if rows and rows[0].row() < len(self.shown) else None

    def select(self, material: Material | None) -> None:
        for row, (m, _own) in enumerate(self.shown):
            if m == material:
                self.table.selectRow(row)
                self.table.scrollToItem(self.table.item(row, 0), QAbstractItemView.ScrollHint.PositionAtCenter)
                return

    def _selection(self) -> None:
        now = self.current()
        self.use.setEnabled(now is not None)
        self.copy.setEnabled(now is not None and not self.damaged)
        for button in (self.edit, self.drop):
            button.setEnabled(now is not None and now[1])

    def copy_material(self) -> None:
        now = self.current()
        if now:
            self._edit(now[0], lambda new: self.own.append(new))

    def edit_material(self) -> None:
        now = self.current()
        if now and now[1]:
            at = self.own.index(now[0])
            self._edit(now[0], lambda new: self.own.__setitem__(at, new))

    def _edit(self, material: Material, store: Callable[[Material], object]) -> None:
        editor = MaterialEditor(material, self)
        if editor.exec():
            before = list(self.own)
            store(editor.material)
            if self._save(before):
                self.search.clear()
                self.form.setCurrentIndex(0)
                self.fill()
                self.select(editor.material)

    def drop_material(self) -> None:
        now = self.current()
        if now and now[1] and QMessageBox.question(
                self, "LUGGER", tr("Smazat vlastní materiál {name}?", name=now[0].name)) == QMessageBox.StandardButton.Yes:
            before = list(self.own)
            self.own.remove(now[0])
            if self._save(before):
                self.fill()

    def _save(self, before: list[Material]) -> bool:
        try:
            save_own(self.own)
            return True
        except OSError as e:
            self.own = before
            QMessageBox.warning(self, "LUGGER", tr("Vlastní materiály nejde uložit: {why}", why=str(e)))
            return False

    def accept(self) -> None:
        now = self.current()
        if now and not self.browse:
            self.chosen = now[0]
            super().accept()

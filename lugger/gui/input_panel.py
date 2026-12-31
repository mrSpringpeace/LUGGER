"""Zadání: rozměry, materiály, zatížení a pravidla posouzení."""
from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import replace

from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor, QKeySequence
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QCheckBox,
    QComboBox,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QTableWidget,
    QTableWidgetItem,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ..calc import select
from ..i18n import tr
from ..labels import curve_name
from ..model.material import GRAINS, Material
from ..model.project import LoadCase, Lug, Project
from .fields import CommitField, force_from, number_from, number_text
from .fitting import FittingDialog
from .materials import MaterialDialog
from .session import Session

Get = Callable[[Project], object]
Put = Callable[[Project, object], Project]


class Section(QWidget):
    """Sbalitelná část panelu s mřížkou popisek – pole – jednotka."""

    def __init__(self, title: str, open_: bool = True):
        super().__init__()
        self.head = QToolButton(objectName="collapsibleHeader", text=title, checkable=True, checked=open_)
        self.head.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.head.setSizePolicy(self.head.sizePolicy().Policy.Expanding, self.head.sizePolicy().Policy.Fixed)
        self.body = QWidget()
        self.grid = QGridLayout(self.body)
        self.grid.setContentsMargins(6, 6, 6, 8)
        self.grid.setHorizontalSpacing(8)
        self.grid.setVerticalSpacing(5)
        self.grid.setColumnStretch(1, 1)
        box = QVBoxLayout(self)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(0)
        box.addWidget(self.head)
        box.addWidget(self.body)
        self.head.toggled.connect(self._toggle)
        self._toggle(open_)

    def _toggle(self, on: bool) -> None:
        self.head.setArrowType(Qt.ArrowType.DownArrow if on else Qt.ArrowType.RightArrow)
        self.body.setVisible(on)

    def add(self, label: str, widget: QWidget, unit: str = "", tip: str = "") -> list[QWidget]:
        """Přidá řádek a vrátí jeho prvky, aby se dal skrýt."""
        row = self.grid.rowCount()
        text = QLabel(label)
        text.setToolTip(tip)
        if tip:
            widget.setToolTip(tip)
        self.grid.addWidget(text, row, 0)
        parts = [text, widget]
        if unit:
            self.grid.addWidget(widget, row, 1)
            mark = QLabel(unit, objectName="value")
            self.grid.addWidget(mark, row, 2)
            parts.append(mark)
        else:
            self.grid.addWidget(widget, row, 1, 1, 2)
        return parts

    def add_wide(self, widget: QWidget) -> list[QWidget]:
        self.grid.addWidget(widget, self.grid.rowCount(), 0, 1, 3)
        return [widget]


class Form:
    """Pole navázaná na hodnotu v zadání. ``refresh`` je naplní, změna projde přes ``Session``."""

    def __init__(self, session: Session):
        self.session = session
        self.updates: list[Callable[[Project], None]] = []

    def refresh(self) -> None:
        for update in self.updates:
            update(self.session.project)

    def number(self, label: str, get: Get, put: Put, empty: float | None = None) -> CommitField:
        """Číselné pole; ``empty`` je hodnota, která se ukazuje a zadává jako prázdná."""
        def commit(text: str) -> str | None:
            if not text and empty is not None:
                value = empty
            else:
                try:
                    value = number_from(text)
                except ValueError:
                    return tr("Zadejte číslo.")
            self.session.change(label, lambda p: put(p, value))
            return None

        field = CommitField(commit)
        self.updates.append(lambda p: field.show_text(
            "" if empty is not None and get(p) == empty else number_text(get(p))))  # type: ignore[arg-type]
        return field

    def choice(self, label: str, get: Get, put: Put, options: Callable[[Project], list[tuple[str, object]]]) -> QComboBox:
        box = QComboBox()
        box.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        box.setMinimumContentsLength(8)
        box.activated.connect(lambda _i: self.session.change(label, lambda p: put(p, box.currentData())))

        def update(project: Project) -> None:
            wanted = options(project)
            if [(box.itemText(i), box.itemData(i)) for i in range(box.count())] != wanted:
                box.clear()
                for text, key in wanted:
                    box.addItem(text, key)
            box.setCurrentIndex([key for _, key in wanted].index(get(project)))
        self.updates.append(update)
        return box

    def flag(self, text: str, get: Get, put: Put) -> QCheckBox:
        box = QCheckBox(text)
        box.clicked.connect(lambda on: self.session.change(text, lambda p: put(p, on)))
        self.updates.append(lambda p: box.setChecked(bool(get(p))))
        return box

    def material(self, label: str, get: Get, put: Put, steel_first: bool = False) -> QPushButton:
        button = QPushButton()
        button.setStyleSheet("text-align: left;")

        def pick() -> None:
            now: Material | None = get(self.session.project)  # type: ignore[assignment]
            dialog = MaterialDialog(now, steel_first and (now is None or now.steel), button.window())
            if dialog.exec() and dialog.chosen:
                self.session.change(label, lambda p: put(p, dialog.chosen))

        def update(project: Project) -> None:
            material: Material | None = get(project)  # type: ignore[assignment]
            button.setText(material.title if material else tr("Vyberte…"))
            button.setToolTip(material.source if material else "")
        button.clicked.connect(lambda _=False: pick())
        self.updates.append(update)
        return button


class LugSection(Section):
    """Rozměry a materiál jednoho oka; stejné pro vnitřní oko i rameno vidlice."""

    def __init__(self, form: Form, which: str, title: str):
        super().__init__(title)
        self.which = which

        def get(name: str) -> Get:
            return lambda p: getattr(getattr(p, which), name)

        def put(name: str) -> Put:
            return lambda p, v: replace(p, **{which: replace(getattr(p, which), **{name: v})})

        def field(name: str, label: str, empty: float | None = None) -> CommitField:
            return form.number(f"{title}: {label}", get(name), put(name), empty)
        self.width = field("width", tr("šířka"))
        self.edge = field("edge", tr("vzdálenost k čelu"))
        self.thickness = field("thickness", tr("tloušťka"))
        self.add(tr("Šířka W"), self.width, "mm")
        self.add(tr("Od středu díry k čelu a"), self.edge, "mm")
        self.add(tr("Tloušťka t2") if which == "lug" else tr("Tloušťka jednoho ramene t1"), self.thickness, "mm")
        self.add(tr("Konec oka"), form.choice(f"{title}: {tr('konec oka')}", get("end"), put("end"), lambda _p: [
            (tr("zaoblený R = W/2"), "round"), (tr("hranatý"), "square")]))
        self.material = form.material(f"{title}: {tr('materiál')}", get("material"), self._put_material)
        self.add(tr("Materiál"), self.material)
        grains = [(g, g) for g in GRAINS]
        self.grain = form.choice(f"{title}: {tr('směr vláken')}", get("grain"), put("grain"), lambda _p: grains)
        self.across = form.choice(f"{title}: {tr('směr vláken')}", get("grain_across"), put("grain_across"), lambda _p: grains)
        self.aluminium = [
            *self.add(tr("Vlákna podél osy oka"), self.grain, tip=tr("Směr polotovaru, který leží v ose oka.")),
            *self.add(tr("Vlákna napříč okem"), self.across, tip=tr("Směr polotovaru, který leží v rovině oka kolmo k ose."))]
        self.hand = self.add(tr("Průřez výkovku"), field("billet_area", tr("průřez výkovku"), 0.0), "cm²",
                             tr("Plocha průřezu ručního výkovku, podle ní se volí křivka."))
        self.die = self.add_wide(form.flag(tr("Dělicí rovina kolmo k příčnému směru"), get("parting_normal"), put("parting_normal")))
        self.bushing = field("bushing", tr("pouzdro"), 0.0)
        self.bushing.setPlaceholderText(tr("bez pouzdra"))
        self.add(tr("Vnější průměr pouzdra"), self.bushing, "mm")
        self.bushed = self.add(tr("Materiál pouzdra"), form.material(
            f"{title}: {tr('materiál pouzdra')}", get("bushing_material"), put("bushing_material"), True))
        self.kt = form.choice(f"{title}: {tr('křivka')} k_t", get("kt_curve"), put("kt_curve"),
                              lambda p: self._curves(select.kt_curve(getattr(p, which)).curve, select.KT_CURVES))
        self.ktru = form.choice(f"{title}: {tr('křivka')} k_tru", get("ktru_curve"), put("ktru_curve"),
                                lambda p: self._curves(select.ktru_curve(replace(getattr(p, which), ktru_curve="")).curve,
                                                       select.ktru_choices(getattr(p, which).material)))
        self.add(tr("Křivka k_t"), self.kt, tip=tr("Tah v oslabeném průřezu. Ruční volba má přednost před materiálem."))
        self.add(tr("Křivka k_tru"), self.ktru, tip=tr("Příčné zatížení. Ruční volba má přednost před materiálem."))
        form.updates.append(self._rows)

    def _put_material(self, project: Project, material: object) -> Project:
        """Nový materiál ruší ruční volbu křivek, patřila k tomu předchozímu."""
        lug = replace(getattr(project, self.which), material=material, kt_curve="", ktru_curve="")
        return replace(project, **{self.which: lug})

    @staticmethod
    def _curves(auto: str | None, keys: tuple[str, ...]) -> list[tuple[str, object]]:
        return [(tr("podle materiálu ({c})", c=curve_name(auto)), ""), *((curve_name(k), k) for k in keys)]

    def _rows(self, project: Project) -> None:
        lug: Lug = getattr(project, self.which)
        for parts, shown in ((self.aluminium, not lug.material.steel), (self.hand, lug.material.form == "hand"),
                             (self.die, lug.material.form == "die"), (self.bushed, lug.bushing > 0)):
            for w in parts:
                w.setVisible(shown)


def _is_number(text: str) -> bool:
    try:
        number_from(text)
        return True
    except ValueError:
        return False


COLUMNS = ("name", "force", "angle", "clevis")


def _header(cells: list[str]) -> list[str] | None:
    """Význam sloupců podle záhlaví. ``None``: řádek není srozumitelné záhlaví, čte se jako stav."""
    found = []
    for i, cell in enumerate(cells):
        text = cell.lower()
        if re.search(r"\b([kmg]n|dan|lbs?|lbf|klbf?|kips?|kgf?|t|rad|mrad)\b", text):
            return None                              # jiné jednotky než N a stupně by se tiše spletly
        if not text:
            kind = ""
        elif re.search(r"úhel|uhel|angle|alpha|alfa|α", text):
            kind = "clevis" if re.search(r"vidl|clevis", text) else "angle"
        elif re.search(r"síl[ay]|sila|force", text):
            kind = "force"
        elif re.search(r"\b(stav|case|název|nazev|name|označení|id)\b", text):
            kind = "name"
        elif re.search(r"zatížení|zatizeni|load", text) or re.fullmatch(r"(pu?|fu?)\s*([\[(].*)?", text):
            kind = "force"
        elif i == 0 and not _is_number(cell):
            kind = "name"
        else:
            return None
        if kind and kind in found:
            return None
        found.append(kind)
    return found if "force" in found and (len(found) == 1 or len(set(found) - {""}) > 1) else None


class CaseTable(QTableWidget):
    """Zatěžovací stavy. Řádky jde vložit z Excelu přes Ctrl+V."""

    def __init__(self, session: Session):
        super().__init__(0, 4)
        self.session = session
        self._filling = False
        self._bad: dict[tuple[int, int], str] = {}       # odmítnuté texty, zůstávají v buňkách k opravě
        self.setHorizontalHeaderLabels([tr("Stav"), tr("Síla [N]"), tr("α oka [°]"), tr("α vidlice [°]")])
        self.horizontalHeaderItem(2).setToolTip(tr("Úhel síly od osy oka: 0° tah v ose, 90° příčně, 180° tlak k patce."))
        self.horizontalHeaderItem(3).setToolTip(tr("Úhel síly od osy vidlice. Prázdné znamená stejný jako u oka."))
        self.verticalHeader().hide()
        self.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setMinimumHeight(130)
        self.cellChanged.connect(self._edited)
        self.itemSelectionChanged.connect(self._selected)

    def refresh(self) -> None:
        self._filling = True
        cases = self.session.project.cases
        if len(cases) != self.rowCount():
            self._bad.clear()
        self.setRowCount(len(cases))
        for row, case in enumerate(cases):
            texts = (case.name, number_text(case.force), number_text(case.angle),
                     "" if case.clevis_angle is None else number_text(case.clevis_angle))
            for column, text in enumerate(texts):
                item = self.item(row, column)
                if item is None:
                    item = QTableWidgetItem()
                    if column:
                        item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                    self.setItem(row, column, item)
                wrong = self._bad.get((row, column))
                item.setText(text if wrong is None else wrong)
                item.setBackground(QBrush() if wrong is None else QColor(192, 57, 43, 90))
                item.setToolTip("" if wrong is None else tr("Zadejte číslo bez oddělovače tisíců. Esc změnu zruší."))
        self._filling = False
        self.show_case()

    def show_case(self) -> None:
        rows = {i.row() for i in self.selectedIndexes()}
        if self.session.case not in rows and self.rowCount():
            self._filling = True
            self.selectRow(self.session.case)
            self._filling = False

    def _selected(self) -> None:
        if not self._filling and self.currentRow() >= 0:
            self.session.select(self.currentRow())

    def _edited(self, row: int, column: int) -> None:
        if self._filling:
            return
        text = self.item(row, column).text().strip()
        name = ("name", "force", "angle", "clevis_angle")[column]
        try:
            value = text if column == 0 else None if column == 3 and not text else (
                force_from if column == 1 else number_from)(text)
        except ValueError:
            self._bad[row, column] = text
            self.refresh()
            return
        self._bad.pop((row, column), None)
        cases = list(self.session.project.cases)
        cases[row] = replace(cases[row], **{name: value})
        self.session.change(tr("Zatížení"), lambda p: replace(p, cases=tuple(cases)))
        self.refresh()                               # i když se hodnota nezměnila, zmizí označení chyby

    @property
    def is_rejected(self) -> bool:
        return bool(self._bad)

    def revert(self) -> None:
        self._bad.clear()
        self.refresh()

    def show_rejected(self) -> bool:
        """Odmítnutou hodnotu je potřeba nejdřív opravit nebo zrušit."""
        if self._bad:
            self.setCurrentCell(*min(self._bad))
        return bool(self._bad)

    def add_case(self) -> None:
        if self.show_rejected():
            return
        cases = self.session.project.cases
        names = {c.name for c in cases}
        name = next(f"{tr('Stav')} {n}" for n in range(1, len(cases) + 2) if f"{tr('Stav')} {n}" not in names)
        last = cases[self.session.case] if cases else LoadCase("", 10000.0)
        new = (*cases, replace(last, name=name))
        self.session.change(tr("Nový stav"), lambda p: replace(p, cases=new))
        self.session.select(len(new) - 1)

    def remove_cases(self) -> None:
        gone = {i.row() for i in self.selectedIndexes()} or {self.session.case}
        left = tuple(c for i, c in enumerate(self.session.project.cases) if i not in gone)
        if left:                                 # aspoň jeden stav zůstane
            self._bad = {(r - sum(g < r for g in gone), c): text for (r, c), text in self._bad.items() if r not in gone}
            self._filling = True
            self.setRowCount(len(left))
            self._filling = False
            self.session.change(tr("Smazání stavu"), lambda p: replace(p, cases=left))

    def paste(self) -> bool:
        """Řádky z Excelu: název, síla, úhel a případně úhel vidlice. Vloží se všechny, nebo žádný."""
        rows = [[c.strip() for c in line.split("\t")] for line in QApplication.clipboard().text().splitlines()]
        rows = [r for r in rows if any(r)]
        if not rows:
            return False
        width = max(max(i for i, c in enumerate(r) if c) for r in rows) + 1       # bez prázdných sloupců na konci
        rows = [(r + [""] * width)[:width] for r in rows]
        columns = _header(rows[0])
        if columns:
            rows = rows[1:]
            if not rows:
                return False
        else:
            named: bool | None = width > 1
            # u čtyř sloupců je první název, ledaže vypadá jako síla s oddělovači
            doubt = r"[+\-.,#\d]" if width < 4 else r"[+\-]?\d+[.,\s]\d"
            if width > 1 and any(re.match(doubt, r[0]) for r in rows):
                named = self.ask_named()
                if named is None:
                    return False
            columns = [*COLUMNS[0 if named else 1:], *[""] * width][:width]
        angles = any(c and kind in ("angle", "clevis") for r in rows for c, kind in zip(r, columns, strict=True))
        found = []
        for n, cells in enumerate(rows, 1):
            got = {kind: c for c, kind in zip(cells, columns, strict=True)}
            try:
                if any(c and not kind or re.match(r"#\s*[^\s\d]", c) for c, kind in zip(cells, columns, strict=True)):
                    raise ValueError                 # neznámý sloupec, nebo chyba Excelu typu #N/A
                # když úhly někde jsou, nesmí v žádném řádku chybět
                found.append(LoadCase(got.get("name") or f"{tr('Stav')} {n}", force_from(got.get("force", "")),
                                      number_from(got.get("angle", "") if angles else "0"),
                                      number_from(got["clevis"]) if got.get("clevis") else None))
            except ValueError:
                self.complain(tr("Řádek „{row}“ nejde přečíst, nic se nevložilo.", row="  ".join(cells)))
                return False
        self._bad.clear()
        self.session.change(tr("Vložení stavů"), lambda p: replace(p, cases=tuple(found)))
        self.refresh()
        return True

    def ask_named(self) -> bool | None:
        """Číselný první sloupec může být označení stavu i síla."""
        box = QMessageBox(QMessageBox.Icon.Question, "LUGGER", tr("V prvním sloupci jsou čísla. Co znamenají?"), parent=self.window())
        name = box.addButton(tr("Označení stavu"), QMessageBox.ButtonRole.YesRole)
        force = box.addButton(tr("Síla"), QMessageBox.ButtonRole.NoRole)
        box.addButton(tr("Zrušit"), QMessageBox.ButtonRole.RejectRole)
        box.exec()
        return {name: True, force: False}.get(box.clickedButton())

    def complain(self, text: str) -> None:
        box = QMessageBox(QMessageBox.Icon.Warning, "LUGGER", text, parent=self.window())
        box.setInformativeText(tr("Sloupce jsou název, síla v N, úhel ve stupních a případně úhel vidlice. "
                                  "Čísla pište bez oddělovače tisíců."))
        box.exec()

    def keyPressEvent(self, e) -> None:
        if e.matches(QKeySequence.StandardKey.Paste) and self.paste():
            return
        if e.key() == Qt.Key.Key_Escape and self._bad:
            self.revert()
            return
        if e.key() == Qt.Key.Key_Delete:
            self.remove_cases()
            return
        super().keyPressEvent(e)


class InputPanel(QScrollArea):
    def __init__(self, session: Session):
        super().__init__()
        self.session = session
        self.form = form = Form(session)
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setMinimumWidth(330)
        inner = QWidget()
        box = QVBoxLayout(inner)
        box.setContentsMargins(6, 4, 6, 8)
        box.setSpacing(2)
        self.setWidget(inner)

        def put(name: str) -> Put:
            return lambda p, v: replace(p, **{name: v})

        def pin(name: str) -> Put:
            return lambda p, v: replace(p, pin=replace(p.pin, **{name: v}))
        title = CommitField(lambda text: session.change(tr("Název"), lambda p: replace(p, title=text)))
        form.updates.append(lambda p: title.show_text(p.title))
        title.setPlaceholderText(tr("Název posouzení"))
        box.addWidget(title)

        self.lug = LugSection(form, "lug", tr("Vnitřní oko"))
        box.addWidget(self.lug)
        self.clevis = LugSection(form, "clevis", tr("Vidlice"))
        same = QPushButton(tr("Převzít z vnitřního oka"))
        same.setToolTip(tr("Zkopíruje všechno kromě tloušťky."))
        same.clicked.connect(lambda _=False: session.change(tr("Převzetí rozměrů"), lambda p: replace(
            p, clevis=replace(p.lug, thickness=p.clevis.thickness))))
        self.clevis.add_wide(same)
        box.addWidget(self.clevis)

        self.pin = Section(tr("Čep"))
        self.diameter = form.number(tr("průměr čepu"), lambda p: p.pin.diameter, pin("diameter"))
        self.pin.add(tr("Průměr"), self.diameter, "mm")
        self.pin.add(tr("Materiál"), form.material(tr("materiál čepu"), lambda p: p.pin.material, pin("material"), True))
        fb = form.number(tr("ohybová pevnost čepu"), lambda p: p.pin.fb, pin("fb"), 0.0)
        fb.setPlaceholderText(tr("podle Ftu"))
        self.pin.add(tr("Dovolené ohybové napětí Fb"), fb, "MPa", tr(
            "Zdánlivé napětí M/W při porušení plného kruhu, včetně plastické rezervy. Prázdné znamená podle Ftu oceli."))
        self.pin.add(tr("Mezera mezi okem a ramenem δ"), form.number(tr("mezera"), lambda p: p.gap, put("gap")), "mm")
        box.addWidget(self.pin)

        loads = Section(tr("Zatížení"))
        loads.add(tr("Zadané síly jsou"), form.choice(tr("druh sil"), lambda p: p.ultimate, put("ultimate"), lambda _p: [
            (tr("početní (ultimate)"), True), (tr("provozní (limit)"), False)]))
        self.cases = CaseTable(session)
        loads.add_wide(self.cases)
        buttons = QWidget()
        row = QHBoxLayout(buttons)
        row.setContentsMargins(0, 0, 0, 0)
        for text, run in ((tr("Přidat stav"), self.cases.add_case), (tr("Smazat stav"), self.cases.remove_cases)):
            button = QPushButton(text)
            button.clicked.connect(lambda _=False, run=run: run())
            row.addWidget(button)
        loads.add_wide(buttons)
        box.addWidget(loads)

        rules = Section(tr("Posouzení"))
        rules.add(tr("Fitting factor"), form.number(tr("fitting factor"), lambda p: p.fitting, put("fitting")), tip=tr(
            "Zvyšuje zatížení kování a spojů, běžně 1,15. Každé RF je jím už vydělené."))
        kinds = QPushButton(tr("Podle druhu spoje…"))
        kinds.clicked.connect(lambda _=False: self._pick_fitting())
        rules.add_wide(kinds)
        rules.add(tr("Početní / provozní zatížení"), form.number(tr("součinitel bezpečnosti"), lambda p: p.safety, put("safety")))
        rules.add(tr("Požadované RF"), form.number(tr("požadované RF"), lambda p: p.required, put("required")))
        rules.add(tr("Ftu pro smyk a otlačení"), form.choice(tr("směr Ftu"), lambda p: p.bearing, put("bearing"), lambda _p: [
            (tr("nižší z obou směrů"), "lower"), (tr("napříč okem (NASA)"), "transverse"), (tr("podél osy oka (Niu)"), "axial")]),
            tip=tr("Zdroje se v tom rozcházejí. Nižší hodnota je na straně bezpečnosti."))
        rules.add_wide(form.flag(tr("Posuzovat mez kluzu čepu v ohybu"), lambda p: p.pin_yield, put("pin_yield")))
        box.addWidget(rules)
        box.addStretch(1)
        session.replaced.connect(self._revert)
        session.changed.connect(self.refresh)
        session.case_changed.connect(self.cases.show_case)
        self.refresh()

    def refresh(self) -> None:
        self.form.refresh()
        self.cases.refresh()

    def _pick_fitting(self) -> None:
        dialog = FittingDialog(self.session.project.fitting, self.window())
        if dialog.exec() and dialog.chosen:
            self.session.change(tr("fitting factor"), lambda p: replace(p, fitting=dialog.chosen))

    def _revert(self) -> None:
        for field in self.findChildren(CommitField):
            field.revert()
        self.cases.revert()

    def finish_editing(self) -> bool:
        """Potvrdí rozepsané hodnoty; False, když některá není číslo."""
        fields = self.findChildren(CommitField)
        for field in fields:
            field.submit()
        editor = self.cases.focusWidget()
        if editor is not None and editor is not self.cases:
            self.cases.setFocus()
        return not (self.cases.is_rejected or any(f.is_rejected for f in fields))

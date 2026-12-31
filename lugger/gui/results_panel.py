"""Výsledky: rozhodující RF, stavy, kontroly vybraného stavu, mezivýsledky a poznámky."""
from __future__ import annotations

import math

from PySide6.QtCore import QLocale, Qt
from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..calc.joint import Check, Result
from ..i18n import tr
from ..labels import CHECKS, GAP, MEMBERS, note_text, number, rf_text
from .session import Session


def check_name(check: Check) -> str:
    return tr(CHECKS[check.kind])


def verdict(result: Result) -> tuple[str, str]:
    """Stav ``ok`` / ``bad`` / ``open`` a věta k němu."""
    worst = result.governing
    rf = rf_text(worst.governing.rf) if worst else "–"
    if result.passes is None:
        return "open", tr("Min. RF {rf}, posouzení není úplné", rf=rf)
    return ("ok", tr("Min. RF {rf}, vyhovuje", rf=rf)) if result.passes else ("bad", tr("Min. RF {rf}, nevyhovuje", rf=rf))


class ResultsPanel(QWidget):
    def __init__(self, session: Session, colors: dict):
        super().__init__()
        self.session, self.colors = session, colors
        self.setMinimumWidth(330)
        box = QVBoxLayout(self)
        box.setContentsMargins(8, 6, 8, 8)
        head = QHBoxLayout()
        head.addWidget(QLabel(tr("Výsledky"), objectName="groupTitle"), 1)
        copy = QPushButton(tr("Kopírovat"))
        copy.setToolTip(tr("Zkopíruje RF všech stavů do schránky, třeba pro Excel."))
        copy.clicked.connect(lambda _=False: QApplication.clipboard().setText(self.table_text()))
        head.addWidget(copy)
        box.addLayout(head)
        self.badge = QLabel(objectName="verdict")
        self.badge.setWordWrap(True)
        box.addWidget(self.badge)

        self.cases = QTableWidget(0, 3)
        self.cases.setHorizontalHeaderLabels([tr("Stav"), tr("Min. RF"), tr("Rozhoduje")])
        self.cases.verticalHeader().hide()
        self.cases.verticalHeader().setDefaultSectionSize(24)
        self.cases.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.cases.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.cases.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        header = self.cases.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.cases.itemSelectionChanged.connect(self._select)
        box.addWidget(self.cases)

        self.tree = QTreeWidget(columnCount=3)
        self.tree.setHeaderLabels([tr("Kontrola"), tr("Únosnost"), "RF"])
        self.tree.setIndentation(12)
        self.tree.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        header = self.tree.header()
        header.setStretchLastSection(False)
        for i in range(3):
            header.setSectionResizeMode(i, QHeaderView.ResizeMode.Stretch if i == 0 else QHeaderView.ResizeMode.ResizeToContents)
        box.addWidget(self.tree, 1)
        self.notes = QLabel(objectName="notice")
        self.notes.setWordWrap(True)
        self.notes.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        box.addWidget(self.notes)
        self._open: set[str] = set()                 # rozbalené mezivýsledky
        self._filling = False
        self.tree.itemExpanded.connect(lambda i: self._keep(i, True))
        self.tree.itemCollapsed.connect(lambda i: self._keep(i, False))
        session.changed.connect(self.refresh)
        session.case_changed.connect(self.show_case)
        self.refresh()

    def _keep(self, item: QTreeWidgetItem, opened: bool) -> None:
        key = item.data(0, Qt.ItemDataRole.UserRole)
        if key and not self._filling:
            (self._open.add if opened else self._open.discard)(key)

    def _select(self) -> None:
        if not self._filling and self.cases.currentRow() >= 0:
            self.session.select(self.cases.currentRow())

    def _paint(self, rf: float | None) -> QBrush:
        name = "muted" if rf is None else "ok_fg" if rf >= self.session.project.required else "danger_fg"
        return QBrush(QColor(self.colors[name]))

    def refresh(self) -> None:
        result = self.session.result
        state, text = verdict(result) if result else ("open", tr("Bez výsledků"))
        self.badge.setText(text)
        self.badge.setProperty("state", state)
        self.badge.style().unpolish(self.badge)
        self.badge.style().polish(self.badge)
        self._filling = True
        rows = result.cases if result else ()
        self.cases.setRowCount(len(rows))
        for row, case in enumerate(rows):
            worst = case.governing
            texts = (case.case.name, rf_text(worst.rf if worst else None) + ("" if case.complete else " ?"),
                     f"{tr(MEMBERS[worst.member])}: {check_name(worst)}" if worst else "–")
            for column, value in enumerate(texts):
                item = QTableWidgetItem(value)
                if column == 1:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                    item.setForeground(self._paint(worst.rf if worst else None))
                    item.setToolTip("" if case.complete else tr("Některou kontrolu nešlo spočítat."))
                self.cases.setItem(row, column, item)
        self.cases.setVisible(len(rows) > 1)
        self.cases.setFixedHeight(min(len(rows), 7) * 24 + 32)
        self._filling = False
        self.show_case()

    def show_case(self) -> None:
        self._filling = True
        self.tree.clear()
        case = self.session.case_result
        if case and self.cases.rowCount() > self.session.case:
            self.cases.selectRow(self.session.case)
        for member in MEMBERS if case else ():
            top = QTreeWidgetItem([tr(MEMBERS[member])])
            font = top.font(0)
            font.setBold(True)
            top.setFont(0, font)
            self.tree.addTopLevelItem(top)
            top.setFirstColumnSpanned(True)
            top.setExpanded(True)
            for check in case.checks:
                if check.member != member:
                    continue
                item = QTreeWidgetItem([check_name(check), f"{number(check.allowable)} {check.unit}" if check.allowable else "–",
                                        rf_text(check.rf)])
                item.setToolTip(0, tr("{kind} zatížení {load} {unit}", kind=tr("provozní") if check.limit else tr("početní"),
                                      load=number(check.load), unit=check.unit))
                for column in (1, 2):
                    item.setTextAlignment(column, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                item.setForeground(2, self._paint(check.rf))
                bold = item.font(2)
                bold.setBold(check is case.governing)
                item.setFont(0, bold)
                item.setFont(2, bold)
                top.addChild(item)
            self._steps(top, member)
        notes = list(dict.fromkeys(f"{tr(MEMBERS[m])}: {note_text(n)}" for m, n in case.notes)) if case else []
        self.notes.setText("\n".join("• " + n for n in notes))
        self.notes.setVisible(bool(notes))
        self._filling = False

    def _steps(self, top: QTreeWidgetItem, member: str) -> None:
        for title, steps in step_groups(self.session, member):
            group = QTreeWidgetItem([title])
            key = f"{member}:{title}"
            group.setData(0, Qt.ItemDataRole.UserRole, key)
            top.addChild(group)
            group.setFirstColumnSpanned(True)
            for step in steps:
                row = QTreeWidgetItem([step_symbol(step.symbol), f"{number(step.value)} {step.unit}".strip(), ""])
                row.setTextAlignment(1, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                group.addChild(row)
            group.setExpanded(key in self._open)

    def table_text(self) -> str:
        """Všechny kontroly všech stavů oddělené tabulátory, desetinný znak podle nastavení Windows."""
        point = QLocale.system().decimalPoint()
        lines = ["\t".join((tr("Stav"), tr("Část"), tr("Kontrola"), tr("Zatížení"), tr("Únosnost"), tr("Jednotka"), "RF"))]
        for case in self.session.result.cases if self.session.result else ():
            for c in case.checks:
                rf = None if c.rf is None else math.floor(c.rf * 1000) / 1000      # dolů, jako v okně
                numbers = ["" if v is None else f"{v:.{n}f}".replace(".", point) for v, n in ((c.load, 1), (c.allowable, 1), (rf, 3))]
                lines.append("\t".join((case.case.name, tr(MEMBERS[c.member]), check_name(c), numbers[0], numbers[1], c.unit, numbers[2])))
        return "\n".join(lines).replace(GAP, "")


def step_symbol(symbol: str) -> str:
    return tr("křivka") if symbol == "curve" else symbol


def step_groups(session: Session, member: str) -> list[tuple[str, tuple]]:
    """Mezivýsledky k vybranému stavu, rozdělené podle směru zatížení."""
    if not session.result or not session.case_result:
        return []
    if member == "pin":
        return [(tr("Výpočet čepu"), session.case_result.pin_steps)]
    strength = getattr(session.result, member)
    kinds = {c.kind for c in session.case_result.checks if c.member == member}
    groups = []
    if kinds & {"bearing", "oblique"}:
        groups.append((tr("Výpočet v ose oka"), strength.axial_steps))
    if kinds & {"transverse", "oblique"}:
        groups.append((tr("Výpočet v příčném směru"), strength.transverse_steps))
    if strength.bushing_steps:
        groups.append((tr("Výpočet pouzdra"), strength.bushing_steps))
    return groups

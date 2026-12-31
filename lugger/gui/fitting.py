"""Fitting factor podle druhu spoje: tabulka s vysvětlením, ze které jde hodnotu rovnou převzít."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..i18n import tr

SAFETY = 1.5
# U řízení a kormidel předepisuje FAR celkový součinitel 2,0, 3,33 a 6,67; doplňkový je zaokrouhlený nahoru.
KINDS = (
    ("Spoj ověřený zkouškami při provozním i početním zatížení, průběžný šev", 1.0, "FAR 23.625"),
    ("Nerozebíratelný spoj: nýty, zalisovaný čep", 1.15, "FAR 23.625, UL 2 § 303"),
    ("Rozebíratelný spoj bez vůle: lícovaný čep nebo šroub", 1.15, "FAR 23.625, UL 2 § 303"),
    ("Připevnění sedačky a pásů", 1.33, "FAR 23.625, UL 2 § 303"),
    ("Spoj s vůlí, na který působí rázy nebo vibrace", 2.0, "UL 2 § 303"),
    ("Pohyblivý spoj v lanovém řízení", 1.34, "FAR 23.693, UL 2 § 303"),
    ("Pohyblivý spoj v řízení táhly", 2.22, "FAR 23.693, UL 2 § 303"),
    ("Závěs kormidla", 4.45, "FAR 23.657, UL 2 § 303"),
)
HEAD = ("Druh spoje", "Fitting factor", "Celkem při 1,5", "Předpis")
NOTES = (
    "Předpisy nerozlišují, jestli je spoj rozebíratelný. Rozhoduje, jestli má vůli a jestli se v něm něco pohybuje.",
    "Součinitele se mezi sebou nenásobí, platí nejvyšší z nich. Celkem je součin se součinitelem bezpečnosti 1,5.",
    "U pohyblivých spojů se součinitel vztahuje k otlačení nejměkčího materiálu v uložení. Program jím dělí všechna RF, "
    "pro oko a čep je tedy přísnější. Otlačení pouzdra na mezi pevnosti nepočítá, to ověřte zvlášť.",
    "Součinitel 1,0 platí jen tehdy, když zkoušky napodobily skutečné napětí v kování i v okolní konstrukci, "
    "nebo když návrh spoje vychází z obsáhlých zkušebních dat.",
    "Číslo 2,0 pro spoj s vůlí je z UL 2. FAR 23.623 žádá dostatečný součinitel otlačení, ale jeho velikost neuvádí.",
    "Valivá a kloubová ložiska se posuzují podle únosnosti od výrobce.",
    "Hodnoty jsou z FAR 23 před změnou 23-64 a z UL 2 části I ve znění 2019. Ověřte je v předpisu, který pro vás platí.",
)


def source_texts() -> list[str]:
    return [*HEAD, *NOTES, *(kind for kind, _, _ in KINDS)]


class FittingDialog(QDialog):
    """Vybraná hodnota je ve ``chosen``."""

    def __init__(self, current: float, parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle(tr("Fitting factor podle druhu spoje"))
        self.resize(760, 520)
        self.chosen: float | None = None
        self.table = QTableWidget(len(KINDS), len(HEAD))
        self.table.setHorizontalHeaderLabels([tr(h) for h in HEAD])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().hide()
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for row, (kind, factor, rule) in enumerate(KINDS):
            total = f"{factor * SAFETY:.3f}".rstrip("0").rstrip(".")
            for column, text in enumerate((tr(kind), f"{factor:.2f}", total, rule)):
                item = QTableWidgetItem(text)
                if column in (1, 2):
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.table.setItem(row, column, item)
        header = self.table.horizontalHeader()       # šířka podle obsahu nepočítá s odsazením ze stylu a předpis by ořízla
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Interactive)
        self.table.setColumnWidth(3, 28 + max(self.fontMetrics().horizontalAdvance(rule) for _, _, rule in KINDS))
        self.use = QPushButton(tr("Použít"), objectName="primary")
        self.use.setDefault(True)
        self.use.setEnabled(False)
        self.use.clicked.connect(self.accept)
        cancel = QPushButton(tr("Zrušit"))
        cancel.clicked.connect(self.reject)
        self.table.itemSelectionChanged.connect(lambda: self.use.setEnabled(self.row() is not None))
        self.table.itemDoubleClicked.connect(lambda _i: self.accept())
        same = [row for row, (_, factor, _) in enumerate(KINDS) if factor == current]
        if len(same) == 1:                           # 1,15 má víc druhů, výběr by tvrdil něco, co program neví
            self.table.selectRow(same[0])
        notes = QLabel("\n".join(f"• {tr(note)}" for note in NOTES), objectName="hint")
        notes.setWordWrap(True)
        bottom = QHBoxLayout()
        bottom.addStretch(1)
        bottom.addWidget(cancel)
        bottom.addWidget(self.use)
        box = QVBoxLayout(self)
        box.addWidget(self.table, 1)
        box.addWidget(notes)
        box.addLayout(bottom)

    def row(self) -> int | None:
        rows = self.table.selectionModel().selectedRows()
        return rows[0].row() if rows else None

    def accept(self) -> None:
        row = self.row()
        if row is not None:
            self.chosen = KINDS[row][1]
            super().accept()

"""Otevřené zadání: jediné místo, přes které ho okna mění."""
from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QObject, Signal

from ..calc.joint import CaseResult, Result, solve
from ..io.lugfile import load, save
from ..model.history import History
from ..model.project import Note, Project, problems


def _check(project: Project) -> None:
    """Zkusí výpočet předem: kdyby selhal, zůstane původní zadání i s jeho výsledky."""
    if not problems(project):
        solve(project)


class Session(QObject):
    changed = Signal()             # zadání a výsledky
    replaced = Signal()            # úplně jiné zadání, rozepsané hodnoty už neplatí
    case_changed = Signal()        # vybraný zatěžovací stav

    def __init__(self, project: Project, parent: QObject | None = None):
        super().__init__(parent)
        self.path: Path | None = None
        self.case = 0
        self.problems: list[Note] = []
        self.result: Result | None = None
        self.history = History(project)
        self._solve()

    @property
    def project(self) -> Project:
        return self.history.project

    @property
    def case_result(self) -> CaseResult | None:
        return self.result.cases[self.case] if self.result else None

    def change(self, label: str, fn: Callable[[Project], Project]) -> None:
        """Provede úpravu jako jeden krok zpět."""
        project = fn(self.project)
        if project == self.project:
            return
        try:
            _check(project)
        except Exception:
            self.changed.emit()                      # pole ukážou zase platné zadání
            raise
        self.history.push(label, project)
        self._show()

    def undo(self) -> None:
        if self.history.undo() is not None:
            self._show()

    def redo(self) -> None:
        if self.history.redo() is not None:
            self._show()

    def select(self, case: int) -> None:
        case = max(0, min(case, len(self.project.cases) - 1))
        if case != self.case:
            self.case = case
            self.case_changed.emit()

    def reset(self, project: Project, path: Path | None = None) -> None:
        _check(project)
        self.history = History(project)
        self.path, self.case = path, 0
        self.replaced.emit()
        self._show()

    def open(self, path: Path) -> None:
        """Chyby čtení projdou volajícímu a otevřené zadání zůstane."""
        self.reset(load(path), path)

    def save(self, path: Path) -> None:
        save(path, self.project)
        self.path = path
        self.history.mark_saved()
        self.changed.emit()

    def _solve(self) -> None:
        self.problems = problems(self.project)
        self.result = None if self.problems else solve(self.project)
        self.case = max(0, min(self.case, len(self.project.cases) - 1))

    def _show(self) -> None:
        self._solve()
        self.changed.emit()

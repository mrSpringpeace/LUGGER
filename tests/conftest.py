import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

from lugger.calc.curves import INCH, KSI
from lugger.model.material import Material
from lugger.model.project import LoadCase, Lug, Pin, Project

KIP = 4448.2216


def ksi(*values):
    return tuple(None if v is None else v * KSI for v in values)


@pytest.fixture
def book():
    """Oko z příkladů 1–3: 7075-T6 profil, W = 1,5 in, síla 15 kips."""
    lug_mat = Material("7075-T6", "7075-T6", "extrusion", ksi(81, 74, None), ksi(72, 65, None), 71 * KSI, 42 * KSI, 0.6 * INCH)
    steel = Material("HT 125", "steel", "steel", ksi(125, 125, 125), ksi(103, 103, 103), 109 * KSI, 75 * KSI)
    lug = Lug(1.5 * INCH, 0.75 * INCH, 0.5 * INCH, lug_mat, bushing=0.65 * INCH, bushing_material=steel)
    clevis = Lug(1.5 * INCH, 0.75 * INCH, 0.25 * INCH, lug_mat, bushing=0.65 * INCH, bushing_material=steel)
    return Project(lug, clevis, Pin(0.5 * INCH, steel), (LoadCase("I", 15 * KIP),), gap=0.02 * INCH)


@pytest.fixture(autouse=True)
def czech(tmp_path, monkeypatch):
    """Testy porovnávají zdrojové texty, program sám začíná anglicky. Nastavení je vždy prázdné."""
    from lugger.i18n import set_language
    monkeypatch.setenv("LUGGER_CONFIG", str(tmp_path / "config"))
    set_language("cs")
    yield
    set_language("cs")


@pytest.fixture(scope="session")
def app():
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture
def window(app, book):
    from lugger.gui.main_window import MainWindow
    from lugger.gui.session import Session
    from lugger.gui.settings import Settings
    Settings().set("language", "cs")
    w = MainWindow(Session(book))
    w.show()
    yield w
    w.session.history.mark_saved()
    w.close()
    w.deleteLater()
    app.processEvents()

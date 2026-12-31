"""Výchozí zadání nového spoje."""
from __future__ import annotations

from .material import Material, library
from .project import LoadCase, Lug, Pin, Project


def find(name: str, form: str, stock: float = 0.0) -> Material:
    """Materiál knihovny pro tloušťku ``stock``: první, jehož polotovar na ni stačí."""
    fitting = [m for m in library() if m.name == name and m.form == form and m.stock >= stock]
    return min(fitting, key=lambda m: m.stock)


def new_project(case_name: str) -> Project:
    plate = find("7075-T651", "plate", 12)
    steel = next(m for m in library() if m.name == "4340 HT 180 ksi")
    return Project(Lug(50.0, 25.0, 12.0, plate), Lug(50.0, 25.0, 7.0, plate), Pin(16.0, steel), (LoadCase(case_name, 50000.0),), gap=0.5)

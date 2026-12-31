"""Soubor projektu ``.lug`` (JSON)."""
from __future__ import annotations

import json
import os
from dataclasses import asdict
from pathlib import Path

from ..model.material import GRAINS, Material, material_from
from ..model.project import BEARING_MODES, LoadCase, Lug, Pin, Project

FORMAT, VERSION = "lugger", 1


class FileError(ValueError):
    """Důvod je text k překladu."""


def to_text(project: Project) -> str:
    return json.dumps({"format": FORMAT, "version": VERSION, **asdict(project)}, ensure_ascii=False, indent=1) + "\n"


def save(path: Path, project: Project) -> None:
    """Zapíše vedle a přejmenuje, takže při chybě zůstane původní soubor."""
    draft = path.with_name(path.name + ".tmp")
    text = to_text(project)
    try:
        from_data(json.loads(text))
    except FileError:
        raise FileError("Zadání obsahuje hodnotu, kterou by program znovu neotevřel.") from None
    try:
        draft.write_text(text, encoding="utf-8")
        os.replace(draft, path)
    except OSError:
        draft.unlink(missing_ok=True)
        raise


def load(path: Path) -> Project:
    if path.stat().st_size > 200_000_000:
        raise FileError("Není to soubor programu LUGGER.")
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError):
        raise FileError("Není to soubor programu LUGGER.") from None
    return from_data(data)


def from_data(data: object) -> Project:
    if not isinstance(data, dict) or data.get("format") != FORMAT:
        raise FileError("Není to soubor programu LUGGER.")
    if not isinstance(data.get("version"), int) or data["version"] > VERSION:
        raise FileError("Soubor je z novější verze programu.")
    try:
        project = Project(
            **_plain(data, Project, {"lug", "clevis", "pin", "cases"}), lug=_lug(data["lug"]), clevis=_lug(data["clevis"]),
            pin=Pin(**_plain(data["pin"], Pin, {"material"}), material=material_from(data["pin"]["material"])),
            cases=tuple(LoadCase(**_plain(c, LoadCase, set())) for c in data["cases"]))
        if project.bearing not in BEARING_MODES:
            raise ValueError
        return project
    except (KeyError, TypeError, ValueError, AttributeError):
        raise FileError("Soubor je poškozený.") from None


def _lug(data: dict) -> Lug:
    from ..calc.select import KT_CURVES, KTRU_CURVES
    bushing: Material | None = material_from(data["bushing_material"]) if data.get("bushing_material") else None
    lug = Lug(**_plain(data, Lug, {"material", "bushing_material"}), material=material_from(data["material"]), bushing_material=bushing)
    if (lug.grain not in GRAINS or lug.grain_across not in GRAINS or lug.end not in ("round", "square")
            or lug.kt_curve not in ("", *KT_CURVES) or lug.ktru_curve not in ("", *KTRU_CURVES)):
        raise ValueError
    return lug


def _plain(data: dict, kind: type, skip: set[str]) -> dict:
    """Jednoduché hodnoty se zkontrolovaným typem."""
    out = {}
    for name, field in kind.__dataclass_fields__.items():
        if name in skip:
            continue
        if name not in data:                         # tichá výchozí hodnota by mohla změnit výsledek
            raise ValueError(name)
        value, wanted = data[name], str(field.type)
        if wanted.startswith("float"):
            if not (value is None and "None" in wanted):
                if isinstance(value, bool) or not isinstance(value, int | float) or abs(value) > 1e12 or value != value:
                    raise ValueError(name)
                value = float(value)
        elif not isinstance(value, {"str": str, "bool": bool}[wanted]):
            raise ValueError(name)
        out[name] = value
    return out

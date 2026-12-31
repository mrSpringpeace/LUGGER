import json
from dataclasses import replace

import pytest

from lugger.io.lugfile import FileError, load, save, to_text
from lugger.model.project import LoadCase


def test_round_trip(book, tmp_path):
    project = replace(book, title="Závěs", cases=(LoadCase("a", 1.5, -30, 12.0), LoadCase("b", 2.0)), pin_yield=True)
    path = tmp_path / "a.lug"
    save(path, project)
    assert load(path) == project
    assert not list(tmp_path.glob("*.tmp"))


@pytest.mark.parametrize("change", [
    lambda d: d.pop("lug"), lambda d: d.pop("ultimate"), lambda d: d["cases"][0].pop("angle"),
    lambda d: d["lug"]["material"].update(stock="12.67"), lambda d: d["pin"]["material"].pop("source"),
    lambda d: d["pin"]["material"]["ftu"].__setitem__(1, 400), lambda d: d["pin"]["material"]["fty"].__setitem__(2, None),
    lambda d: d["lug"].update(width="wide"), lambda d: d.update(cases=5), lambda d: d["pin"].pop("material"),
    lambda d: d["lug"].update(grain="X"), lambda d: d["lug"].update(kt_curve="9"), lambda d: d.update(bearing="x"),
    lambda d: d["lug"]["material"].update(ftu=[1, 2]), lambda d: d["lug"]["material"].update(fsu=-1), lambda d: d.update(gap=float("nan")),
    lambda d: d.update(format="x"), lambda d: d.update(version=99), lambda d: d.update(version="1")])
def test_damaged_files_are_refused(book, tmp_path, change):
    data = json.loads(to_text(book))
    change(data)
    path = tmp_path / "a.lug"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(FileError):
        load(path)


@pytest.mark.parametrize("content", [b"", b"\xff\xfe\x00", b"[1]", b"{}", b"[" * 100000])
def test_foreign_files_are_refused(tmp_path, content):
    path = tmp_path / "a.lug"
    path.write_bytes(content)
    with pytest.raises(FileError):
        load(path)


def test_save_refuses_what_it_could_not_open(tmp_path):
    from dataclasses import replace as change

    from lugger.model.new import new_project
    good = new_project("a")
    path = tmp_path / "a.lug"
    save(path, good)
    with pytest.raises(FileError):
        save(path, change(good, cases=(change(good.cases[0], force=1e13),)))
    assert load(path) == good

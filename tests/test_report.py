import zipfile
from dataclasses import replace

import pytest

from lugger.calc.joint import solve
from lugger.gui import report
from lugger.model.project import LoadCase


@pytest.fixture
def blocks(app, book):
    cases = (LoadCase("A & <B>", 60000.0), LoadCase("C", 40000.0, 45.0), LoadCase("D", 1000.0, 180.0))
    project = replace(book, title="Závěs <1>", cases=cases)
    return report.build(project, solve(project), "a.lug")


@pytest.mark.parametrize(("suffix", "head"), [(".pdf", b"%PDF"), (".html", b"<!DOCTYPE"), (".docx", b"PK")])
def test_formats(blocks, tmp_path, suffix, head):
    path = tmp_path / f"protokol{suffix}"
    path.write_bytes(b"old")
    report.write(blocks, path)
    assert path.read_bytes().startswith(head) and path.stat().st_size > 20000
    assert [p.name for p in tmp_path.iterdir() if p.suffix == suffix] == [path.name]


def test_content(blocks, tmp_path):
    html = report.to_html(blocks, lambda _i: "x")
    assert "Závěs &lt;1&gt;" in html and "A &amp; &lt;B&gt;" in html and "<B>" not in html
    assert "k<sub>br</sub>" in html and "Tlak k patce" in html and "MMPDS" in html
    report.write(blocks, tmp_path / "a.docx")
    with zipfile.ZipFile(tmp_path / "a.docx") as z:
        assert "Závěs &lt;1&gt;" in z.read("word/document.xml").decode("utf-8")
        assert len([n for n in z.namelist() if n.startswith("word/media")]) >= 5


def test_failed_write_keeps_the_old_report(blocks, tmp_path, monkeypatch):
    path = tmp_path / "a.html"
    path.write_text("old")

    def fail(_blocks, draft):
        draft.write_text("half")
        raise OSError("full")
    monkeypatch.setitem(report.WRITERS, ".html", fail)
    with pytest.raises(OSError):
        report.write(blocks, path)
    assert path.read_text() == "old" and len(list(tmp_path.glob("a*"))) == 1

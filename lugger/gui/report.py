"""Protokol. Obsah se skládá z bloků, ze kterých se udělá HTML, PDF, tisk nebo Word."""
from __future__ import annotations

import base64
import os
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date
from html import escape
from io import BytesIO
from pathlib import Path

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QMarginsF, QRectF, Qt, QUrl
from PySide6.QtGui import QColor, QFont, QImage, QPageLayout, QPageSize, QPainter, QTextDocument
from PySide6.QtPrintSupport import QPrinter

from .. import __version__
from ..calc.joint import CaseResult, Result
from ..i18n import tr
from ..labels import FORMS, MEMBERS, curve_name, note_text, number, rf_text
from ..model.project import Lug, Note, Project
from . import theme
from .charts import CHARTS, make_plot, paint_chart
from .drawing import _font, paint_drawing
from .results_panel import check_name, step_groups, step_symbol, verdict

WIDTH = 624           # šířka textu na stránce [px při 96 dpi]
FINE = 3              # obrázky v trojnásobném rozlišení
SOURCES = (
    "Metoda: Niu, Airframe Stress Analysis and Sizing, kap. 9.8; NASA TM X-73305, Vol. I, odd. B2 (Melcon a Hoblit).",
    "Pevnosti z knihovny: MIL-HDBK-5J (2003), zrušená a nahrazená MMPDS. Pro průkaz použijte platné hodnoty.")


@dataclass
class Snapshot:
    """Totéž, co okna čtou ze ``Session``, ale nezávislé na otevřeném okně."""
    project: Project
    result: Result
    case: int
    problems: list[Note] = field(default_factory=list)

    @property
    def case_result(self) -> CaseResult:
        return self.result.cases[self.case]


@dataclass
class Table:
    head: tuple[str, ...]
    rows: list[tuple[str, ...]]
    left: int = 1                     # kolik prvních sloupců je zarovnaných vlevo
    marks: dict[int, str] = field(default_factory=dict)      # řádek → "bad" | "open"


@dataclass
class Pictures:
    items: list[QImage]


Block = tuple[str, str] | Table | Pictures


def picture(width: int, height: int, paint: Callable[[QPainter, QRectF], None], title: str = "") -> QImage:
    image = QImage(width * FINE, height * FINE, QImage.Format.Format_RGB32)
    image.fill(Qt.GlobalColor.white)
    p = QPainter(image)
    p.scale(FINE, FINE)
    top = 18 if title else 0
    paint(p, QRectF(0, top, width, height - top))
    if title:
        p.setFont(_font(11, True))
        p.setPen(QColor("#222"))
        p.drawText(QRectF(0, 0, width, top), Qt.AlignmentFlag.AlignCenter, title)
    p.end()
    return image


def build(project: Project, result: Result, name: str) -> list[Block]:
    colors = theme.tokens("light")
    worst = result.governing
    at = result.cases.index(worst) if worst else 0
    now = Snapshot(project, result, at)
    out: list[Block] = [("h1", project.title or tr("Posouzení oka"))]
    out.append(("p", f"LUGGER {__version__} · {date.today():%d.%m.%Y} · {name}"))
    state, text = verdict(result)
    where = f" ({worst.case.name}; {tr(MEMBERS[worst.governing.member])}: {check_name(worst.governing)})" if worst else ""
    out.append((state, text + where))

    out.append(("h2", tr("Zadání")))
    out.append(Pictures([picture(WIDTH, 460, lambda p, area: paint_drawing(p, area, now, colors, 11))]))
    out.append(_geometry(project))
    out.append(_materials(project))
    out.append(Table((tr("Posouzení"), ""), [
        (tr("Zadané síly jsou"), tr("početní (ultimate)") if project.ultimate else tr("provozní (limit)")),
        (tr("Početní / provozní zatížení"), f"{project.safety:g}"), (tr("Fitting factor"), f"{project.fitting:g}"),
        (tr("Požadované RF"), f"{project.required:g}"),
        (tr("Ftu pro smyk a otlačení"), {"lower": tr("nižší z obou směrů"), "transverse": tr("napříč okem (NASA)"),
                                         "axial": tr("podél osy oka (Niu)")}[project.bearing]),
        (tr("Mez kluzu čepu v ohybu"), tr("posuzuje se") if project.pin_yield else tr("neposuzuje se"))]))

    out.append(("h2", tr("Zatěžovací stavy")))
    rows, marks = [], {}
    for i, c in enumerate(result.cases):
        g = c.governing
        rows.append((c.case.name, number(c.case.force), f"{c.case.angle:g}",
                     f"{c.case.angle if c.case.clevis_angle is None else c.case.clevis_angle:g}",
                     rf_text(g.rf if g else None) + ("" if c.complete else " ?"),
                     f"{tr(MEMBERS[g.member])}: {check_name(g)}" if g else "–"))
        if g and g.rf < project.required:
            marks[i] = "bad"
        elif not c.complete:
            marks[i] = "open"
    out.append(Table((tr("Stav"), tr("Síla [N]"), tr("α oka [°]"), tr("α vidlice [°]"), tr("Min. RF"), tr("Rozhoduje")), rows, 1, marks))
    if not result.complete:
        out.append(("p", tr("Otazník znamená, že některou kontrolu nešlo spočítat. Taková kontrola má v tabulce pomlčku.")))

    out.append(("h2", tr("Kontroly")))
    out.append(("p", tr("RF = únosnost / (fitting factor · zatížení).")))
    rows, marks = [], {}
    for c in result.cases:
        for check in c.checks:
            if check.rf is None or check.rf < project.required:
                marks[len(rows)] = "open" if check.rf is None else "bad"
            rows.append((c.case.name, tr(MEMBERS[check.member]), check_name(check), f"{number(check.load)} {check.unit}",
                         f"{number(check.allowable)} {check.unit}" if check.allowable else "–", rf_text(check.rf)))
    out.append(Table((tr("Stav"), tr("Část"), tr("Kontrola"), tr("Působící zatížení"), tr("Únosnost"), "RF"), rows, 3, marks))

    out.append(("h2", tr("Mezivýsledky")))
    seen: dict[str, dict[str, tuple]] = {}               # nadpis → část → kroky
    for i in range(len(result.cases)):
        for member in ("lug", "clevis"):
            for title, steps in step_groups(Snapshot(project, result, i), member):
                seen.setdefault(title, {})[member] = steps
    for title, parts in seen.items():
        columns = [dict(_steps(parts.get(m, ()))) for m in ("lug", "clevis")]
        symbols = dict.fromkeys(s for column in columns for s in column)
        out.append(Table((title, tr("Vnitřní oko"), tr("Rameno vidlice")), [(s, *(c.get(s, "–") for c in columns)) for s in symbols]))
    pin = _pin_case(result)
    out.append(Table((f"{tr('Výpočet čepu')}: {result.cases[pin].case.name}", ""), _steps(result.cases[pin].pin_steps)))

    out.append(("page", tr("Odečty z křivek")))
    out.append(Pictures(_charts(project, result, at, pin, colors)))
    notes: dict[str, list[str]] = {}
    for c in result.cases:
        for member, note in c.notes:
            cases = notes.setdefault(f"{tr(MEMBERS[member])}: {note_text(note)}", [])
            if c.case.name not in cases:
                cases.append(c.case.name)
    if notes:
        out.append(("h2", tr("Poznámky")))
        for text, cases in notes.items():
            out.append(("li", text if len(cases) == len(result.cases) else f"{text} ({', '.join(cases)})"))
    out.append(("h2", tr("Podklady")))
    out += [("li", tr(s)) for s in SOURCES]
    out.append(("p", tr("Výsledky před použitím ověřte nezávislým výpočtem.")))
    return out


def _pin_case(result: Result) -> int:
    """Stav s nejmenším RF čepu v ohybu."""
    def bending(i: int) -> float:
        rf = next(c.rf for c in result.cases[i].checks if c.kind == "bending")
        return float("inf") if rf is None else rf
    return min(range(len(result.cases)), key=bending)


def _steps(steps: tuple) -> list[tuple[str, ...]]:
    return [(step_symbol(s.symbol), f"{number(s.value)} {s.unit}".strip()) for s in steps]


def _geometry(project: Project) -> Table:
    def cells(get: Callable[[Lug], str]) -> tuple[str, str]:
        return get(project.lug), get(project.clevis)
    rows = [
        (tr("Šířka W [mm]"), *cells(lambda g: f"{g.width:g}")), (tr("Od středu díry k čelu a [mm]"), *cells(lambda g: f"{g.edge:g}")),
        (tr("Tloušťka t [mm]"), *cells(lambda g: f"{g.thickness:g}")),
        (tr("Konec oka"), *cells(lambda g: tr("zaoblený R = W/2") if g.end == "round" else tr("hranatý"))),
        (tr("Pouzdro [mm]"), *cells(lambda g: f"ø{g.bushing:g}" if g.bushing else "–")),
        (tr("Vlákna podél / napříč"), *cells(lambda g: "–" if g.material.steel else f"{g.grain} / {g.grain_across}"))]
    if any(g.material.form == "hand" for g in (project.lug, project.clevis)):
        rows.append((tr("Průřez výkovku [cm²]"), *cells(lambda g: f"{g.billet_area:g}" if g.billet_area else "–")))
    rows += [(tr("Průměr čepu [mm]"), f"{project.pin.diameter:g}", ""), (tr("Mezera mezi okem a ramenem δ [mm]"), f"{project.gap:g}", "")]
    manual = [(tr("Křivka {k} zvolená ručně", k=k), *cells(lambda g, n=n: curve_name(getattr(g, n)) if getattr(g, n) else "–"))
              for k, n in (("k_t", "kt_curve"), ("k_tru", "ktru_curve")) if any(cells(lambda g, n=n: getattr(g, n)))]
    return Table((tr("Rozměry"), tr("Vnitřní oko"), tr("Rameno vidlice")), rows + manual)


def _materials(project: Project) -> Table:
    used = [(tr("Vnitřní oko"), project.lug.material), (tr("Vidlice"), project.clevis.material), (tr("Čep"), project.pin.material)]
    for name, lug in ((tr("Pouzdro oka"), project.lug), (tr("Pouzdro vidlice"), project.clevis)):
        if lug.bushing and lug.bushing_material:
            used.append((name, lug.bushing_material))

    def three(values: tuple[float | None, ...]) -> str:
        shown = values[:1] if len(set(values)) == 1 else values
        return "/".join("–" if v is None else f"{v:.0f}" for v in shown)
    rows = [(name, f"{m.title} ({tr(FORMS[m.form])})", m.source, three(m.ftu), three(m.fty), three((m.fcy,)), three((m.fsu,)))
            for name, m in used]
    return Table((tr("Materiály [MPa]"), "", tr("Zdroj"), "Ftu L/LT/ST", "Fty L/LT/ST", "Fcy", "Fsu"), rows, 3)


def _charts(project: Project, result: Result, at: int, pin: int, colors: dict) -> list[QImage]:
    wanted: list[tuple[str, str, int]] = []
    for member in ("lug", "clevis"):
        kinds = {c.kind for case in result.cases for c in case.checks if c.member == member}
        if kinds & {"bearing", "oblique"}:
            wanted += [("kbr", member, at), ("kt", member, at), ("C", member, at)]
        if kinds & {"transverse", "oblique"}:
            wanted.append(("ktr", member, at))
    if result.cases[pin].gamma:
        wanted.append(("gamma", "lug", pin))
    images = []
    for name, member, case in wanted:
        plot = make_plot(name, Snapshot(project, result, case), member)
        title = tr(CHARTS[name]) + ("" if name == "gamma" else f" – {tr(MEMBERS[member])}")
        images.append(picture(WIDTH // 2 - 6, 250, lambda p, area, plot=plot: paint_chart(p, area, plot, colors, 10), title))
    return images


# ── výstupy ─────────────────────────────────────────────────────────────────

STYLE = """body { font-family: 'Segoe UI', sans-serif; font-size: 9pt; color: #1d232a; }
h1 { font-size: 16pt; margin-bottom: 2px; } h2 { font-size: 12pt; margin-top: 18px; margin-bottom: 6px; }
td, th { padding: 3px 7px; } th { background-color: #e8edf3; }
.ok { color: #14683a; font-size: 11pt; } .bad { color: #b3261e; font-size: 11pt; } .open { color: #8a5a00; font-size: 11pt; }"""
MARK = {"bad": "#fbe3e1", "open": "#fdf1d6"}


def _rich(text: str) -> str:
    return re.sub(r"k_([a-z]+)", r"k<sub>\1</sub>", escape(text))


def _png(image: QImage) -> bytes:
    data = QByteArray()
    buffer = QBuffer(data)
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    image.save(buffer, "PNG")
    return bytes(data)


def to_html(blocks: list[Block], store: Callable[[QImage], str], page: bool = True) -> str:
    """``store`` vrátí adresu obrázku; ``page`` přidá šířku stránky pro prohlížeč."""
    out, listing = [], False
    for block in blocks:
        is_item = isinstance(block, tuple) and block[0] == "li"
        if is_item != listing:
            out.append("<ul>" if is_item else "</ul>")
            listing = is_item
        if isinstance(block, Table):
            head = "".join(f'<th align="{"left" if i < block.left else "right"}">{_rich(h)}</th>' for i, h in enumerate(block.head))
            out.append(f'<table border="0" cellspacing="0" style="border-collapse: collapse; margin-top: 8px;" '
                       f'width="100%"><thead><tr>{head}</tr></thead>')
            for i, row in enumerate(block.rows):
                shade = MARK[block.marks[i]] if i in block.marks else "#f4f6f9" if i % 2 else ""
                color = f' bgcolor="{shade}"' if shade else ""
                cells = "".join(f'<td align="{"left" if n < block.left else "right"}">{_rich(c)}</td>' for n, c in enumerate(row))
                out.append(f"<tr{color}>{cells}</tr>")
            out.append("</table>")
        elif isinstance(block, Pictures):
            tags = [f'<img src="{store(i)}" width="{i.width() // FINE}" height="{i.height() // FINE}">' for i in block.items]
            across = 1 if block.items and block.items[0].width() // FINE > WIDTH // 2 else 2
            out += [f"<p>{' '.join(tags[i:i + across])}</p>" for i in range(0, len(tags), across)]
        else:
            kind, text = block
            if kind == "page":                       # nadpis na nové stránce, aby nezůstal bez grafů
                out.append(f'<h2 style="page-break-before: always;">{_rich(text)}</h2>')
                continue
            tag = kind if kind in ("h1", "h2", "p", "li") else "p"
            css = f' class="{kind}"' if tag == "p" and kind != "p" else ""
            body = f"<b>{_rich(text)}</b>" if css else _rich(text)
            out.append(f"<{tag}{css}>{body}</{tag}>")
    if listing:
        out.append("</ul>")
    limit = f" body {{ max-width: {WIDTH + 60}px; margin: 24px auto; }}" if page else ""
    return f'<!DOCTYPE html><html><head><meta charset="utf-8"><style>{STYLE}{limit}</style></head><body>{"".join(out)}</body></html>'


def document(blocks: list[Block]) -> QTextDocument:
    doc = QTextDocument()
    doc.setDefaultFont(QFont("Segoe UI", 9))

    def store(image: QImage) -> str:
        name = f"image{image.cacheKey()}"
        doc.addResource(QTextDocument.ResourceType.ImageResource, QUrl(name), image)
        return name
    doc.setHtml(to_html(blocks, store, page=False))
    return doc


def make_printer() -> QPrinter:
    printer = QPrinter(QPrinter.PrinterMode.HighResolution)
    printer.setPageLayout(QPageLayout(QPageSize(QPageSize.PageSizeId.A4), QPageLayout.Orientation.Portrait, QMarginsF(0, 0, 0, 0)))
    printer.setCreator(f"LUGGER {__version__}")
    return printer


def _write_pdf(blocks: list[Block], path: Path) -> None:
    printer = make_printer()
    printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
    printer.setOutputFileName(str(path))
    printer.setDocName(next((b[1] for b in blocks if isinstance(b, tuple) and b[0] == "h1"), "LUGGER"))
    document(blocks).print_(printer)
    if not path.exists() or not path.stat().st_size:
        raise OSError(tr("PDF se nepodařilo zapsat."))


def _write_html(blocks: list[Block], path: Path) -> None:
    path.write_text(to_html(blocks, lambda i: "data:image/png;base64," + base64.b64encode(_png(i)).decode()), encoding="utf-8")


def _write_docx(blocks: list[Block], path: Path) -> None:
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Mm, Pt, RGBColor
    doc = Document()
    section = doc.sections[0]
    section.page_width, section.page_height = Mm(210), Mm(297)
    section.left_margin = section.right_margin = Mm(20)
    section.top_margin = section.bottom_margin = Mm(18)
    doc.styles["Normal"].font.name, doc.styles["Normal"].font.size = "Segoe UI", Pt(9)
    doc.styles["Normal"].paragraph_format.space_after = Pt(4)

    def shade(cell, color: str) -> None:
        fill = OxmlElement("w:shd")
        fill.set(qn("w:val"), "clear")
        fill.set(qn("w:fill"), color.lstrip("#"))
        cell._tc.get_or_add_tcPr().append(fill)

    def write(cell, text: str, right: bool, bold: bool = False) -> None:
        par = cell.paragraphs[0]
        par.paragraph_format.space_after = Pt(0)
        par.alignment = WD_ALIGN_PARAGRAPH.RIGHT if right else WD_ALIGN_PARAGRAPH.LEFT
        run = par.add_run(text)
        run.bold, run.font.size = bold, Pt(8)
    for block in blocks:
        if isinstance(block, Table):
            table = doc.add_table(1 + len(block.rows), len(block.head), style="Table Grid")
            repeat = OxmlElement("w:tblHeader")
            repeat.set(qn("w:val"), "true")
            table.rows[0]._tr.get_or_add_trPr().append(repeat)
            for r, row in enumerate([block.head, *block.rows]):
                for c, (cell, text) in enumerate(zip(table.rows[r].cells, row, strict=True)):
                    write(cell, text, c >= block.left, r == 0)
                    if r == 0 or r - 1 in block.marks:
                        shade(cell, "#e8edf3" if r == 0 else MARK[block.marks[r - 1]])
            doc.add_paragraph().paragraph_format.space_after = Pt(2)
        elif isinstance(block, Pictures):
            par = doc.add_paragraph()
            for image in block.items:
                par.add_run().add_picture(BytesIO(_png(image)), width=Mm(image.width() / FINE / WIDTH * 168))
        else:
            kind, text = block
            if kind in ("h1", "h2", "page"):
                head = doc.add_heading(level=1 if kind == "h1" else 2)
                run = head.add_run(text)
                run.font.name, run.font.color.rgb = "Segoe UI", RGBColor(0x1D, 0x23, 0x2A)
            elif kind == "li":
                doc.add_paragraph(text, style="List Bullet")
            else:
                run = doc.add_paragraph().add_run(text)
                if kind != "p":
                    run.bold, run.font.size = True, Pt(11)
                    run.font.color.rgb = RGBColor.from_string({"ok": "14683A", "bad": "B3261E", "open": "8A5A00"}[kind])
    doc.core_properties.author, doc.core_properties.comments = "", f"LUGGER {__version__}"
    doc.save(str(path))


WRITERS = {".pdf": _write_pdf, ".html": _write_html, ".docx": _write_docx}


def write(blocks: list[Block], path: Path) -> None:
    """Zapíše vedle a přejmenuje, takže nedopsaný protokol nepřepíše starší."""
    draft = path.with_name(f"{path.stem}.tmp{path.suffix}")
    try:
        WRITERS[path.suffix.lower()](blocks, draft)
        os.replace(draft, path)
    finally:
        draft.unlink(missing_ok=True)

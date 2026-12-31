"""Každý text v okně i každá poznámka mají anglický překlad se stejnými zástupkami."""
import ast
import re
from pathlib import Path

from lugger import i18n, labels
from lugger.gui import charts, fitting, main_window, materials, report

ROOT = Path(i18n.__file__).parent


def texts():
    found = {*labels.source_texts(), *charts.source_texts(), *main_window.source_texts(), *report.SOURCES, *fitting.source_texts(),
             *materials.MaterialDialog.HEAD}

    def take(node):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            found.add(node.value)
    for path in ROOT.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call) and getattr(node.func, "id", "") in ("tr", "FileError", "need"):
                for arg in node.args:
                    take(arg)
            if isinstance(node, ast.Tuple) and len(node.elts) == 2 and isinstance(node.elts[1], ast.Dict):
                take(node.elts[0])                # poznámka k výpočtu
    return found


def test_every_text_is_translated():
    assert sorted(texts() - set(i18n.EN)) == []


def test_no_translation_is_left_over():
    assert sorted(set(i18n.EN) - texts()) == []


def test_placeholders_match():
    def names(text):
        return sorted(re.findall(r"{([^}]+)}", text))
    assert [k for k, v in i18n.EN.items() if names(k) != names(v)] == []

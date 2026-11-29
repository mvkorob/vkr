"""Метрика не должна зависеть от переносов и комментариев."""

import importlib.util
from pathlib import Path

SPEC = importlib.util.spec_from_file_location(
    "logical_loc", Path(__file__).resolve().parents[1] / "tools/count_logical_loc.py"
)
loc = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(loc)


def test_python_logical_units_ignore_docstrings_and_wrapping():
    assert loc.python_units('"""Module docstring"""\nx = (\n  1 + 2\n)\n# comment\n') == 1
    assert loc.python_units('x = 1 + 2\ny = 3\n') == 2


def test_template_units_ignore_layout_and_comments():
    text = '<!-- note --><div>\n{% if user %}<span>{{ user.name }}</span>{% endif %}</div>'
    assert loc.template_units(text) == 4  # div, span, if, expression
    assert loc.template_units('{# note #}<div\n class="panel">Text</div>') == 1


def test_css_units_ignore_comments_and_string_delimiters():
    assert loc.css_units('/* ;{} */ a {color: red; content: ";{}"}') == 3
    assert loc.css_units('a {\ncolor:\nred\n}') == 2


def test_sql_units_ignore_comments_and_literal_semicolons():
    assert loc.sql_units("-- ;\nSELECT ';'; /* ; */ SELECT 2;") == 2

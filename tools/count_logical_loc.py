"""Считает логические единицы собственного приложения независимо от переносов строк."""

import argparse
import ast
import hashlib
import json
import re
import subprocess
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path

from jinja2 import Environment, nodes

ROOT = Path(__file__).resolve().parents[1]


class Elements(HTMLParser):
    def __init__(self):
        super().__init__()
        self.count = 0

    def handle_starttag(self, tag, attrs):
        self.count += 1

    def handle_startendtag(self, tag, attrs):
        self.count += 1


def python_units(text):
    tree = ast.parse(text)
    docstrings = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if node.body and isinstance(node.body[0], ast.Expr):
                value = node.body[0].value
                if isinstance(value, ast.Constant) and isinstance(value.value, str):
                    docstrings.add(id(node.body[0]))
    return sum(isinstance(n, ast.stmt) and id(n) not in docstrings for n in ast.walk(tree))


def template_units(text):
    env = Environment()
    tree = env.parse(text)
    # Каждая конструкция Jinja считается по AST; выражения вывода по одному.
    statements = sum(
        not isinstance(n, (nodes.Template, nodes.Output))
        for n in tree.find_all(nodes.Stmt)
    )
    outputs = sum(
        not isinstance(child, nodes.TemplateData)
        for output in tree.find_all(nodes.Output) for child in output.nodes
    )
    plain = re.sub(r"{#.*?#}|{%.*?%}|{{.*?}}", "", text, flags=re.S)
    parser = Elements()
    parser.feed(plain)
    return parser.count + statements + outputs


def css_units(text):
    # Убираем комментарии и строки, чтобы разделители внутри них не считались.
    text = re.sub(r"/\*.*?\*/|\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*'", "", text, flags=re.S)
    # Каждое правило/группа и каждое свойство; последнее свойство допускает отсутствие ;.
    rules = text.count("{")
    declarations = sum(
        bool(re.match(r"\s*(?:--[\w-]+|[\w-]+)\s*:", part))
        for part in re.split(r"[{};]", text)
    )
    return rules + declarations


def sql_units(text):
    # Одна завершённая SQL-команда; содержимое строк и комментарии исключаются.
    text = re.sub(r"--[^\n]*|/\*.*?\*/|'(?:''|[^'])*'|\"(?:\"\"|[^\"])*\"", "", text, flags=re.S)
    return sum(bool(part.strip()) for part in text.split(";"))


def calculate():
    files = []
    counters = {".py": ("Python", python_units), ".html": ("HTML/Jinja2", template_units),
                ".css": ("CSS", css_units), ".sql": ("SQL", sql_units)}
    tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT, text=True)
    for name in sorted(filter(None, tracked.split("\0"))):
        path = Path(name)
        if not (path.parts[0] in {"src", "sql"} or name in {"run.py", "wsgi.py"}):
            continue
        if path.suffix not in counters:
            continue
        language, counter = counters[path.suffix]
        raw = (ROOT / path).read_bytes()
        files.append({"path": name, "language": language, "logical_units": counter(raw.decode()),
                      "sha256": hashlib.sha256(raw).hexdigest()})
    totals = Counter()
    for item in files:
        totals[item["language"]] += item["logical_units"]
    return {"metric": "syntax_based_logical_units_v1", "totals": dict(totals),
            "total": sum(totals.values()), "files": files}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    report = calculate()
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        for language, count in report["totals"].items():
            print(f"{language}: {count}")
        print(f"Всего: {report['total']}")


if __name__ == "__main__":
    main()

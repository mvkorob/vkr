"""Воссоздаёт опубликованный учебный набор в новом файле SQLite."""
import argparse
import sqlite3
from contextlib import closing
from pathlib import Path


def build(target):
    folder = Path(__file__).resolve().parent
    root = folder.parents[1]
    source = (root / "instance/demo.sqlite3").resolve()
    # Создание в эксклюзивном режиме защищает существующую базу.
    with target.open("xb"):
        pass
    try:
        with closing(sqlite3.connect(target.resolve().as_uri(), uri=True)) as db:
            db.executescript((root / "sql/schema.sql").read_text(encoding="utf-8"))
            db.execute("ATTACH DATABASE ? AS sample", (source.as_uri() + "?mode=ro",))
            db.executescript((folder / "populate.sql").read_text(encoding="utf-8"))
            if db.execute("PRAGMA main.integrity_check").fetchall() != [("ok",)]:
                raise ValueError("Нарушена целостность базы")
            if db.execute("PRAGMA main.foreign_key_check").fetchall():
                raise ValueError("Нарушены внешние ключи")
    except BaseException:
        target.unlink()
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path, help="Путь к новому файлу базы")
    build(parser.parse_args().target)

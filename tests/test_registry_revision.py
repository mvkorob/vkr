"""Регрессии по закрытию заявок, поиску и навигации реестра."""

import csv
import io
import re
import shutil
from html import unescape
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest
from conftest import csrf, login
from openpyxl import load_workbook

from infosec_desk.db import connect
from infosec_desk.web import create_app


@pytest.fixture
def demo(tmp_path):
    path = tmp_path / "review.sqlite3"
    shutil.copyfile(Path(__file__).resolve().parents[1] / "instance/demo.sqlite3", path)
    with create_app(path, secret_key="test-only").test_client() as client:
        login(client, "operator", "DemoPass123!")
        yield client, path


def rows(response, fmt):
    assert response.status_code == 200
    if fmt == "csv":
        return list(csv.reader(io.StringIO(response.data.decode("utf-8-sig")), delimiter=";"))
    return list(load_workbook(io.BytesIO(response.data), read_only=True).active.values)


def test_closed_reassignment_preserves_date_and_history(demo):
    client, path = demo
    known = "2026-11-18 10:11:12"
    with connect(path) as db:
        db.execute("UPDATE tickets SET closed_at=? WHERE id=1", (known,))
        assignee = db.execute("SELECT id FROM users WHERE role='admin'").fetchone()[0]
        before = list(db.execute("SELECT * FROM ticket_status_history WHERE ticket_id=1"))
    client.post(
        "/tickets/1/update",
        data={
            "status": "closed",
            "assignee_id": assignee,
            "csrf_token": csrf(client, "/tickets/1"),
        },
    )
    with connect(path) as db:
        assert tuple(
            db.execute("SELECT assignee_id,closed_at FROM tickets WHERE id=1").fetchone()
        ) == (assignee, known)
        assert list(db.execute("SELECT * FROM ticket_status_history WHERE ticket_id=1")) == before
    for fmt in ("csv", "xlsx"):
        data = rows(client.get("/export." + fmt, query_string={"q": "З-000001"}), fmt)
        assert next(row for row in data[1:] if row[0] == "З-000001")[-1] == known


def test_requester_sees_assignment_and_first_closure(client, db_path):
    login(client)
    client.post(
        "/tickets",
        data={
            "csrf_token": csrf(client, "/tickets/new"),
            "title": "Сбой связи",
            "description": "Сигнал недоступен",
            "category": "other",
            "priority": "normal",
        },
    )

    def assignment():
        return re.search(
            r"<small>Исполнитель</small><strong>(.*?)</strong>",
            client.get("/tickets/1").get_data(as_text=True),
        )[1]

    assert assignment() == "Не назначен"
    specialist = create_app(db_path, secret_key="another-session").test_client()
    login(specialist, "operator", "OperatorTest123!")
    for status, assignee in (("in_progress", ""), ("resolved", "2"), ("closed", "2")):
        specialist.post(
            "/tickets/1/update",
            data={
                "csrf_token": csrf(specialist, "/tickets/1"),
                "status": status,
                "assignee_id": assignee,
            },
        )
        if status == "in_progress":
            assert assignment() == "Не назначен"
            with connect(db_path) as db:
                assert db.execute("SELECT status FROM tickets").fetchone()[0] == status
    assert assignment() == "Специалист ИБ"
    with connect(db_path) as db:
        assert db.execute("SELECT datetime(closed_at) FROM tickets").fetchone()[0]
        assert (
            db.execute(
                "SELECT COUNT(*) FROM ticket_status_history WHERE new_status='closed'"
            ).fetchone()[0]
            == 1
        )
    assert "В работе — обработка заявки началась. Текущий исполнитель указан в карточке" in (
        client.get("/public/status").get_data(as_text=True)
    )


def test_registry_search_and_visibility(demo):
    client, path = demo
    with connect(path) as db:
        db.execute(
            "UPDATE tickets SET title='Контроль темы',description='Уникальный симптом' WHERE id=501"
        )
    for term in ("501", "000501", "З-000501", "Контроль темы", "Уникальный симптом"):
        html = client.get("/tickets", query_string={"q": term}).get_data(as_text=True)
        assert re.findall(r'class="ticket-link" href="/tickets/(\d+)"', html) == ["501"]
    with connect(path) as db:
        owner = db.execute("SELECT id FROM users WHERE username='employee'").fetchone()[0]
        other = db.execute("SELECT id FROM users WHERE role='admin'").fetchone()[0]
        db.execute("UPDATE tickets SET author_id=? WHERE id=501", (other,))
        count = db.execute("SELECT COUNT(*) FROM tickets WHERE author_id=?", (owner,)).fetchone()[0]
    client.post("/logout", data={"csrf_token": csrf(client, "/tickets")})
    login(client, "employee", "DemoPass123!")
    assert f"Найдено заявок: {count}." in client.get("/tickets").get_data(as_text=True)
    assert "Найдено заявок: 0." in client.get("/tickets?q=000501").get_data(as_text=True)


@pytest.mark.parametrize(
    ("status", "query", "count"),
    [
        ("", "", 501),
        ("closed", "", 251),
        ("closed", "Учебное обращение", 250),
        ("", "нет-совпадений-995", 0),
    ],
)
def test_page_navigation_and_export(demo, status, query, count):
    client, path = demo
    with connect(path) as db:
        expected = [
            r[0]
            for r in db.execute(
                "SELECT id FROM tickets WHERE (?='' OR status=?) AND "
                "(title LIKE ? OR description LIKE ?)"
                " ORDER BY id DESC",
                (status, status, "%" + query + "%", "%" + query + "%"),
            )
        ]
    assert len(expected) == count
    ids = []
    response = client.get("/tickets", query_string={"status": status, "q": query})
    while True:
        html = response.get_data(as_text=True)
        assert f"Найдено заявок: {count}." in html
        ids += [int(v) for v in re.findall(r'class="ticket-link" href="/tickets/(\d+)"', html)]
        link = re.search(r'rel="next" href="([^"]+)"', html)
        if not link:
            break
        href = unescape(link[1])
        assert parse_qs(urlparse(href).query, keep_blank_values=True)["status"] == [status]
        response = client.get(href)
    assert ids == expected
    html = client.get("/tickets", query_string={"page": 2, "status": status, "q": query}).get_data(
        as_text=True
    )
    for fmt in ("csv", "xlsx"):
        href = re.search(r'href="(/export\.' + fmt + r'[^"]*)"', html)[1]
        data = rows(client.get(unescape(href)), fmt)
        assert len(data[0]) == 10 and [row[0] for row in data[1:]] == [f"З-{i:06d}" for i in ids]

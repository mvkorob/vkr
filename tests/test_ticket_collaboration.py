"""Проверки расширенной карточки и изоляции служебных заметок."""

import sqlite3

import pytest
from conftest import csrf, login

from infosec_desk.db import connect
from infosec_desk.service import (
    add_comment,
    create_ticket,
    find_user,
    status_history,
    update_ticket,
)


def test_three_roles_and_private_note(client, db_path):
    def post(path, source, **fields):
        return client.post(
            path, data={"csrf_token": csrf(client, source), **fields}, follow_redirects=True
        )

    def logout():
        post("/logout", "/")

    login(client, "admin", "AdminTest123!")
    post(
        "/users/3/edit",
        "/users",
        username="alice",
        full_name="Алиса",
        role="requester",
        active="1",
        department="Учебный отдел",
    )
    logout()
    login(client)
    post(
        "/tickets",
        "/tickets/new",
        title="Проверка доступа",
        description="Нужна помощь с доступом",
        category="other",
        priority="normal",
    )
    logout()
    login(client, "operator", "OperatorTest123!")
    page = "/tickets/1"
    assert "Учебный отдел" in client.get(page).get_data(as_text=True)
    post(page + "/comments", page, body="Уточните время")
    secret = "Внутренняя запись дежурного специалиста"
    post(page + "/comments", page, body=secret, visibility="staff")
    post(page + "/comments/1/edit", page, body="Уточните время сбоя")
    post(
        page + "/update",
        page,
        status="on_hold",
        assignee_id="2",
        reason_code="need_info",
        comment_id="2",
    )
    with connect(db_path) as db:
        assert tuple(db.execute("SELECT status,assignee_id FROM tickets").fetchone()) == (
            "on_hold",
            2,
        )
        assert tuple(
            db.execute("SELECT editor_id,edited_at IS NOT NULL FROM comments WHERE id=1").fetchone()
        ) == (2, 1)
        assert (
            db.execute(
                "SELECT comment_id FROM ticket_status_history WHERE reason_code='need_info'"
            ).fetchone()[0]
            == 2
        )
        assert all(secret not in row[0] for row in db.execute("SELECT text FROM notifications"))
        assert all(secret not in row[0] for row in db.execute("SELECT details FROM audit_events"))
    assert secret in client.get(page).get_data(as_text=True)
    logout()
    login(client)
    text = client.get(page).get_data(as_text=True)
    assert "Уточните время сбоя" in text and "Нужны сведения от заявителя" in text
    assert secret not in text and "Служебная заметка" not in text
    for url in ("/notifications", "/my-activity", "/tickets", "/export.csv", "/export.xlsx"):
        response = client.get(url)
        assert response.status_code in {200, 403}
        assert secret.encode() not in response.data
    for path in (page + "/comments/2/edit", page + "/comments/1/edit"):
        assert post(path, page, body="Чужая правка").status_code == 404
    assert (
        post(page + "/comments", page, body="Заметка заявителя", visibility="staff").status_code
        == 404
    )
    post(page + "/comments", page, body="Ответ заявителя")
    assert "Уточнённый ответ" in post(
        page + "/comments/3/edit", page, body="Уточнённый ответ"
    ).get_data(as_text=True)
    logout()
    login(client, "admin", "AdminTest123!")
    assert secret in client.get(page).get_data(as_text=True)
    assert "Правка администратора" in post(
        page + "/comments/2/edit", page, body="Правка администратора"
    ).get_data(as_text=True)


def test_transition_only_explains_its_own_ticket(db_path):
    owner = find_user(db_path, 3)
    specialist = find_user(db_path, 2)
    first, second = [
        create_ticket(db_path, owner, "Проверка статуса", "Описание обращения", "other", "normal")
        for _ in range(2)
    ]
    add_comment(db_path, specialist, first, "Общее пояснение")
    with pytest.raises(ValueError, match="этой заявке"):
        update_ticket(db_path, specialist, second, "on_hold", 2, "need_info", 1)
    assert status_history(db_path, owner, second)[0]["new_status"] == "new"
    with connect(db_path) as db, pytest.raises(sqlite3.IntegrityError):
        db.execute("UPDATE ticket_status_history SET comment_id=1 WHERE ticket_id=?", (second,))
    update_ticket(db_path, specialist, first, "on_hold", 2, "need_info", 1)
    assert status_history(db_path, owner, first)[0]["explanation"] == "Общее пояснение"
    assert status_history(db_path, find_user(db_path, 4), first) == []

"""Хранение данных в SQLite."""

import sqlite3
from contextlib import contextmanager
from pathlib import Path

SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    username TEXT NOT NULL UNIQUE COLLATE NOCASE,
    full_name TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('requester', 'operator', 'admin')),
    active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    department TEXT
);
CREATE TABLE IF NOT EXISTS assets (
    id INTEGER PRIMARY KEY,
    inventory_no TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    location TEXT NOT NULL,
    protection_class TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS tickets (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    category TEXT NOT NULL CHECK (category IN
       ('access', 'antivirus', 'network', 'crypto', 'backup', 'other')),
    priority TEXT NOT NULL CHECK (priority IN ('low', 'normal', 'high', 'critical')),
    status TEXT NOT NULL DEFAULT 'new' CHECK (status IN
       ('new', 'in_progress', 'on_hold', 'resolved', 'closed')),
    asset_id INTEGER REFERENCES assets(id) ON DELETE RESTRICT,
    author_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    assignee_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    closed_at TEXT,
    resolved_at TEXT,
    due_at TEXT
);
CREATE TABLE IF NOT EXISTS comments (
    id INTEGER PRIMARY KEY,
    ticket_id INTEGER NOT NULL REFERENCES tickets(id) ON DELETE CASCADE,
    author_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    body TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    edited_at TEXT,
    editor_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    visibility TEXT NOT NULL DEFAULT 'participants' CHECK (visibility IN ('participants','staff'))
);
CREATE TABLE IF NOT EXISTS audit_events (
    id INTEGER PRIMARY KEY,
    actor_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    ticket_id INTEGER REFERENCES tickets(id) ON DELETE SET NULL,
    action TEXT NOT NULL,
    details TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_ticket_status ON tickets(status, created_at);
CREATE INDEX IF NOT EXISTS idx_ticket_author ON tickets(author_id, created_at);
CREATE INDEX IF NOT EXISTS idx_ticket_assignee ON tickets(assignee_id, status);
CREATE INDEX IF NOT EXISTS idx_audit_ticket ON audit_events(ticket_id, id);
CREATE INDEX IF NOT EXISTS idx_comments_ticket ON comments(ticket_id, id);

-- Каталог услуг используется при регистрации новых заявок.
CREATE TABLE IF NOT EXISTS service_catalog (
 id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE, name TEXT NOT NULL,
 description TEXT NOT NULL DEFAULT '', category TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1
);
-- Обращения посетителей публичной формы обратной связи.
CREATE TABLE IF NOT EXISTS feedback_messages (
 id INTEGER PRIMARY KEY, sender_name TEXT NOT NULL, sender_email TEXT NOT NULL,
 subject TEXT NOT NULL, body TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'new',
 created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
-- Вложения хранятся в БД, при чтении контролируются права на заявку.
CREATE TABLE IF NOT EXISTS ticket_attachments (
 id INTEGER PRIMARY KEY, ticket_id INTEGER NOT NULL REFERENCES tickets(id) ON DELETE CASCADE,
 author_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
 filename TEXT NOT NULL, mime_type TEXT NOT NULL, content BLOB NOT NULL,
 uploaded_at TEXT NOT NULL DEFAULT (datetime('now'))
);
-- Машинно читаемые переходы статусов; audit_events сохраняет полный журнал.
CREATE TABLE IF NOT EXISTS ticket_status_history (
 id INTEGER PRIMARY KEY, ticket_id INTEGER NOT NULL REFERENCES tickets(id) ON DELETE CASCADE,
 actor_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
 old_status TEXT, new_status TEXT NOT NULL,
 occurred_at TEXT NOT NULL DEFAULT (datetime('now')),
    reason_code TEXT,
    comment_id INTEGER REFERENCES comments(id) ON DELETE SET NULL
);
-- Сообщения пользователя о назначении, комментариях и смене статуса.
CREATE TABLE IF NOT EXISTS notifications (
 id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
 ticket_id INTEGER REFERENCES tickets(id) ON DELETE SET NULL,
 text TEXT NOT NULL, is_read INTEGER NOT NULL DEFAULT 0,
 created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
-- Системные настройки, изменяемые администратором.
CREATE TABLE IF NOT EXISTS application_settings (
 setting_key TEXT PRIMARY KEY, setting_value TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_attachments_ticket ON ticket_attachments(ticket_id);
CREATE INDEX IF NOT EXISTS idx_feedback_state ON feedback_messages(state,created_at);
CREATE INDEX IF NOT EXISTS idx_history_ticket ON ticket_status_history(ticket_id,id);
CREATE INDEX IF NOT EXISTS idx_notifications_user ON notifications(user_id,is_read,id);
CREATE INDEX IF NOT EXISTS idx_audit_events_actor_id ON audit_events(actor_id);
CREATE INDEX IF NOT EXISTS idx_comments_editor_id ON comments(editor_id);
CREATE INDEX IF NOT EXISTS idx_comments_author_id ON comments(author_id);
CREATE INDEX IF NOT EXISTS idx_notifications_ticket_id ON notifications(ticket_id);
CREATE INDEX IF NOT EXISTS idx_ticket_attachments_author_id ON ticket_attachments(author_id);
CREATE INDEX IF NOT EXISTS idx_history_comment_id ON ticket_status_history(comment_id);
CREATE INDEX IF NOT EXISTS idx_history_actor_id ON ticket_status_history(actor_id);
CREATE INDEX IF NOT EXISTS idx_tickets_asset_id ON tickets(asset_id);
CREATE TRIGGER IF NOT EXISTS history_comment_insert
BEFORE INSERT ON ticket_status_history
WHEN NEW.comment_id IS NOT NULL AND NOT EXISTS (
    SELECT 1 FROM comments WHERE id=NEW.comment_id AND ticket_id=NEW.ticket_id
)
BEGIN
    SELECT RAISE(ABORT, 'Пояснение должно относиться к этой заявке');
END;

CREATE TRIGGER IF NOT EXISTS history_comment_update
BEFORE UPDATE OF ticket_id, comment_id ON ticket_status_history
WHEN NEW.comment_id IS NOT NULL AND NOT EXISTS (
    SELECT 1 FROM comments WHERE id=NEW.comment_id AND ticket_id=NEW.ticket_id
)
BEGIN
    SELECT RAISE(ABORT, 'Пояснение должно относиться к этой заявке');
END;

CREATE TRIGGER IF NOT EXISTS linked_comment_move
BEFORE UPDATE OF ticket_id ON comments
WHEN EXISTS (
    SELECT 1 FROM ticket_status_history WHERE comment_id=OLD.id AND ticket_id<>NEW.ticket_id
)
BEGIN
    SELECT RAISE(ABORT, 'Комментарий связан с переходом другой заявки');
END;
"""


def connect(path: str | Path) -> sqlite3.Connection:
    db = sqlite3.connect(str(path), timeout=10)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    db.execute("PRAGMA busy_timeout = 5000")
    return db


def initialize(path: str | Path) -> None:
    source = Path(path)
    source.parent.mkdir(parents=True, exist_ok=True)
    with connect(source) as db:
        db.execute("BEGIN IMMEDIATE")
        # Дополняем существующие базы без потери заявок
        for table, column, definition in (
            ("assets", "active", "INTEGER NOT NULL DEFAULT 1"),
            ("tickets", "resolved_at", "TEXT"),
            ("tickets", "due_at", "TEXT"),
            ("users", "department",
             "TEXT"),
            ("comments", "edited_at",
             "TEXT"),
            ("comments", "editor_id",
             "INTEGER REFERENCES users(id) ON DELETE SET NULL"),
            ("comments", "visibility",
             "TEXT NOT NULL DEFAULT 'participants' CHECK (visibility IN ('participants','staff'))"),
            ("ticket_status_history", "reason_code",
             "TEXT"),
            ("ticket_status_history", "comment_id",
             "INTEGER REFERENCES comments(id) ON DELETE SET NULL"),
        ):
            fields = {row["name"] for row in db.execute(f"PRAGMA table_info({table})")}
            if fields and column not in fields:
                db.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


        # executescript завершил бы транзакцию ALTER TABLE до создания ограничений.
        statement = ""
        for line in SCHEMA.splitlines(keepends=True):
            statement += line
            if sqlite3.complete_statement(statement):
                db.execute(statement)
                statement = ""


@contextmanager
def transaction(path: str | Path):
    db = connect(path)
    try:
        db.execute("BEGIN IMMEDIATE")
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()

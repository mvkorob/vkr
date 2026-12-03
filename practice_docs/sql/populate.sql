-- Источник sample подключается в режиме только чтения.
BEGIN;
INSERT INTO main.users (
id, username, full_name, password_hash, role, active, created_at, department
)
SELECT
id, username, full_name, password_hash, role, active, created_at, department
FROM sample.users;
INSERT INTO main.assets (
id, inventory_no, name, location, protection_class, description, active,
created_at
)
SELECT
id, inventory_no, name, location, protection_class, description, active,
created_at
FROM sample.assets;
INSERT INTO main.tickets (
id, title, description, category, priority, status, asset_id, author_id,
assignee_id, created_at, updated_at, closed_at, resolved_at, due_at
)
SELECT
id, title, description, category, priority, status, asset_id, author_id,
assignee_id, created_at, updated_at, closed_at, resolved_at, due_at
FROM sample.tickets;
INSERT INTO main.comments (
id, ticket_id, author_id, body, created_at, edited_at, editor_id, visibility
)
SELECT
id, ticket_id, author_id, body, created_at, edited_at, editor_id, visibility
FROM sample.comments;
INSERT INTO main.audit_events (
id, actor_id, ticket_id, action, details, created_at
)
SELECT
id, actor_id, ticket_id, action, details, created_at
FROM sample.audit_events;
INSERT INTO main.service_catalog (
id, code, name, description, category, active
)
SELECT
id, code, name, description, category, active
FROM sample.service_catalog;
INSERT INTO main.feedback_messages (
id, sender_name, sender_email, subject, body, state, created_at
)
SELECT
id, sender_name, sender_email, subject, body, state, created_at
FROM sample.feedback_messages;
INSERT INTO main.ticket_attachments (
id, ticket_id, author_id, filename, mime_type, content, uploaded_at
)
SELECT
id, ticket_id, author_id, filename, mime_type, content, uploaded_at
FROM sample.ticket_attachments;
INSERT INTO main.ticket_status_history (
id, ticket_id, actor_id, old_status, new_status, occurred_at, reason_code,
comment_id
)
SELECT
id, ticket_id, actor_id, old_status, new_status, occurred_at, reason_code,
comment_id
FROM sample.ticket_status_history;
INSERT INTO main.notifications (
id, user_id, ticket_id, text, is_read, created_at
)
SELECT
id, user_id, ticket_id, text, is_read, created_at
FROM sample.notifications;
INSERT INTO main.application_settings (
setting_key, setting_value
)
SELECT
setting_key, setting_value
FROM sample.application_settings;
COMMIT;

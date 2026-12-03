-- Одинаковая версия схемы целевой базы и учебного образца.
BEGIN;
INSERT INTO main.users SELECT * FROM sample.users;
INSERT INTO main.assets SELECT * FROM sample.assets;
INSERT INTO main.tickets SELECT * FROM sample.tickets;
INSERT INTO main.comments SELECT * FROM sample.comments;
INSERT INTO main.audit_events SELECT * FROM sample.audit_events;
INSERT INTO main.service_catalog SELECT * FROM sample.service_catalog;
INSERT INTO main.feedback_messages SELECT * FROM sample.feedback_messages;
INSERT INTO main.ticket_attachments SELECT * FROM sample.ticket_attachments;
INSERT INTO main.ticket_status_history SELECT * FROM sample.ticket_status_history;
INSERT INTO main.notifications SELECT * FROM sample.notifications;
INSERT INTO main.application_settings SELECT * FROM sample.application_settings;
COMMIT;

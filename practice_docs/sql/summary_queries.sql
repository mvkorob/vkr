-- Сколько зарегистрированных заявок приходится на каждого исполнителя?
SELECT COALESCE(u.full_name, 'Не назначен') AS executor,
       COUNT(t.id) AS total
FROM tickets AS t
LEFT JOIN users AS u ON u.id = t.assignee_id
GROUP BY t.assignee_id, u.full_name
ORDER BY total DESC, executor;

-- По каким объектам зарегистрированы заявки?
SELECT COALESCE(a.inventory_no, 'Без СЗИ') AS asset,
       COUNT(t.id) AS total
FROM tickets AS t
LEFT JOIN assets AS a ON a.id = t.asset_id
GROUP BY t.asset_id, a.inventory_no
ORDER BY total DESC, asset;

-- Сколько комментариев в каждой заявке, включая заявки без обсуждения?
SELECT t.id AS ticket_id, COUNT(c.id) AS comments_total
FROM tickets AS t
LEFT JOIN comments AS c ON c.ticket_id = t.id
GROUP BY t.id
ORDER BY comments_total DESC, t.id;

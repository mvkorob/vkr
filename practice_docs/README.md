# Документы преддипломной практики

Редакция для проверки от 03.12.2026. Период по ИЗ — 09.11–06.12.2026. Контрольная версия InfoSec Desk 2.0.0 — [c5683da](https://github.com/mvkorob/vkr/commit/c5683da29ed9dfd9163a838b79e2a41e53457412).

| Материал | Редактируемый файл | Просмотр |
| --- | --- | --- |
| Отчёт | [DOCX](Коробейникова_Мария_Вячеславовна_ПД_отчет.docx) | [PDF](Коробейникова_Мария_Вячеславовна_ПД_отчет.pdf) |
| Техническое задание | [DOCX](Техническое_задание.docx) | [PDF](Техническое_задание.pdf) |

[Матрица 21 требования](../docs/requirements_21.md) · [Тест-план и результаты](../docs/test_plan.md) · [Редактируемый эскиз страницы входа](../docs/mockups/login-sketch.pptx).

## Материалы по базе данных

В приложении Д отчёта приведён словарь 80 полей, в приложении Е — полный DDL и порядок восстановления учебного набора. Из корня этой ветки запустите в PowerShell команду ниже, указав имя нового файла.

```powershell
py -3.12 practice_docs\sql\build_demo.py instance\rebuilt.sqlite3
```

[DDL схемы](../sql/schema.sql) · [Наполнение](sql/populate.sql) · [Скрипт создания](sql/build_demo.py) · [Три агрегатных запроса](sql/summary_queries.sql).

[Скачать весь комплект ZIP](https://github.com/mvkorob/vkr/archive/refs/heads/submission/practice-registry-2026-12-03.zip) · [ER-схема с кратностями](../docs/diagrams/infosec-desk-er.png) · [Модель ERD Editor](../docs/diagrams/infosec-desk.erd.json) · [Протокол проверки регрессий](../docs/acceptance/registry_review/README.md).

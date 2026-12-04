# InfoSec Desk

Учебная веб-система регистрации и обработки заявок на обслуживание средств защиты информации.
Пользователи работают через браузер, данные хранятся в SQLite.

[Публичный демонстрационный стенд](https://infosec-service-desk-1.onrender.com/). Отчёт и результаты испытаний относятся к локальной версии из раздела «Проверка учебной версии».

[![Открыть сайт по QR-коду](docs/images/site-qr.png)](https://infosec-service-desk-1.onrender.com/)

Версия исходников: **2.0.0**. Стек: Python 3.10+, Flask, Jinja2, SQLite и openpyxl.
Конфигурация Render и Docker подготовлена. [Инструкция размещения](docs/deployment_render.md).

## Возможности

- Единая форма обращения по СЗИ. Если причина неизвестна, заявитель может выбрать «Прочее» и оставить поле СЗИ пустым. В карточке виден исполнитель после назначения.
- Поиск по номеру, теме и описанию, фильтр по статусу и реестр со страницами по 50 заявок.
- Общие комментарии, служебные заметки специалистов и администраторов, история переходов с указанием причины.
- Вложения PDF, PNG, JPEG и TXT размером до 2 МБ.
- Учётные записи с тремя ролями и разграничением доступа к заявкам.
- Справочник СЗИ, каталог услуг, настройки службы и журнал действий.
- Личный кабинет, уведомления, публичные справочные страницы и обратная связь.
- Выгрузка в CSV и XLSX всех заявок, соответствующих поиску и фильтру на всех страницах реестра. Обмен справочником СЗИ в формате JSON.
- Резервная копия SQLite и проверка локального манифеста версии.

## Роли

| Роль | Доступ |
|---|---|
| Заявитель | Создание и просмотр собственных заявок, комментарии и вложения |
| Специалист | Общий реестр, назначение исполнителя, смена статусов и экспорт |
| Администратор | Возможности специалиста, управление пользователями, СЗИ, услугами и настройками, просмотр журнала |

Обработка заявки проходит через статусы: **Новая → В работе → Решена → Закрыта**.
Предусмотрены приостановка и возврат решённой заявки в работу. Допустимые переходы проверяет сервер.

## Проверка учебной версии

Скачайте [архив с проверенным приложением, учебной базой, отчётом и ТЗ](https://github.com/mvkorob/vkr/archive/refs/heads/submission/practice-registry-2026-12-03.zip). Версия кода приложения — [`c5683da`](https://github.com/mvkorob/vkr/commit/c5683da29ed9dfd9163a838b79e2a41e53457412). После распаковки откройте PowerShell в папке с `run.py`. Для проверки под тремя учебными учётными записями выполните команды ниже. Путь для копии базы должен быть свободен.

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item instance\demo.sqlite3 instance\review.sqlite3
.\.venv\Scripts\python.exe run.py serve --db instance\review.sqlite3
~~~

Откройте http://127.0.0.1:8000. Контрольный запрос к /health возвращает status = ok. Данные для учебного входа приведены в § 1.1 отчёта. Чтобы обновить существующую базу, остановите сервер, сохраните копию файла и выполните на копии команду в окружении проекта.

~~~powershell
.\.venv\Scripts\python.exe run.py init-db --db instance\review.sqlite3
~~~

Миграция также выполняется при запуске сервера. Неизвестные сведения сохраняют NULL, старые комментарии доступны участникам заявок. [Сквозной сценарий с экранами](docs/acceptance/card_update/README.md).

## Быстрый запуск

Нужен Python 3.10 или новее. Для первой установки зависимостей требуется интернет.
Скачайте репозиторий и откройте его папку:

```bash
git clone --branch main https://github.com/mvkorob/vkr.git
cd vkr
```

Windows:

```powershell
python run.py
```

Ubuntu:

```bash
python3 run.py
```

При необходимости `run.py` создаёт окружение `.venv` и устанавливает зависимости.
Затем приложение создаёт рабочую базу `instance/infosec.sqlite3`.
При первом запуске с пустой базой создаётся пользователь `admin` со случайным паролем.
Пароль выводится в терминале один раз, сохраните его.

Откройте **http://127.0.0.1:8000**. Для остановки сервера нажмите `Ctrl+C`.

## Учебная база

В `instance/demo.sqlite3` сохранена **501 учебная заявка**: 251 закрытая и 250 новых.
Для демонстрации используйте копию базы. Команды для Windows приведены в разделе «Проверка учебной версии». В Ubuntu из корня проекта после установки зависимостей выполните:

```bash
cp -n instance/demo.sqlite3 instance/review.sqlite3
python3 run.py serve --db instance/review.sqlite3
```

| Логин | Пароль | Роль |
|---|---|---|
| `admin` | `DemoPass123!` | Администратор |
| `operator` | `DemoPass123!` | Специалист |
| `employee` | `DemoPass123!` | Заявитель |

Эти учётные записи предназначены для локального показа учебных данных.
Для публичного сервиса нужны собственные пароли и настройки сессий.
Контрольные файлы CSV/XLSX уже находятся в [samples](samples/README.md):
полный реестр на 501 заявку и выборка 251 закрытой заявки.

## Сопровождение

Команды выполняются из корня проекта. По умолчанию используется рабочая база.
Для другой базы добавьте `--db путь_к_базе`.

| Команда | Назначение |
|---|---|
| `python run.py init-db` | Подготовить структуру базы |
| `python run.py create-admin` | Создать администратора |
| `python run.py reset-password --username admin` | Восстановить пароль администратора через терминал |
| `python run.py backup-db --file instance/backup.sqlite3` | Сохранить согласованную резервную копию |
| `python run.py export-assets --file instance/assets.json` | Выгрузить справочник СЗИ |
| `python run.py import-assets --file instance/assets.json` | Добавить новые записи из JSON |
| `python run.py check-update --file release.json` | Проверить локальный манифест версии без установки обновления |

Перед переходом с предыдущей версии остановите приложение и сохраните резервную копию базы.
При запуске добавляются недостающие таблицы; существующие пользователи, пароли, заявки,
комментарии и журнал сохраняются. Этот переход проверяется отдельным тестом.

## Настройки запуска

| Переменная окружения | Назначение |
|---|---|
| `INFOSEC_DB_PATH` | Путь к базе; по умолчанию `instance/infosec.sqlite3` |
| `INFOSEC_HOST` | Адрес прослушивания; по умолчанию `127.0.0.1` |
| `INFOSEC_PORT` | Порт; по умолчанию `8000` |
| `INFOSEC_SECRET_KEY` | Постоянный ключ сессий, обязателен для сетевого запуска |
| `INFOSEC_SECURE_COOKIES` | Значение `1` включает передачу cookie только через HTTPS |

Пример переменных находится в [.env.example](.env.example). Файл сам по себе не загружается:
переменные нужно задать в окружении процесса.

## Проверки

Для версии приложения `c5683da` прошли **85 автоматизированных тестов и 10 предметных проверок**. Автотесты работают с временными базами. [Результаты проверки реестра, выгрузок и карточки заявки](docs/acceptance/registry_review/README.md).
GitHub Actions запускает проверки на Windows и Ubuntu с Python 3.10, 3.12 и 3.13.

Ubuntu:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"
.venv/bin/python -m pytest -q
.venv/bin/python tools/offline_check.py
.venv/bin/python -m ruff check src tests run.py
```

Windows:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -e ".[dev]"
.venv\Scripts\python -m pytest -q
.venv\Scripts\python tools/offline_check.py
.venv\Scripts\python -m ruff check src tests run.py
```

Состав и результаты проверок: [docs/verification.md](docs/verification.md).

## Структура проекта

```text
run.py                    запуск и подготовка окружения
src/infosec_desk/          приложение Flask и предметная логика
  web.py                  маршруты, сессии, формы и экспорт
  service.py              операции с заявками и справочниками
  db.py                   схема SQLite и транзакции
  security.py             пароли, проверка данных и CSRF
  exchange.py             JSON-импорт и экспорт СЗИ
  maintenance.py          резервные копии и проверка версии
  templates/              HTML-шаблоны
  static/                 стили и иконка
sql/schema.sql            SQL-схема
instance/demo.sqlite3     учебная база
tests/                    автоматизированные проверки
docs/                     описание системы и инструкции
vendor/                   PySocks для установки через SOCKS-прокси
.github/workflows/        проверки и архив исходников
```

Рабочая база, `.venv` и локальные секреты исключены из Git. Лицензия PySocks хранится
в [vendor/PySocks-LICENSE.txt](vendor/PySocks-LICENSE.txt).

## Документация

[Протокол проверки документов от 30.11.2026](docs/acceptance/documents_publication.md).

- [Материалы для доработки отчёта по замечаниям преподавателя](docs/report_materials/README.md)
- [Логические строки: методика и расчёт](docs/logical_loc.md)

- [Текущий комплект для проверки](practice_docs/)
- [Финальные проверки версии 2.0.0](docs/acceptance/release_readiness.md)

- Отчёт по преддипломной практике: [DOCX](practice_docs/Коробейникова_Мария_Вячеславовна_ПД_отчет.docx), [PDF](practice_docs/Коробейникова_Мария_Вячеславовна_ПД_отчет.pdf)
- Техническое задание: [DOCX](practice_docs/Техническое_задание.docx), [PDF](practice_docs/Техническое_задание.pdf)

- [Руководство пользователя](docs/user_guide.md)
- [Архитектура](docs/architecture.md)
- [Устройство версии Flask](docs/architecture_flask.md)
- [Объём исходников](docs/loc_audit.md)
- [Состав версии 2.0.0](docs/release.md)
- [Структура базы](docs/database.md)
- [Пояснения к коду](docs/code_guide.md)
- [От формы до ответа Flask](docs/flask_routes_explained.md)
- [Безопасность](docs/security.md)
- [Обмен файлами](docs/file_exchange.md)
- [Проверенные сценарии обмена](docs/file_exchange_cases.md)
- [Проверки](docs/verification.md)
- [Тест-план и сценарии приёмки](docs/test_plan.md)
- [Требования и подтверждающие материалы](docs/acceptance/traceability.md)
- [Исправления и повторные проверки](docs/acceptance/defects_register.md)
- [Приёмка по ролям](docs/acceptance/role_checks.md)
- [Проверка чистой установки](docs/acceptance/launch_walkthrough.md)
- [Браузеры и снимки интерфейса](docs/acceptance/browser_protocol.md)
- [Интерфейс на iPad, iPhone и Windows](docs/acceptance/devices_protocol.md)
- [Активность и уведомления](docs/acceptance/notifications_protocol.md)
- [Справочник СЗИ](docs/acceptance/assets_protocol.md)
- [Пользователи и аудит](docs/acceptance/users_audit_protocol.md)
- [Услуги и обратная связь](docs/acceptance/services_feedback_protocol.md)
- [Настройки, аналитика и JSON](docs/acceptance/admin_tools_protocol.md)
- [Протокол CSV/XLSX](docs/acceptance/export_protocol.md)

Система не настраивает оборудование защиты и не подключена к корпоративным каталогам.
Для эксплуатации в сети нужны HTTPS, постоянный ключ сессий, резервирование и ограничение
доступа к файлам базы.

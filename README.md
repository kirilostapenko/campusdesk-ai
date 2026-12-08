# CampusDesk AI — ПР14

Помічник оператора IT-підтримки. Поточний етап — walking skeleton, без реального AI API. Чернетка зберігається в SQLite, не є підтвердженим тікетом.

## Запуск (Windows PowerShell)

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-dev.txt
Copy-Item .env.example .env
.venv\Scripts\python.exe -m uvicorn app.main:create_app --factory --port 8000
```

Відкрити http://127.0.0.1:8000, health: /api/health, OpenAPI: /docs. Токен локального демо вже в полі. Вводити лише синтетичні дані. Для тесту збою зупинити сервер, встановити в .env `MOCK_FAILURE_KIND=rate_limit` і `MOCK_FAILURE_RATE=1`, перезапустити; після демонстрації повернути `none` та `0`.

Тести: `.venv\Scripts\python.exe -m pytest -q`. Журнал: logs/app.jsonl. Зіставити записи за request_id. База: state/campusdesk.sqlite3.

[Архітектура](docs/architecture.md) · [API](docs/api.md) · [Паспорт](docs/passport.md) · [Backlog](docs/backlog.md) · [ADR](docs/adr/) · [AI usage](AI_USAGE.md).

Обмеження: лише mock, один локальний оператор, без реального пошуку, підтвердження, квот та фонового виконання. Ці можливості належать наступним етапам. Автор: Кіріл Остапенко.

# CampusDesk AI — ПР20
Навчальна IT-підтримка: класифікація звернень, чернетка з довідником, правки й підтвердження оператором. Лише синтетичні дані. Демонстраційна адреса на момент перевірки: https://campusdesk-ai-production.up.railway.app (Railway, доступність залежить від тарифу); доступ через демонстраційний токен, який адміністратор передає окремо.

## Чистий запуск без ключа (Python 3.11.9)
Windows PowerShell:
```powershell
py -3.11 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-dev.txt
Copy-Item .env.example .env
.venv\Scripts\python.exe -m app.init_data
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -m app.start
```
Linux:
```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt -r requirements-dev.txt
cp .env.example .env
python -m app.init_data
python -m pytest -q
python -m app.start
```
Ініціалізація виводить Storage initialized; сервер відкривається на http://127.0.0.1:8000. Токен local-demo-only лише локально. В іншому терміналі: `python scripts/smoke.py http://127.0.0.1:8000` (Windows: замість python використайте `.venv\Scripts\python.exe`).

## Groq
У .env задайте LLM_PROVIDER=groq, LLM_MODEL=openai/gpt-oss-20b, LLM_API_KEY (власний ключ). Перезапустіть сервер; smoke з `--provider groq`. Не публікуйте ключ. Оцінювання: `python -m eval.quality --real --label new --k 3 --delay 15`. Індекс: `python -m eval.retrieval`.

## Конфігурація
Повний перелік і значення: [.env.example](.env.example).

| Змінні | Призначення |
|---|---|
| APP_ENV, HOST, PORT, APP_VERSION, APP_COMMIT | режим, адреса, порт, версія |
| CORS_ORIGIN | дозволений HTTPS origin |
| DEMO_TOKEN, ACCESS_TOKEN | секрет доступу (DEMO_TOKEN має пріоритет) |
| DATA_DIR, DB_PATH, LOG_FILE | постійний каталог, SQLite, локальний журнал |
| LLM_PROVIDER, LLM_MODEL, LLM_API_KEY, LLM_BASE_URL | провайдер, модель, секрет, endpoint |
| LLM_TIMEOUT_S, LLM_ATTEMPTS, REQUEST_DEADLINE | тайм-аути та повтори |
| AI_ENABLED, AI_FALLBACK, CACHE_TTL | вимикач, резервний режим, кеш |
| DAILY_BUDGET_USD, DAILY_TOKENS, INPUT_PRICE, OUTPUT_PRICE | бюджет і розрахункові тарифи |
| USER_RPM, AI_CONCURRENCY | ліміти |
| MOCK_DELAY_MS, MOCK_FAILURE_KIND, MOCK_FAILURE_RATE, RETRIEVAL_FAILURE | симуляція збоїв |

## Розгортання
[Інструкція, стан, перевірка та відкат](docs/deployment.md). [Архітектура](docs/architecture.md), [ПР19](docs/PR19_findings.md), [AI_USAGE](AI_USAGE.md). Обмеження: один процес, спільний операторський токен, приблизний бюджет, TF-IDF, можливі помилки LLM; оператор перевіряє кожну чернетку. Розгортання через Cloudflare Quick Tunnel перевірено. [Результати ПР20](docs/PR20_findings.md). Основне розгортання перенесено на Railway; локальний ПК і тунель більше не потрібні. Чистий клон та тег ще потрібно підтвердити.

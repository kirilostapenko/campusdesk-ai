# ПР20 — розгортання CampusDesk AI

## Складові та стан
| Складова | Ресурси (планові, не виміряні) | Перезапуск |
|---|---|---|
| FastAPI/Uvicorn, один процес, HTML | 300–512 МБ RAM разом із TF-IDF; диск для пакетів до 1 ГБ | процес запускається знову |
| SQLite: чернетки, idempotency, spend, token_spend | резерв 1 ГБ диска | зберігаються у DATA_DIR |
| TF-IDF, 12 синтетичних статей | невеликий індекс у RAM | відбудовується з коду |
| Кеш, rate limit, circuit breaker | обмежений кеш 256 записів | свідомо втрачаються |
| Журнал | stdout у production, локально ротація | збереження залежить від платформи |
| Groq API | зовнішній сервіс, мережа | окремий ключ, модель gpt-oss-20b |
| Локальні ваги, завантаження файлів, фонові задачі | відсутні | не застосовується |

## ADR: середовище
Обрано власний ПК Windows із Cloudflare Quick Tunnel: збереження SQLite на локальному диску без платного persistent disk Render. Альтернативи: Render із постійним диском (потребує перевірки тарифу), власний сервер із HTTPS reverse proxy. Dockerfile не потрібний: native Python 3.11.9, зафіксовані залежності, cloudflared встановлюється через winget. Один worker через стан кешу, rate limit та circuit breaker у пам’яті. Quick Tunnel без гарантії uptime, адреса змінюється після перезапуску тунелю. Порт 8001, один процес, планові ресурси в таблиці вище; фактичні RAM і час старту не виміряні. Погодження викладачем ще не підтверджено.

## Інструкція Windows
1. Виконати швидкий запуск за README, зупинити сервер. Встановити `winget install --id Cloudflare.cloudflared --exact`, відкрити новий термінал, перевірити `cloudflared --version`.
2. Перед публікацією задати випадковий DEMO_TOKEN (щонайменше 24 символи), окремий LLM_API_KEY, APP_ENV=production, HOST=127.0.0.1, PORT=8001, DATA_DIR=state, APP_VERSION=0.20.0, LLM_PROVIDER=groq, LLM_MODEL=openai/gpt-oss-20b, AI_ENABLED=true, AI_FALLBACK=false. Рекомендовані демонстраційні ліміти: USER_RPM=5, DAILY_TOKENS=20000, DAILY_BUDGET_USD=0.10, AI_CONCURRENCY=1; фактичні значення перевірити локально. Квоту Groq перевірити в кабінеті. Не публікувати секрети.
3. Запустити `cloudflared tunnel --url http://127.0.0.1:8001`. Отриману HTTPS-адресу без кінцевого слеша записати в CORS_ORIGIN. Не закривати тунель. Змінні оболонки мають пріоритет над .env.
4. Ініціалізація: `.venv\Scripts\python.exe -m app.init_data`. Запуск: `.venv\Scripts\python.exe -m app.start`. Перевірити /health/ready та /version. Для релізу встановити `$env:APP_COMMIT = (git rev-parse HEAD)` перед запуском.
5. У другому терміналі без виведення секрету завантажити токен із .env і виконати smoke:

```powershell
$env:DEMO_TOKEN = (.venv\Scripts\python.exe -c "from app.settings import Settings; print(Settings.from_env().token.get_secret_value())")
.venv\Scripts\python.exe scripts/smoke.py https://YOUR-TUNNEL.trycloudflare.com --provider groq
Remove-Item Env:DEMO_TOKEN
```

6. Перевірити UI та stdout журнал сервера за X-Request-ID, не публікувати секрети. Перезапустити лише Python, перевірити попередній ID і бюджет до нового smoke. Перевірити AI_ENABLED=false, ліміти та відновити налаштування.
7. Відкат: зупинити сервер, зробити резервну копію SQLite, запустити попередній перевірений коміт в окремій теці з відповідними залежностями та конфігурацією; перевірити сумісність схеми БД. Після захисту зупинити тунель і сервер, відкликати ключ та токен.

## Протокол
Фактичні результати: [PR20_findings.md](PR20_findings.md). Публічний smoke і UI пройдено; локальний restart підтвердив збереження історії та бюджету. Повторний smoke після restart розгорнутої версії, незалежна перевірка та чистий клон ще не підтверджені.

## Основне середовище: Railway

Після перевірки Quick Tunnel обрано Railway для незалежної від ПК демонстрації. Підключити GitHub main, задати Custom Start Command `python -m app.start`, використати сумісну версію Python 3.11 (успішна збірка 3.11.18), створити Volume. У Variables задати APP_ENV=production, HOST=0.0.0.0, PORT=8000, DATA_DIR рівним фактичному шляху монтування Volume, CORS_ORIGIN=https://campusdesk-ai-production.up.railway.app, LLM_PROVIDER=groq, LLM_MODEL=openai/gpt-oss-20b, секретні LLM_API_KEY та DEMO_TOKEN. Решта параметрів — за .env.example та обраними лімітами. Згенерувати домен на порт 8000, застосувати Deploy. Не публікувати секрети.

Smoke (Git Bash):
```bash
read -s -p "Token: " DEMO_TOKEN
export DEMO_TOKEN
./.venv/Scripts/python.exe scripts/smoke.py https://campusdesk-ai-production.up.railway.app --provider groq
unset DEMO_TOKEN
```

Результат: 3/3 OK. Історія містить 4 попередні чернетки. Для підтвердження persistence зафіксувати ID і бюджет, виконати Restart та порівняти їх перед повторним smoke. Переглянути Deploy Logs без секретів. Для rollback використати попередній успішний deployment, попередньо перевіривши сумісність SQLite та резервну копію. Railway не гарантує безстрокову безплатну роботу.

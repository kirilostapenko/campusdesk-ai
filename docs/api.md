# API v0.14

| Метод | Вхід | Результат |
|---|---|---|
| GET / | — | 200 HTML |
| GET /api/health | — | 200 або 503, стан SQLite, версія, mock, index not_loaded, uptime |
| POST /api/drafts | Bearer token; JSON `text` 15–1200 символів | 201 Record |
| GET /api/drafts/{id} | Bearer token | 200 Record або 404 |

Record: id, owner, created_at (UTC ISO), status=draft, draft. Draft: category, summary, references (article_id, article_title, steps), source, missing_information, needs_human_review, warning. У ПР14 references порожній. Помилки: 401 доступ, 422 вхід, 429 rate_limit, 503 unavailable, 504 timeout, 502 invalid_output, 500 internal. Формат: `{"error":{"kind":"timeout","message":"...","retryable":true,"request_id":"..."}}`. Заголовок X-Request-ID корелює журнал.

Контракт провайдера: generate(ProviderRequest) → ProviderResult; stream → iterator фрагментів (mock повертає один фрагмент); ProviderError(kind,message,retryable). Запит: messages, model, timeout, temperature, max_tokens; результат: text, model, input_tokens, output_tokens. Mock токени нуль, не вимірювання реальної моделі. Structured: summary (1–200), article_ids (до 3), missing_information (до 5). Pydantic забороняє зайві поля. Реальний адаптер ПР15, пошук ПР16. Синхронний прототип; фоновий контракт за потреби на ПР17, не реалізований. OpenAPI: /docs.

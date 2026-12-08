# Архітектура ПР14

Контекст: оператор (людина) → CampusDesk AI (код) → Groq (модель, ПР15). Оператор підтверджуватиме тікет у ПР17.

```mermaid
flowchart LR
 U[Оператор] -->|введення| UI[HTML]
 UI <-->|HTTP JSON| C[FastAPI]
 C <-->|Python| S[Service]
 S <-->|SQL| DB[(SQLite: чернетки)]
 S --> O[Orchestration]
 O --> G[Gateway]
 G --> M[Mock provider]
 G -. ПР15 HTTPS .-> L[Groq]
 O -. ПР16 .-> I[TF-IDF index]
```

Контролер `main.py` перевіряє HTTP та токен; `service.py` керує сценарієм; `orchestration.py` збирає повідомлення і перевіряє JSON; `gateway.py` знає модель і параметри; `providers/base.py` визначає контракт; `providers/mock.py` імітує модель без мережі. `storage.py` створює SQLite і зберігає чернетки за власником; `settings.py` читає середовище; `telemetry.py` записує лише події та request_id. Довідник і реальна генерація ще не реалізовані. Тікет не створюється.

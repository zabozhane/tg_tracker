# Архитектура проекта: Health Assistant Telegram Bot

## 1. Структура директорий

```
tg_tracker/
├── .env.example              # Пример переменных окружения
├── .env                      # Реальные секреты (в .gitignore)
├── .gitignore
├── pyproject.toml            # Dependency management (современный стандарт)
├── Dockerfile
├── docker-compose.yml        # Для удобства запуска с БД
├── README.md
├── ARCHITECTURE.md           # Этот файл
│
├── src/
│   ├── __init__.py
│   ├── main.py               # Точка входа: инициализация бота, scheduler, DI
│   │
│   ├── config/
│   │   ├── __init__.py
│   │   └── settings.py       # Загрузка .env через pydantic-settings (валидация на старте)
│   │
│   ├── models/
│   │   ├── __init__.py
│   │   ├── base.py           # DeclarativeBase, engine, session factory
│   │   └── health.py         # SQLAlchemy ORM модели: Meal, Sleep, Activity, DailyStats
│   │
│   ├── repositories/
│   │   ├── __init__.py
│   │   ├── base.py           # Generic CRUD интерфейс (абстракция от БД)
│   │   ├── meal_repo.py      # Специфичные запросы для еды
│   │   ├── sleep_repo.py     # Специфичные запросы для сна
│   │   └── activity_repo.py  # Специфичные запросы для активности
│   │
│   ├── services/
│   │   ├── __init__.py
│   │   ├── meal_service.py   # Бизнес-логика: парсинг фото, вызов Vision, сохранение
│   │   ├── sleep_service.py  # Бизнес-логика валидации и расчёта сна
│   │   ├── activity_service.py
│   │   ├── analytics_service.py  # Агрегация 7-дневных трендов
│   │   └── report_service.py # Генерация текстовых рекомендаций через OpenAI
│   │
│   ├── ai/
│   │   ├── __init__.py
│   │   ├── vision_client.py  # Обёртка над OpenAI Vision API
│   │   └── text_client.py    # Обёртка над OpenAI Chat API для рекомендаций
│   │
│   ├── handlers/
│   │   ├── __init__.py
│   │   ├── commands.py       # /start, /help
│   │   ├── food.py           # Обработка фото еды, кнопки
│   │   ├── sleep.py          # Ввод времени сна
│   │   ├── activity.py       # Ввод активности
│   │   ├── reports.py        # По запросу отчёт
│   │   ├── history.py        # История записей
│   │   └── keyboards.py      # Фабрика InlineKeyboard / ReplyKeyboard
│   │
│   ├── scheduler/
│   │   ├── __init__.py
│   │   └── jobs.py           # APScheduler: daily 09:00 report job
│   │
│   └── utils/
│       ├── __init__.py
│       ├── logger.py         # Конфигурация логирования
│       └── validators.py     # Валидация входных данных (время, числа, строки)
│
├── tests/
│   ├── __init__.py
│   ├── conftest.py           # Фикстуры: БД в памяти, моки OpenAI, mock bot
│   ├── test_repositories/
│   ├── test_services/
│   ├── test_ai/
│   ├── test_handlers/
│   └── test_scheduler/
│
└── .venv/                    # Виртуальная среда (в .gitignore)
```

---

## 2. Почему такая архитектура?

### 2.1 layered architecture (слоистая архитектура)

**Выбор:** Классическая слоистая архитектура с чётким разделением ответственности.

```
Telegram Handlers → Services → Repositories → Database
                         ↓
                      AI Clients
                         ↓
                   Scheduler (вызывает Services)
```

**Почему:**

| Слой | Зачем | Что изолирует |
|------|-------|---------------|
| **Handlers** | Принимают сообщения от Telegram, парсят ввод, показывают клавиатуры | Telegram-specific логика не смешивается с бизнес-логикой |
| **Services** | Содержат бизнес-правила: валидация, расчёты, координация репозиториев и AI | Можно заменить Telegram на Web API без переписывания логики |
| **Repositories** | Абстракция доступа к данным | Можно заменить SQLite на PostgreSQL без изменения сервисов |
| **AI Clients** | Обёртки над OpenAI API | Можно заменить OpenAI на другой провайдер |
| **Scheduler** | Периодические задачи | Отделён от handler lifecycle |

**Альтернативы:**
- **Clean Architecture / Hexagonal** — избыточно для проекта на 1 пользователя. Больше boilerplate, больше файлов.
- **Fat models (Django-style)** — смешивает ORM с бизнес-логикой, плохо тестируется.
- **Без разделения (всё в handlers)** — быстро для прототипа, но невозможно тестировать и расширять.

**Решение для MVP:** Слоистая архитектура — золотая середина. Достаточно структуры для тестируемости, но без излишней абстракции.

---

### 2.2 Dependency Injection

**Выбор:** Ручной DI через передачу зависимостей в конструкторы (без фреймворка).

```python
# main.py — композиция зависимостей в одной точке
meal_repo = MealRepository(session_factory)
meal_service = MealService(meal_repo, vision_client)
```

**Почему:** Для одного пользователя DI-контейнер (injector, dishka) — overkill. Ручная композиция в `main.py` прозрачна и проста.

**Масштабируемость:** Если проект вырастет, легко подключить `dishka` или `dependency-injector`.

---

### 2.3 pyproject.toml вместо requirements.txt

**Почему:**
- Современный стандарт PEP 621
- Единый файл для метаданных, зависимостей, настроек инструментов
- Поддержка групп зависимостей (dev, test)
- pip install -e . работает напрямую

**Альтернативы:**
- `requirements.txt` — legacy, нет групп зависимостей
- `poetry` / `uv` — отлично, но добавляют ещё один инструмент. Для MVP `pip + pyproject.toml` достаточно.

---

## 3. Ответственность каждого слоя

### 3.1 Handlers (`src/handlers/`)

**Делают:**
- Регистрируют callback/query handlers в python-telegram-bot
- Парсят пользовательский ввод (текст, фото, кнопки)
- Валидируют формат на уровне UI (например, просят ввести время повторно)
- Вызывают сервисы и форматируют ответ пользователю
- Создают клавиатуры через `keyboards.py`

**НЕ делают:**
- Не работают с БД напрямую
- Не содержат бизнес-логику расчётов
- Не вызывают AI API напрямую

### 3.2 Services (`src/services/`)

**Делают:**
- Содержат бизнес-правила (например: "сон не может быть > 24 часов")
- Координируют вызовы репозиториев и AI клиентов
- Преобразуют данные между слоями (DTO)
- Генерируют агрегированные данные для отчётов

**НЕ делают:**
- Не знают о Telegram (нет `Update`, `ContextTypes`)
- Не пишут SQL
- Не форматируют сообщения для пользователя

### 3.3 Repositories (`src/repositories/`)

**Делают:**
- CRUD операции через SQLAlchemy
- Специфичные запросы (например, "средний белок за 7 дней")
- Работают с SQLAlchemy session

**НЕ делают:**
- Не содержат бизнес-логику
- Не валидируют данные (только типизация ORM)

### 3.4 AI Clients (`src/ai/`)

**Делают:**
- Инкапсулируют вызовы OpenAI API
- Формируют промпты
- Парсят JSON-ответы из Vision API
- Обрабатывают retry, timeout, rate limits

**НЕ делают:**
- Не знают о доменной модели (Meal, Sleep)
- Не работают с БД

### 3.5 Scheduler (`src/scheduler/`)

**Делает:**
- Регистрирует APScheduler job на 09:00
- Вызывает `report_service.generate_daily_report()`
- Ловит ошибки и логирует их (не роняет бота)

### 3.6 Config (`src/config/`)

**Делает:**
- Загружает `.env` через `pydantic-settings`
- Валидирует типы на старте (если TOKEN пустой — падает сразу, а не в runtime)
- Предоставляет единый объект `settings` всему приложению

---

## 4. Модель данных

```
Table: meals
- id (PK)
- created_at (UTC)
- dish_name (string)
- weight_g (float)
- calories (float)
- protein_g (float)
- fat_g (float)
- carbs_g (float)
- fiber_g (float)

Table: sleep_records
- id (PK)
- date (date) — дата ночи
- bedtime (datetime) — время "лёг"
- wake_time (datetime) — время "встал"
- duration_hours (float) — вычисляется

Table: activity_records
- id (PK)
- date (date)
- activity_type (string) — "бег", "ходьба", "силовая"
- duration_minutes (int)

Table: daily_stats (денормализация для быстрого чтения)
- date (PK)
- total_calories
- total_protein
- total_activity_minutes
- sleep_hours
```

**Почему daily_stats:** Ускоряет запросы агрегации. Обновляется при каждой записи. Для 1 пользователя не критично, но хорошая практика.

**Альтернатива:** Не денормализовать, считать агрегаты на лету. Для MVP это тоже приемлемо. daily_stats — оптимизация на будущее.

---

## 5. Roadmap разработки

### Этап 1: Foundation (Дни 1-2)

| Задача | Зачем первым |
|--------|-------------|
| 1.1 Создать `pyproject.toml` с зависимостями | Без зависимостей ничего не запустить |
| 1.2 Настроить `.venv`, `.env.example`, `.gitignore` | Инфраструктура разработки |
| 1.3 Создать `config/settings.py` с pydantic-settings | Конфиг нужен всем слоям |
| 1.4 Настроить логирование | Без логов невозможно дебажить |
| 1.5 Создать `models/base.py` — engine, session | ORM foundation |
| 1.6 Создать ORM модели (`models/health.py`) | Без моделей нет репозиториев |
| 1.7 Написать миграции/autocreate таблиц | БД должна существовать |

**Почему этот порядок:** Каждый шаг зависит от предыдущего. Нельзя создать репозиторий без модели, нельзя создать сервис без репозитория.

### Этап 2: Repositories + Базовые сервисы (Дни 3-4)

| Задача | Зачем |
|--------|-------|
| 2.1 `base.py` — GenericRepository | Базовый CRUD для всех сущностей |
| 2.2 `meal_repo.py`, `sleep_repo.py`, `activity_repo.py` | Специфичные запросы |
| 2.3 Тесты репозиториев (SQLite in-memory) | Убедиться что запросы работают |
| 2.4 `meal_service.py` — сохранение nutrition данных | Первый сервис |
| 2.5 `sleep_service.py`, `activity_service.py` | Остальные сервисы |

### Этап 3: AI Integration (Дни 5-6)

| Задача | Зачем |
|--------|-------|
| 3.1 `vision_client.py` — анализ фото еды | Ключевая фича |
| 3.2 `text_client.py` — генерация рекомендаций | Утренний отчёт |
| 3.3 Тесты AI клиентов (mock OpenAI) | Не тратить токены на тестах |

### Этап 4: Telegram Handlers (Дни 7-9)

| Задача | Зачем |
|--------|-------|
| 4.1 `keyboards.py` — фабрикаи клавиатур | Переиспользуемый UI |
| 4.2 `/start`, главное меню | Точка входа пользователя |
| 4.3 Handler фото еды → Vision → сохранение | Главная фича |
| 4.4 Handler ввода сна | Вторая фича |
| 4.5 Handler ввода активности | Третья фича |
| 4.6 Handler "Показать отчёт" | On-demand отчёт |
| 4.7 Handler "История" | Просмотр записей |

### Этап 5: Scheduler (День 10)

| Задача | Зачем |
|--------|-------|
| 5.1 `analytics_service.py` — 7-дневные агрегаты | Данные для отчёта |
| 5.2 `report_service.py` — генерация через OpenAI | Текст рекомендаций |
| 5.3 APScheduler job на 09:00 | Автоматический отчёт |

### Этап 6: Docker + CI (День 11)

| Задача | Зачем |
|--------|-------|
| 6.1 `Dockerfile` | Воспроизводимый деплой |
| 6.2 `docker-compose.yml` | Удобный локальный запуск |
| 6.3 Настроить pytest в CI (опционально) | Автоматические проверки |

### Этап 7: Полировка (День 12)

| Задача | Зачем |
|--------|-------|
| 7.1 Обработка ошибок (retry, graceful degradation) | Надёжность |
| 7.2 Edge cases (пустые ответы AI, таймауты) | Robustness |
| 7.3 README с инструкцией запуска | Документация |

---

## 6. MVP порядок реализации

Если нужно запустить минимальную рабочую версию быстрее — вот сокращённый путь:

1. **pyproject.toml + .venv + config** — инфраструктура
2. **ORM модели + БД** — данные
3. **Handler фото еды → Vision API → сохранение** — ядро ценности
4. **Handler "Показать отчёт"** — базовый просмотр данных
5. **APScheduler + утренний отчёт** — автоматизация
6. **Остальные handlers (сон, активность, история)** — допиливание

**Что вырезать из MVP:**
- `daily_stats` денормализация (считать на лету)
- `analytics_service` тренды (простые средние без trend direction)
- История с пагинацией (просто последние 10 записей)
- Тесты (написать после MVP, перед продакшеном)

---

## 7. Стратегия тестирования

### 7.1 Пирамида тестов

```
        ┌─────────┐
        │ E2E (0) │  ← Не нужно для MVP, бот тестируется вручную
        ├─────────┤
     ┌──┴─────────┴──┐
     │ Integration   │  ← Сервисы + mock репозитории + mock AI
     ├───────────────┤
  ┌──┴───────────────┴──┐
  │ Unit (много)        │  ← Репозитории, валидаторы, аналитика
  └─────────────────────┘
```

### 7.2 Фикстуры (`conftest.py`)

```python
@pytest.fixture
def db_session():
    """SQLite in-memory для каждого теста — полная изоляция."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with sessionmaker(engine)() as session:
        yield session
    # Автоматическая очистка после теста

@pytest.fixture
def mock_vision_client():
    """Mock OpenAI Vision — не тратим токены."""
    with patch("src.ai.vision_client.OpenAI") as mock:
        mock.return_value.chat.completions.create.return_value = ...
        yield mock

@pytest.fixture
def mock_telegram_bot():
    """Mock python-telegram-bot для тестов handlers."""
    # Используем telegram.ext.ApplicationBuilder().token("test").build()
```

### 7.3 Что тестировать

| Слой | Что тестировать | Чем мокать |
|------|-----------------|------------|
| Repositories | CRUD, 7-day aggregation queries | SQLite in-memory |
| Services | Бизнес-правила, координация | Mock repositories |
| AI Clients | Формирование промптов, парсинг JSON | Mock OpenAI responses |
| Handlers | Парсинг ввода, вызов сервисов | Mock services, Mock bot |
| Scheduler | Job вызывается, ошибки не роняют | Mock time, Mock services |

---

## 8. .env.example

```env
# Telegram Bot Token (от @BotFather)
TELEGRAM_BOT_TOKEN=123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11

# OpenAI API Key
OPENAI_API_KEY=sk-proj-xxxxxxxxxxxxxxxxxxxxxxxx

# Время ежедневного отчёта (24h формат)
REPORT_TIME=09:00

# Часовой пояс пользователя
TIMEZONE=Europe/Amsterdam

# OpenAI модели (опционально, есть дефолты)
OPENAI_VISION_MODEL=gpt-4o-mini
OPENAI_TEXT_MODEL=gpt-4o-mini

# Логирование
LOG_LEVEL=INFO
```

---

## 9. Dockerfile (архитектурный)

```dockerfile
# Multi-stage build не нужен — проект маленький
FROM python:3.12-slim

# Non-root пользователь (безопасность)
RUN useradd -m appuser

WORKDIR /app

# Копируем только pyproject.toml для кэширования слоёв
COPY pyproject.toml ./

# Установка зависимостей
RUN pip install --no-cache-dir .

# Копируем код
COPY src/ ./src/

# Non-root
USER appuser

CMD ["python", "-m", "src.main"]
```

**Почему:**
- `slim` образ — меньше攻击面
- Отдельный слой для зависимостей — кэш при пересборке
- Non-root — security best practice
- `pip install .` — устанавливает из pyproject.toml

**Синхронизация .venv и Docker:**
- `.venv` только для локальной разработки
- Docker собирает зависимости из `pyproject.toml` независимо
- Один источник правды — `pyproject.toml`
- Нет конфликта: pip в контейнере != pip в .venv

---

## 10. Рекомендации

### 10.1 Логирование

```python
# Структурированное логирование через standard logging
import logging

logger = logging.getLogger(__name__)

# Формат: время | уровень | модуль | сообщение
# Для production: JSON формат (python-json-logger)
```

**Что логировать:**
- Start/stop бота
- Каждое входящее сообщение (user_id, type) — без персональных данных
- Вызовы AI API (латентность, статус)
- Ошибки с stacktrace
- Scheduler job start/complete

**НЕ логировать:**
- API ключи
- Содержимое фото
- Персональные данные в plaintext

### 10.2 Обработка ошибок

```
┌─────────────────────────────────────────┐
│  Handler                                │
│  ┌───────────────────────────────────┐  │
│  │  try:                             │  │
│  │    service.do_something()         │  │
│  │  except ServiceError as e:        │  │
│  │    logger.error(...)              │  │
│  │    update.message.reply_text(     │  │
│  │      "Произошла ошибка, попробуйте│  │
│  │       позже"                      │  │
│  │    )                              │  │
│  └───────────────────────────────────┘  │
└─────────────────────────────────────────┘
```

**Правила:**
- Сервисы бросают кастомные исключения (`MealAnalysisError`, `ReportGenerationError`)
- Handlers ловят и показывают user-friendly сообщения
- Scheduler ловит все ошибки — job не должен ронять бота
- OpenAI API: retry с exponential backoff (через `tenacity`)

### 10.3 Валидация входных данных

| Источник | Валидация | Где |
|----------|-----------|-----|
| `.env` | Pydantic-settings на старте | `config/settings.py` |
| Текст от пользователя (время) | Regex + parse + business rules | `utils/validators.py` |
| JSON от OpenAI | Pydantic model validation | `ai/vision_client.py` |
| Числа (вес, длительность) | Range checks | Services |

### 10.4 Структура сервисного слоя

```python
class MealService:
    def __init__(self, meal_repo: MealRepository, vision: VisionClient):
        self.meal_repo = meal_repo
        self.vision = vision

    async def analyze_and_save(self, photo_file_id: str) -> MealDTO:
        """Основной метод: фото → AI → валидация → сохранение → return DTO"""
        # 1. Вызвать AI
        nutrition_data = await self.vision.analyze_photo(photo_file_id)

        # 2. Валидировать
        validated = self._validate(nutrition_data)

        # 3. Сохранить
        meal = await self.meal_repo.create(validated)

        # 4. Вернуть DTO (не ORM объект!)
        return MealDTO.from_orm(meal)
```

**Почему DTO вместо ORM моделей:** Сервисы не должны возвращать SQLAlchemy объекты наружу — это leaking абстракции. DTO — чистые dataclass/pydantic модели.

### 10.5 Разделение бизнес-логики и Telegram

```
Telegram Layer (handlers)          Business Layer (services)
─────────────────────────          ─────────────────────────
- Update, ContextTypes             - Чистые Python функции
- reply_text(), send_photo()       - Без зависимостей от Telegram
- InlineKeyboardMarkup             - Тестируются без моков бота
- Форматирование сообщений         - Возвращают DTO, а не строки
```

**Преимущества:**
- Можно написать Web API поверх тех же сервисов
- Сервисы тестируются unit-тестами без telegram mocks
- Handlers тонкие — только routing и formatting

### 10.6 Управление зависимостями

```toml
# pyproject.toml
[project]
name = "tg-tracker"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = [
    "python-telegram-bot>=21.0",
    "openai>=1.30.0",
    "sqlalchemy>=2.0",
    "aiosqlite>=0.20",       # Async SQLite driver
    "pydantic-settings>=2.3",
    "apscheduler>=3.10",
    "python-dotenv>=1.0",
    "pytz>=2024.1",
    "tenacity>=8.5",         # Retry logic
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0",
    "pytest-asyncio>=0.23",
    "pytest-cov>=5.0",
    "ruff>=0.4",            # Linter + formatter
    "mypy>=1.10",           # Type checker
]

[tool.pytest.ini_options]
testpaths = ["tests"]
asyncio_mode = "auto"

[tool.ruff]
line-length = 100
target-version = "py312"
```

---

## 11. Работа с .venv

### Создание

```bash
# В корне проекта
python3.12 -m venv .venv
```

### Активация

```bash
# macOS / Linux
source .venv/bin/activate

# Windows
.venv\Scripts\activate
```

### Установка зависимостей

```bash
# Все зависимости (production)
pip install -e .

# С dev зависимостями
pip install -e ".[dev]"

# Добавить новый пакет
pip install <package>
# И добавить в pyproject.toml вручную (или pip-tools)
```

### Запуск проекта

```bash
# После активации .venv
python -m src.main
```

### Синхронизация .venv ↔ Docker

```
.pyproject.toml (single source of truth)
        │
        ├──→ pip install -e . → .venv (локальная разработка)
        │
        └──→ COPY pyproject.toml + pip install . → Docker image
```

**Нет ручной синхронизации.** Оба окружения читают из `pyproject.toml`.

---

## 12. Масштабируемость: что заложено на будущее

| Текущее | Если вырастет | Как перейти |
|---------|---------------|-------------|
| SQLite | PostgreSQL | Заменить engine URL, добавить alembic |
| 1 пользователь | Multi-user | Добавить user_id FK, авторизацию |
| In-process scheduler | Celery / Redis | Вынести jobs в worker |
| OpenAI direct | Gateway + caching | Добавить кэш, rate limiter |
| Direct AI calls | LangChain / LlamaIndex | Если нужны сложные chains |
| Нет миграций | Alembic | `alembic init`, авто-генерация |
| pyproject.toml | uv / poetry | Мигрировать без изменения кода |

---

## 13. Решения: MVP vs Production

| Решение | MVP | Production-ready |
|---------|-----|------------------|
| БД | SQLite file | SQLite + WAL mode |
| Миграции | `create_all()` | Alembic |
| Тесты | После MVP | TDD |
| CI/CD | Нет | GitHub Actions |
| Мониторинг | Логи | Sentry + health checks |
| AI fallback | Retry | Кэш прошлых ответов |

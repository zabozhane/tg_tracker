# Health Assistant Telegram Bot

Персональный Telegram-бот для анализа состояния здоровья: питание, сон, физическая активность.

## Возможности

- **Фото еды** → OpenAI Vision API → калории, БЖУ, вес
- **Сон** — ввод времени отхода ко сну и пробуждения, расчёт длительности
- **Активность** — тип + длительность в минутах
- **Ежедневный отчёт** в 09:00 по Москве — 5-6 персональных рекомендаций
- **История** — последние записи по всем категориям

## Быстрый старт

### 1. Создание виртуальной среды

```bash
python3.12 -m venv .venv
```

### 2. Активация

```bash
# macOS / Linux
source .venv/bin/activate

# Windows
.venv\Scripts\activate
```

### 3. Установка зависимостей

```bash
# Все зависимости (production)
pip install -e .

# С dev зависимостями (тесты, линтеры)
pip install -e ".[dev]"
```

### 4. Конфигурация

```bash
cp .env.example .env
```

Откройте `.env` и укажите:
- `TELEGRAM_BOT_TOKEN` — токен от [@BotFather](https://t.me/BotFather)
- `OPENAI_API_KEY` — ключ с [platform.openai.com](https://platform.openai.com/api-keys)

### 5. Запуск

```bash
python -m src.main
```

### 6. Запуск в Docker

```bash
docker compose up -d
```

## Структура проекта

```
src/
├── main.py              # Точка входа, DI, запуск
├── config/              # Настройки (pydantic-settings)
├── models/              # SQLAlchemy ORM модели
├── repositories/        # Доступ к данным (CRUD + агрегации)
├── services/            # Бизнес-логика, валидация, DTO
├── ai/                  # OpenAI Vision и Text клиенты
├── handlers/            # Telegram handlers (UI слой)
├── scheduler/           # APScheduler (ежедневный отчёт)
└── utils/               # Утилиты (логирование, валидация)
```

## Архитектура

```
Telegram Handlers → Services → Repositories → SQLite
                         ↓
                      AI Clients (OpenAI)
                         ↓
                   APScheduler (09:00 MSK)
```

**Слои:**
- **Handlers** — принимают сообщения, парсят ввод, показывают клавиатуры
- **Services** — бизнес-правила, валидация, координация
- **Repositories** — CRUD операции через SQLAlchemy
- **AI Clients** — обёртки над OpenAI API

Подробнее — в `ARCHITECTURE.md`.

## Разработка

### Тесты

```bash
pytest                # Все тесты
pytest --cov=src      # С покрытием
pytest -v             # Подробный вывод
```

### Линтер и типы

```bash
ruff check src/       # Проверка
ruff format src/      # Форматирование
mypy src/             # Проверка типов
```

### Добавить новый пакет

```bash
pip install <package>
# Затем добавить в pyproject.toml → dependencies
pip install -e ".[dev]"  # Обновить
```

## Roadmap

- [x] Этап 1: Foundation (pyproject, config, models, DB)
- [x] Этап 2: Repositories + Services + DTO
- [x] Этап 3: AI Integration (Vision + Text)
- [x] Этап 4: Telegram Handlers (все кнопки)
- [x] Этап 5: Scheduler (утренний отчёт 09:00 MSK)
- [x] Этап 6: Docker + CI
- [x] Этап 7: Полировка (lint, types, tests)

## Стек

- **Python 3.12+**
- **python-telegram-bot** — async Telegram framework
- **OpenAI GPT-4o-mini** — Vision API (фото еды) + Text API (рекомендации)
- **SQLAlchemy 2.0** — ORM
- **SQLite** — БД (для одного пользователя)
- **APScheduler** — ежедневный отчёт
- **pydantic-settings** — конфигурация с валидацией
- **tenacity** — retry с exponential backoff
- **pytest** — тесты (37 passed)
- **ruff** — линтер + форматирование
- **mypy** — проверка типов

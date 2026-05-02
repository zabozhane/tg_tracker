"""Конфигурация логирования.

Структурированное логирование через стандартный logging.
Формат включает: время, уровень, имя модуля, сообщение.

Почему не python-json-logger:
- Для одного пользователя читаемый текстовый формат удобнее
- JSON-логирование нужно при aggregation (ELK, Datadog) — это overkill для MVP
"""

import logging
import sys


def setup_logging(level: str = "INFO") -> None:
    """Настраивает корневой логгер для всего приложения.

    Args:
        level: Уровень логирования из настроек (DEBUG, INFO, WARNING, ...).
    """
    log_format = "%(asctime)s | %(levelname)-7s | %(name)s | %(message)s"
    date_format = "%Y-%m-%d %H:%M:%S"

    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format=log_format,
        datefmt=date_format,
        handlers=[
            logging.StreamHandler(sys.stdout),  # stdout — Docker собирает отсюда
        ],
    )

    # Снижаем шум от сторонних библиотек
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("apscheduler").setLevel(logging.WARNING)
    # telegram — DEBUG для отладки, WARNING для production
    logging.getLogger("telegram").setLevel(logging.DEBUG if level == "DEBUG" else logging.WARNING)

"""Валидаторы входных данных от пользователя.

Все функции бросают ValueError с понятным сообщением на русском —
handler ловит и показывает пользователю.
"""

import re
from datetime import datetime


def validate_time_input(text: str) -> datetime:
    """Парсит время из текста пользователя.

    Поддерживаемые форматы:
    - "23:30" (только время — сегодня)
    - "23:30 07:00" (лёг и встал)

    Args:
        text: Введённый пользователем текст.

    Returns:
        Распарсенный datetime (для одиночного времени).

    Raises:
        ValueError: Если формат неверный.
    """
    # Формат HH:MM
    match = re.match(r"^(\d{1,2}):(\d{2})$", text.strip())
    if not match:
        raise ValueError(
            "Введите время в формате ЧЧ:ММ, например: 23:30"
        )

    hour, minute = int(match.group(1)), int(match.group(2))
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        raise ValueError(
            "Неверное время. Часы: 0-23, минуты: 0-59"
        )

    return datetime.now().replace(
        hour=hour, minute=minute, second=0, microsecond=0
    )


def validate_sleep_input(text: str) -> tuple[datetime, datetime]:
    """Парсит время сна (лёг / встал).

    Форматы:
    - "23:30 07:00" — лёг вчера, встал сегодня
    - "23:30 07:00" с автоматическим определением дат

    Args:
        text: Введённый пользователем текст.

    Returns:
        Кортеж (bedtime, wake_time).

    Raises:
        ValueError: Если формат неверный.
    """
    parts = text.strip().split()
    if len(parts) != 2:
        raise ValueError(
            "Введите два времени: когда лёг и когда встал.\n"
            "Пример: 23:30 07:00"
        )

    bedtime = validate_time_input(parts[0])
    wake_time = validate_time_input(parts[1])

    # Если wake_time <= bedtime, значит встал на следующий день
    if wake_time <= bedtime:
        from datetime import timedelta
        wake_time = wake_time + timedelta(days=1)

    return bedtime, wake_time


def validate_positive_number(text: str, field_name: str) -> float:
    """Валидирует положительное число (длительность, вес и т.д.).

    Args:
        text: Введённый текст.
        field_name: Название поля для сообщения об ошибке.

    Returns:
        Распарсенное float.

    Raises:
        ValueError: Если не число или отрицательное.
    """
    try:
        value = float(text.strip())
    except ValueError:
        raise ValueError(f"Введите числовое значение для {field_name}")

    if value <= 0:
        raise ValueError(f"{field_name} должно быть больше 0")

    return value


def validate_duration_minutes(text: str) -> int:
    """Валидирует длительность активности в минутах.

    Args:
        text: Введённый текст.

    Returns:
        Длительность в минутах (int).

    Raises:
        ValueError: Если не число или вне диапазона.
    """
    minutes = int(validate_positive_number(text, "Длительность"))

    if minutes > 1440:  # 24 часа
        raise ValueError(
            "Длительность не может быть больше 24 часов (1440 минут)"
        )

    return int(minutes)

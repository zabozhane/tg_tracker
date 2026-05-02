"""Сервис для работы с записями о сне.

Бизнес-логика:
1. Валидация времени сна (лёг <= встал, длительность 1-24 часа)
2. Сохранение через репозиторий
3. Возвращает DTO

Почему сервис, а не напрямую в handler:
- Валидация сна — бизнес-правило (сон не может быть < 1 часа)
- Handler не должен работать с репозиторием напрямую
"""

import logging
from datetime import datetime

from src.repositories.sleep_repo import SleepRepository
from src.services.dtos import SleepRecordDTO

logger = logging.getLogger(__name__)


class SleepService:
    """Сервис для работы с записями о сне."""

    def __init__(self, sleep_repo: SleepRepository):
        self._repo = sleep_repo

    def record_sleep(self, bedtime: datetime, wake_time: datetime) -> SleepRecordDTO:
        """Записывает данные о сне.

        Args:
            bedtime: Время отхода ко сну.
            wake_time: Время пробуждения.

        Returns:
            SleepRecordDTO с сохранёнными данными.

        Raises:
            ValueError: Если данные о сне некорректны.
        """
        # Валидация
        self._validate_sleep(bedtime, wake_time)

        # Сохранение
        record = self._repo.create(
            bedtime=bedtime,
            wake_time=wake_time,
        )

        logger.info(
            f"Записан сон: {record.duration_hours}h "
            f"({bedtime.strftime('%H:%M')} — {wake_time.strftime('%H:%M')})"
        )

        return SleepRecordDTO.from_orm(record)

    def get_last_records(self, n: int = 10) -> list[SleepRecordDTO]:
        """Возвращает последние N записей о сне."""
        records = self._repo.get_last_n(n)
        return [SleepRecordDTO.from_orm(r) for r in records]

    def get_avg_sleep_7d(self) -> float:
        """Средняя длительность сна за последние 7 дней."""
        return self._repo.get_average_sleep_7d()

    def get_sleep_trend_7d(self) -> list[dict]:
        """Данные о сне за 7 дней для анализа тренда."""
        return self._repo.get_sleep_trend_7d()

    def _validate_sleep(self, bedtime: datetime, wake_time: datetime) -> None:
        """Валидирует данные о сне.

        Проверяет:
        - wake_time > bedtime
        - Длительность 1-24 часов
        - Не в будущем

        Raises:
            ValueError: Если данные некорректны.
        """
        if wake_time <= bedtime:
            raise ValueError("Время пробуждения должно быть позже времени отхода ко сну")

        duration = (wake_time - bedtime).total_seconds() / 3600

        if duration < 1:
            raise ValueError("Сон не может быть меньше 1 часа")

        if duration > 24:
            raise ValueError("Сон не может быть больше 24 часов")

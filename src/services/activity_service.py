"""Сервис для работы с записями об активности.

Бизнес-логика:
1. Валидация типа и длительности активности
2. Сохранение через репозиторий
3. Возвращает DTO
"""

import logging

from src.repositories.activity_repo import ActivityRepository
from src.services.dtos import ActivityRecordDTO

logger = logging.getLogger(__name__)


class ActivityService:
    """Сервис для работы с записями об активности."""

    # Разрешённые типы активности (можно расширить)
    VALID_TYPES = {
        "бег", "ходьба", "велосипед", "плавание", "силовая",
        "йога", "растяжка", "футбол", "баскетбол", "теннис",
        "танцы", "hiking", "gym", "другое",
    }

    def __init__(self, activity_repo: ActivityRepository):
        self._repo = activity_repo

    def record_activity(
        self, activity_type: str, duration_minutes: int
    ) -> ActivityRecordDTO:
        """Записывает данные об активности.

        Args:
            activity_type: Тип активности (например, "бег", "ходьба").
            duration_minutes: Длительность в минутах.

        Returns:
            ActivityRecordDTO с сохранёнными данными.

        Raises:
            ValueError: Если данные некорректны.
        """
        self._validate_activity(activity_type, duration_minutes)

        record = self._repo.create(
            activity_type=activity_type.lower().strip(),
            duration_minutes=duration_minutes,
        )

        logger.info(f"Записана активность: {record.activity_type}, {record.duration_minutes}мин")

        return ActivityRecordDTO.from_orm(record)

    def get_last_records(self, n: int = 10) -> list[ActivityRecordDTO]:
        """Возвращает последние N записей об активности."""
        records = self._repo.get_last_n(n)
        return [ActivityRecordDTO.from_orm(r) for r in records]

    def get_total_activity_7d(self) -> int:
        """Суммарная активность за последние 7 дней (минуты)."""
        return self._repo.get_total_activity_7d()

    def get_activity_trend_7d(self) -> list[dict]:
        """Данные об активности за 7 дней для анализа тренда."""
        return self._repo.get_activity_trend_7d()

    def _validate_activity(self, activity_type: str, duration_minutes: int) -> None:
        """Валидирует данные об активности.

        Raises:
            ValueError: Если данные некорректны.
        """
        if not activity_type or not activity_type.strip():
            raise ValueError("Укажите тип активности")

        if len(activity_type.strip()) > 50:
            raise ValueError("Тип активности слишком длинный (макс. 50 символов)")

        if duration_minutes <= 0:
            raise ValueError("Длительность должна быть больше 0")

        if duration_minutes > 1440:  # 24 часа
            raise ValueError("Длительность не может быть больше 24 часов (1440 минут)")

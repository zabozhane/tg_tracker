"""Репозиторий для записей об активности.

Специфичные методы:
- get_last_n — последние N записей
- get_total_activity_7d — суммарная активность за 7 дней
- get_activity_trend_7d — данные для анализа тренда
"""

from datetime import date, timedelta

from sqlalchemy import func

from src.models.health import ActivityRecord
from src.repositories.base import GenericRepository


class ActivityRepository(GenericRepository[ActivityRecord]):
    """Репозиторий для работы с записями об активности."""

    model_class = ActivityRecord

    def _get_order_column(self):
        return ActivityRecord.created_at

    def get_last_n(self, n: int = 10) -> list[ActivityRecord]:
        """Возвращает последние N записей об активности."""
        return (
            self._session.query(ActivityRecord)
            .order_by(ActivityRecord.created_at.desc())
            .limit(n)
            .all()
        )

    def get_total_activity_7d(self) -> int:
        """Суммарная активность за последние 7 дней (в минутах).

        Returns:
            Количество минут, или 0 если нет данных.
        """
        cutoff = date.today() - timedelta(days=7)

        result = (
            self._session.query(func.sum(ActivityRecord.duration_minutes))
            .filter(ActivityRecord.created_at >= cutoff)
            .scalar()
        )

        return int(result or 0)

    def get_activity_trend_7d(self) -> list[dict]:
        """Возвращает данные об активности за 7 дней для анализа тренда.

        Returns:
            Список [{"date": date, "minutes": int, "type": str}, ...]
        """
        cutoff = date.today() - timedelta(days=7)

        records = (
            self._session.query(ActivityRecord)
            .filter(ActivityRecord.created_at >= cutoff)
            .order_by(ActivityRecord.created_at)
            .all()
        )

        return [
            {
                "date": r.activity_date,
                "minutes": r.duration_minutes,
                "type": r.activity_type,
            }
            for r in records
        ]

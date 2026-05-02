"""Репозиторий для записей о сне.

Специфичные методы:
- get_last_n — последние N записей
- get_average_sleep_7d — средняя длительность сна за 7 дней
"""

from datetime import date, timedelta

from sqlalchemy import func

from src.models.health import SleepRecord
from src.repositories.base import GenericRepository


class SleepRepository(GenericRepository[SleepRecord]):
    """Репозиторий для работы с записями о сне."""

    model_class = SleepRecord

    def _get_order_column(self):
        return SleepRecord.wake_time

    def get_last_n(self, n: int = 10) -> list[SleepRecord]:
        """Возвращает последние N записей о сне."""
        return (
            self._session.query(SleepRecord)
            .order_by(SleepRecord.wake_time.desc())
            .limit(n)
            .all()
        )

    def get_average_sleep_7d(self) -> float:
        """Средняя длительность сна за последние 7 дней (в часах).

        Вычисляет длительность как (wake_time - bedtime) в SQL.

        Returns:
            Средняя длительность в часах, или 0.0 если нет данных.
        """
        cutoff = date.today() - timedelta(days=7)

        # Вычисляем duration_hours в SQL:
        # (strftime('%s', wake_time) - strftime('%s', bedtime)) / 3600
        duration_expr = (
            func.strftime("%s", SleepRecord.wake_time)
            - func.strftime("%s", SleepRecord.bedtime)
        ) / 3600.0

        result = (
            self._session.query(func.avg(duration_expr))
            .filter(SleepRecord.wake_time >= cutoff)
            .scalar()
        )

        return round(result or 0, 2)

    def get_sleep_trend_7d(self) -> list[dict]:
        """Возвращает данные о сне за последние 7 дней для анализа тренда.

        Returns:
            Список [{"date": date, "hours": float}, ...]
        """
        cutoff = date.today() - timedelta(days=7)

        records = (
            self._session.query(SleepRecord)
            .filter(SleepRecord.wake_time >= cutoff)
            .order_by(SleepRecord.wake_time)
            .all()
        )

        return [
            {"date": r.sleep_date, "hours": r.duration_hours}
            for r in records
        ]

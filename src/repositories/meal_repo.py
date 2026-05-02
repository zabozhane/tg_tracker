"""Репозиторий для записей о приёмах пищи.

Добавляет специфичные запросы поверх GenericRepository:
- get_last_n — последние N записей
- get_average_nutrition_7d — средний белок/калории за 7 дней
"""

from collections.abc import Sequence
from datetime import UTC, datetime, timedelta

from sqlalchemy import func

from src.models.health import Meal
from src.repositories.base import GenericRepository


class MealRepository(GenericRepository[Meal]):
    """Репозиторий для работы с записями о приёмах пищи."""

    model_class = Meal

    def _get_order_column(self):
        return Meal.created_at

    def get_last_n(self, n: int = 10) -> Sequence[Meal]:
        """Возвращает последние N записей о приёмах пищи."""
        return (
            self._session.query(Meal)
            .order_by(Meal.created_at.desc())
            .limit(n)
            .all()
        )

    def get_average_nutrition_7d(self) -> dict[str, float]:
        """Рассчитывает средние значения nutrition за последние 7 дней.

        Returns:
            {"avg_protein_g": float, "avg_calories": float, "meal_count": int}
        """
        cutoff = datetime.now(UTC) - timedelta(days=7)

        result = (
            self._session.query(
                func.avg(Meal.protein_g).label("avg_protein"),
                func.avg(Meal.calories).label("avg_calories"),
                func.count(Meal.id).label("count"),
            )
            .filter(Meal.created_at >= cutoff)
            .one()
        )

        return {
            "avg_protein_g": round(result.avg_protein or 0, 1),
            "avg_calories": round(result.avg_calories or 0, 1),
            "meal_count": result.count,
        }

    def get_total_protein_7d(self) -> float:
        """Суммарный белок за последние 7 дней."""
        cutoff = datetime.now(UTC) - timedelta(days=7)

        result = (
            self._session.query(func.sum(Meal.protein_g))
            .filter(Meal.created_at >= cutoff)
            .scalar()
        )

        return round(result or 0, 1)

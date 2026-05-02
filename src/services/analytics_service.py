"""Сервис аналитики — агрегация данных за 7 дней для генерации отчётов.

Собирает все метрики в один JSON для передачи в OpenAI text model:
- avg_sleep_7d
- avg_protein_7d
- total_activity_7d
- sleep_trend
- protein_trend
- activity_trend
"""

import logging

from src.services.activity_service import ActivityService
from src.services.meal_service import MealService
from src.services.sleep_service import SleepService

logger = logging.getLogger(__name__)


class AnalyticsService:
    """Сервис для агрегации данных за 7 дней."""

    def __init__(
        self,
        meal_service: MealService,
        sleep_service: SleepService,
        activity_service: ActivityService,
    ):
        self._meal = meal_service
        self._sleep = sleep_service
        self._activity = activity_service

    def get_7day_summary(self) -> dict:
        """Собирает все метрики за последние 7 дней.

        Returns:
            Dict с агрегированными данными для генерации рекомендаций.
        """
        # Основные метрики
        avg_sleep = self._sleep.get_avg_sleep_7d()
        avg_protein = self._meal.get_avg_protein_7d()
        total_activity = self._activity.get_total_activity_7d()
        total_protein = self._meal.get_total_protein_7d()

        # Тренды (сырые данные для анализа)
        sleep_trend = self._sleep.get_sleep_trend_7d()
        protein_trend = self._meal.get_total_protein_7d()  # можно расширить
        activity_trend = self._activity.get_activity_trend_7d()

        return {
            "avg_sleep_7d": f"{avg_sleep} часов",
            "avg_protein_per_meal": f"{avg_protein}г",
            "total_protein_7d": f"{total_protein}г",
            "total_activity_7d": f"{total_activity} минут",
            "sleep_trend": sleep_trend,
            "protein_trend_7d": protein_trend,
            "activity_trend": activity_trend,
            "recommendation_context": self._build_context(
                avg_sleep, avg_protein, total_activity
            ),
        }

    def _build_context(
        self, avg_sleep: float, avg_protein: float, total_activity: int
    ) -> str:
        """Формирует текстовый контекст для OpenAI.

        Помогает AI понять, что хорошо, а что требует внимания.
        """
        points = []

        # Сон
        if avg_sleep < 7:
            points.append(f"Сон в среднем {avg_sleep:.1f}ч — это недостаточно")
        elif avg_sleep > 9:
            points.append(f"Сон в среднем {avg_sleep:.1f}ч — возможно, избыточно")
        else:
            points.append(f"Сон в норме: {avg_sleep:.1f}ч")

        # Белок
        if avg_protein < 20:
            points.append(f"Средний белок за приём пищи: {avg_protein:.1f}г — маловато")
        elif avg_protein > 50:
            points.append(f"Средний белок за приём пищи: {avg_protein:.1f}г — хороший уровень")
        else:
            points.append(f"Белок за приём пищи: {avg_protein:.1f}г")

        # Активность
        if total_activity < 60:
            points.append(f"Активность за неделю: {total_activity}мин — мало")
        elif total_activity < 150:
            points.append(f"Активность за неделю: {total_activity}мин — средне")
        else:
            points.append(f"Активность за неделю: {total_activity}мин — отлично")

        return ". ".join(points)

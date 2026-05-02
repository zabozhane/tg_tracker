"""Сервис для генерации рекомендаций через OpenAI text model.

Использует агрегированные данные из AnalyticsService
и формирует персонализированные рекомендации (5-6 строк).
"""

import logging

from tenacity import retry, stop_after_attempt, wait_exponential

from src.ai.text_client import TextClient
from src.services.analytics_service import AnalyticsService

logger = logging.getLogger(__name__)


class ReportService:
    """Сервис для генерации ежедневных рекомендаций."""

    def __init__(self, analytics: AnalyticsService, text_client: TextClient):
        self._analytics = analytics
        self._text = text_client

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True,
    )
    async def generate_daily_report(self) -> str:
        """Генерирует утренний отчёт с рекомендациями.

        Returns:
            Текст рекомендаций (5-6 строк) на русском языке.

        Raises:
            ReportGenerationError: Если не удалось сгенерировать отчёт.
        """
        # 1. Собираем данные за 7 дней
        summary = self._analytics.get_7day_summary()
        logger.info(f"Данные для отчёта собраны: {summary['avg_sleep_7d']}, "
                     f"{summary['avg_protein_per_meal']}")

        # 2. Формируем промпт
        prompt = self._build_prompt(summary)

        # 3. Вызываем OpenAI
        try:
            response = await self._text.generate_recommendations(prompt)
        except Exception as e:
            logger.error(f"Ошибка генерации рекомендаций: {e}")
            raise ReportGenerationError("Не удалось получить рекомендации") from e

        # 4. Валидируем ответ
        if not response or len(response.strip()) < 10:
            raise ReportGenerationError("AI вернул пустой ответ")

        logger.info("Рекомендации успешно сгенерированы")
        return response.strip()

    def _build_prompt(self, summary: dict) -> str:
        """Формирует промпт для OpenAI.

        Передаёт агрегированные данные в структурированном формате.
        """
        return (
            "Ты — персональный health assistant. "
            "Проанализируй данные пользователя за последние 7 дней "
            "и дай 5-6 конкретных рекомендаций на русском языке.\n\n"
            "Данные:\n"
            f"Средний сон: {summary['avg_sleep_7d']}\n"
            f"Средний белок за приём: {summary['avg_protein_per_meal']}\n"
            f"Суммарный белок за неделю: {summary['total_protein_7d']}\n"
            f"Суммарная активность за неделю: {summary['total_activity_7d']}\n\n"
            f"Контекст: {summary['recommendation_context']}\n\n"
            "Формат ответа:\n"
            "- Каждый пункт с новой строки\n"
            "- Начинай с эмодзи\n"
            "- Будь конкретным (не 'пей больше воды', а 'выпивай 2 литра воды в день')\n"
            "- Максимум 6 пунктов\n"
            "- На русском языке"
        )


class ReportGenerationError(Exception):
    """Ошибка генерации отчёта."""

    pass

"""OpenAI text model клиент для генерации рекомендаций.

Использует GPT-4o-mini для анализа данных здоровья
и генерации персонализированных рекомендаций.
"""

import logging

from openai import AsyncOpenAI
from tenacity import retry, stop_after_attempt, wait_exponential

from src.config.settings import settings

logger = logging.getLogger(__name__)


class TextClient:
    """Клиент для генерации рекомендаций через OpenAI Chat API."""

    def __init__(self) -> None:
        self._client = AsyncOpenAI(api_key=settings.openai_api_key)

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True,
    )
    async def generate_recommendations(self, prompt: str) -> str:
        """Генерирует рекомендации на основе промпта.

        Args:
            prompt: Промпт с данными о здоровье пользователя.

        Returns:
            Текст рекомендаций.

        Raises:
            TextGenerationError: Если API вернул ошибку.
        """
        try:
            response = await self._client.chat.completions.create(
                model=settings.openai_text_model,
                messages=[
                    {"role": "system", "content": "Ты — персональный health assistant."},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.7,
                max_tokens=500,
            )

            content = response.choices[0].message.content
            if not content:
                raise TextGenerationError("OpenAI вернул пустой ответ")

            return content

        except Exception as e:
            logger.error(f"OpenAI API error: {e}")
            raise TextGenerationError(f"Ошибка генерации: {e}") from e


class TextGenerationError(Exception):
    """Ошибка генерации текста."""

    pass

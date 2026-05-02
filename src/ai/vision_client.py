"""OpenAI Vision API клиент для анализа фото еды.

Поток работы:
1. Загружает фото из Telegram по file_id (через Bot API)
2. Кодирует в base64
3. Отправляет в OpenAI Chat API с vision model
4. Парсит JSON-ответ с nutrition данными

Почему не используем python-telegram-bot для загрузки:
- VisionClient — чистый сервисный слой, не должен зависеть от telegram библиотеки
- Загрузка через httpx — async, не блокирует event loop
- Можно использовать без telegram (например, из web API)
"""

import base64
import json
import logging

import httpx
from openai import AsyncOpenAI
from tenacity import retry, stop_after_attempt, wait_exponential

from src.config.settings import settings

logger = logging.getLogger(__name__)

# Системный промпт для анализа еды — определяет формат ответа AI
VISION_SYSTEM_PROMPT = (
    "Ты — диетолог и нутрициолог. Проанализируй фотографию еды и верни JSON "
    "с nutritional данными.\n\n"
    "Формат ответа — ТОЛЬКО JSON без markdown и дополнительных комментариев:\n"
    "{\n"
    '  "dish_name": "название блюда на русском",\n'
    '  "estimated_weight_g": число (примерный вес в граммах),\n'
    '  "calories": число (калории),\n'
    '  "protein_g": число (белки в граммах),\n'
    '  "fat_g": число (жиры в граммах),\n'
    '  "carbs_g": число (углеводы в граммах),\n'
    '  "fiber_g": число (клетчатка в граммах, может быть 0)\n'
    "}\n\n"
    "Если на фото не еда — верни JSON с dish_name='Не еда' и нулевыми значениями."
)


class VisionClient:
    """Клиент для анализа фото еды через OpenAI Vision API."""

    def __init__(self, telegram_bot_token: str | None = None) -> None:
        self._client = AsyncOpenAI(api_key=settings.openai_api_key)
        self._bot_token = telegram_bot_token or settings.telegram_bot_token

    async def analyze_photo(self, photo_file_id: str) -> dict:
        """Анализирует фото еды и возвращает nutrition данные.

        Args:
            photo_file_id: Telegram file_id фотографии.

        Returns:
            Dict с полями: dish_name, estimated_weight_g, calories,
            protein_g, fat_g, carbs_g, fiber_g

        Raises:
            VisionAnalysisError: Если API вернул ошибку или некорректный JSON.
        """
        # 1. Загружаем фото из Telegram
        photo_bytes = await self._download_photo(photo_file_id)
        logger.info(f"Фото загружено: {len(photo_bytes)} байт")

        # 2. Кодируем в base64
        encoded = base64.b64encode(photo_bytes).decode("utf-8")

        # 3. Вызываем OpenAI Vision API
        response = await self._analyze_with_openai(encoded)

        return response

    async def _download_photo(self, file_id: str) -> bytes:
        """Загружает фото из Telegram Bot API.

        Args:
            file_id: Telegram file_id.

        Returns:
            Bytes фотографии.

        Raises:
            VisionAnalysisError: Если не удалось загрузить.
        """
        # Получаем file_path
        file_info_url = (
            f"https://api.telegram.org/bot{self._bot_token}/getFile?file_id={file_id}"
        )

        async with httpx.AsyncClient() as client:
            resp = await client.get(file_info_url, timeout=10)
            resp.raise_for_status()

            data = resp.json()
            if not data.get("ok"):
                raise VisionAnalysisError(
                    f"Telegram API error: {data.get('description')}"
                )

            file_path = data["result"]["file_path"]

            # Скачиваем файл
            download_url = f"https://api.telegram.org/file/bot{self._bot_token}/{file_path}"
            download_resp = await client.get(download_url, timeout=30)
            download_resp.raise_for_status()

            return download_resp.content

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True,
    )
    async def _analyze_with_openai(self, base64_image: str) -> dict:
        """Отправляет фото в OpenAI Vision API и парсит JSON ответ.

        Args:
            base64_image: Base64-encoded изображение.

        Returns:
            Dict с nutrition данными.

        Raises:
            VisionAnalysisError: Если ответ не валидный JSON или поля отсутствуют.
        """
        response = await self._client.chat.completions.create(
            model=settings.openai_vision_model,
            messages=[
                {"role": "system", "content": VISION_SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{base64_image}"
                            },
                        },
                        {"type": "text", "text": "Определи блюдо и nutritional данные."},
                    ],
                },
            ],
            max_tokens=300,
            temperature=0.3,  # Низкая температура для консистентного JSON
        )

        raw_text = response.choices[0].message.content
        if not raw_text:
            raise VisionAnalysisError("OpenAI вернул пустой ответ")

        logger.debug(f"OpenAI Vision raw response: {raw_text[:200]}")

        # Парсим JSON (может быть обёрнут в markdown ```json ... ```)
        parsed = self._parse_json_response(raw_text)

        # Валидируем обязательные поля
        self._validate_response(parsed)

        return parsed

    def _parse_json_response(self, text: str) -> dict:
        """Парсит JSON из ответа OpenAI.

        OpenAI может вернуть:
        - Чистый JSON: {"dish_name": "..."}
        - Markdown: ```json\n{...}\n```
        - JSON с текстом до/после

        Args:
            text: Сырой ответ от OpenAI.

        Returns:
            Распарсенный dict.

        Raises:
            VisionAnalysisError: Если не удалось распарсить JSON.
        """
        # Пробуем прямой парсинг
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass

        # Ищем JSON в markdown блоке
        import re

        json_match = re.search(r"```(?:json)?\s*\n?(.*?)\n?\s*```", text, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group(1))
            except json.JSONDecodeError:
                pass

        # Ищем первый { и последний } — но проверяем что это валидный JSON
        # Находим все позиции открывающих скобок
        brace_positions = [i for i, c in enumerate(text) if c == "{"]

        for start in brace_positions:
            end = text.rfind("}")
            if start != -1 and end != -1 and end > start:
                try:
                    return json.loads(text[start : end + 1])
                except json.JSONDecodeError:
                    continue

        raise VisionAnalysisError(
            f"Не удалось распарсить JSON из ответа AI: {text[:100]}"
        )

    def _validate_response(self, data: dict) -> None:
        """Валидирует обязательные поля в ответе Vision API.

        Args:
            data: Распарсенный JSON.

        Raises:
            VisionAnalysisError: Если поля отсутствуют.
        """
        required = ["dish_name", "calories", "protein_g", "fat_g", "carbs_g"]

        missing = [f for f in required if f not in data]
        if missing:
            raise VisionAnalysisError(
                f"AI не вернул обязательные поля: {', '.join(missing)}"
            )


class VisionAnalysisError(Exception):
    """Ошибка анализа фото через Vision API."""

    pass

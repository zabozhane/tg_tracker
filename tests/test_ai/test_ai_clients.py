"""Тесты AI клиентов с моками OpenAI API.

Не вызываем реальное API — экономим токены и ускоряем тесты.
"""

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.ai.text_client import TextClient, TextGenerationError
from src.ai.vision_client import VisionAnalysisError, VisionClient


class TestVisionClient:
    """Тесты VisionClient."""

    @pytest.fixture
    def vision_client(self):
        """Создаёт VisionClient с моком telegram токена."""
        with patch("src.config.settings.settings") as mock_settings:
            mock_settings.openai_api_key = "sk-test-123"
            mock_settings.telegram_bot_token = "test:bot123"
            mock_settings.openai_vision_model = "gpt-4o-mini"
            yield VisionClient()

    @pytest.mark.asyncio
    async def test_parse_json_direct(self, vision_client):
        """Парсинг чистого JSON."""
        data = vision_client._parse_json_response(
            '{"dish_name": "Салат", "calories": 200, "protein_g": 10, "fat_g": 5, "carbs_g": 20}'
        )
        assert data["dish_name"] == "Салат"
        assert data["calories"] == 200

    @pytest.mark.asyncio
    async def test_parse_json_markdown(self, vision_client):
        """Парсинг JSON в markdown блоке."""
        data = vision_client._parse_json_response(
            'Вот результат:\n```json\n'
            '{"dish_name": "Суп", "calories": 150, "protein_g": 8, "fat_g": 3, "carbs_g": 25}\n'
            "```\nПриятного аппетита!"
        )
        assert data["dish_name"] == "Суп"

    @pytest.mark.asyncio
    async def test_parse_json_with_braces_in_text(self, vision_client):
        """Парсинг JSON когда есть фигурные скобки в тексте."""
        data = vision_client._parse_json_response(
            'Анализ показывает {много данных}:\n'
            '{"dish_name": "Паста", "calories": 400, "protein_g": 15, "fat_g": 10, "carbs_g": 60}'
        )
        assert data["dish_name"] == "Паста"

    @pytest.mark.asyncio
    async def test_parse_invalid_json_raises_error(self, vision_client):
        """Невалидный JSON бросает ошибку."""
        with pytest.raises(VisionAnalysisError, match="Не удалось распарсить"):
            vision_client._parse_json_response("это точно не json")

    @pytest.mark.asyncio
    async def test_validate_response_missing_fields(self, vision_client):
        """Валидация ловит отсутствие обязательных полей."""
        with pytest.raises(VisionAnalysisError, match="calories"):
            vision_client._validate_response({"dish_name": "Тест"})

    @pytest.mark.asyncio
    async def test_validate_response_valid(self, vision_client):
        """Валидация проходит для полного ответа."""
        data = {
            "dish_name": "Тест",
            "calories": 100,
            "protein_g": 10,
            "fat_g": 5,
            "carbs_g": 10,
        }
        # Не должно бросать
        vision_client._validate_response(data)

    @pytest.mark.asyncio
    async def test_analyze_with_openai_success(self, vision_client):
        """Успешный анализ через OpenAI."""
        mock_completion = MagicMock()
        mock_completion.choices[0].message.content = json.dumps({
            "dish_name": "Курица",
            "calories": 250,
            "protein_g": 35,
            "fat_g": 8,
            "carbs_g": 0,
            "fiber_g": 0,
        })

        with patch.object(
            vision_client._client.chat.completions,
            "create",
            new_callable=AsyncMock,
            return_value=mock_completion,
        ):
            result = await vision_client._analyze_with_openai("base64fake")

        assert result["dish_name"] == "Курица"
        assert result["calories"] == 250


class TestTextClient:
    """Тесты TextClient."""

    @pytest.fixture
    def text_client(self):
        """Создаёт TextClient с моком API ключа."""
        with patch("src.config.settings.settings") as mock_settings:
            mock_settings.openai_api_key = "sk-test-123"
            mock_settings.openai_text_model = "gpt-4o-mini"
            yield TextClient()

    @pytest.mark.asyncio
    async def test_generate_recommendations_success(self, text_client):
        """Успешная генерация рекомендаций."""
        mock_completion = MagicMock()
        mock_completion.choices[0].message.content = "🍽 Ешьте больше белка\n😴 Спите 8 часов"

        with patch.object(
            text_client._client.chat.completions,
            "create",
            new_callable=AsyncMock,
            return_value=mock_completion,
        ):
            result = await text_client.generate_recommendations("test prompt")

        assert "Ешьте больше белка" in result

    @pytest.mark.asyncio
    async def test_generate_recommendations_empty_response(self, text_client):
        """Пустой ответ от AI."""
        mock_completion = MagicMock()
        mock_completion.choices[0].message.content = None

        with patch.object(
            text_client._client.chat.completions,
            "create",
            new_callable=AsyncMock,
            return_value=mock_completion,
        ):
            with pytest.raises(TextGenerationError):
                await text_client.generate_recommendations("test prompt")

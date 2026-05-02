"""Тесты MealService с моком Vision API."""

import pytest

from src.services.dtos import MealDTO
from src.services.meal_service import MealAnalysisError, MealService


class MockVisionClient:
    """Mock VisionClient для тестов."""

    def __init__(self, response: dict):
        self._response = response

    async def analyze_photo(self, photo_file_id: str) -> dict:
        return self._response


class TestMealServiceAnalyzeAndSave:
    """Тесты анализа и сохранения еды."""

    @pytest.mark.asyncio
    async def test_analyze_and_save_valid(self, meal_repo):
        mock_vision = MockVisionClient({
            "dish_name": "Куриная грудка",
            "estimated_weight_g": 200,
            "calories": 330,
            "protein_g": 50,
            "fat_g": 7,
            "carbs_g": 0,
            "fiber_g": 0,
        })

        service = MealService(meal_repo, mock_vision)
        result = await service.analyze_and_save("fake_file_id")

        assert isinstance(result, MealDTO)
        assert result.dish_name == "Куриная грудка"
        assert result.calories == 330.0
        assert result.protein_g == 50.0

    @pytest.mark.asyncio
    async def test_missing_dish_name(self, meal_repo):
        mock_vision = MockVisionClient({
            "calories": 330,
            "protein_g": 50,
            "fat_g": 7,
            "carbs_g": 0,
        })

        service = MealService(meal_repo, mock_vision)

        with pytest.raises(MealAnalysisError, match="dish_name"):
            await service.analyze_and_save("fake_file_id")

    @pytest.mark.asyncio
    async def test_unrealistic_calories(self, meal_repo):
        mock_vision = MockVisionClient({
            "dish_name": "Тест",
            "estimated_weight_g": 100,
            "calories": 10000,
            "protein_g": 50,
            "fat_g": 7,
            "carbs_g": 0,
        })

        service = MealService(meal_repo, mock_vision)

        with pytest.raises(MealAnalysisError, match="Калории"):
            await service.analyze_and_save("fake_file_id")

    @pytest.mark.asyncio
    async def test_negative_protein(self, meal_repo):
        mock_vision = MockVisionClient({
            "dish_name": "Тест",
            "estimated_weight_g": 100,
            "calories": 330,
            "protein_g": -5,
            "fat_g": 7,
            "carbs_g": 0,
        })

        service = MealService(meal_repo, mock_vision)

        with pytest.raises(MealAnalysisError, match="Белок"):
            await service.analyze_and_save("fake_file_id")


class TestMealServiceGetLastMeals:
    """Тесты получения последних приёмов пищи."""

    def test_get_last_meals(self, meal_repo):
        from src.services.meal_service import MealService

        meal_repo.create(dish_name="A", weight_g=100, calories=100, protein_g=10, fat_g=5, carbs_g=10)
        meal_repo.create(dish_name="B", weight_g=100, calories=100, protein_g=10, fat_g=5, carbs_g=10)

        service = MealService(meal_repo, None)
        meals = service.get_last_meals(n=1)

        assert len(meals) == 1
        assert meals[0].dish_name == "B"

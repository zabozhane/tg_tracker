"""Сервис для работы с приёмами пищи.

Бизнес-логика:
1. Получает фото → вызывает Vision API
2. Валидирует ответ AI (проверяет диапазоны)
3. Сохраняет через репозиторий
4. Возвращает DTO (не ORM объект!)

Почему сервис, а не напрямую в handler:
- Handler не должен знать про AI API
- Валидация nutrition данных — бизнес-правило
- Легко заменить Vision API без изменения handlers
- Легко тестировать с mock AI
"""

import logging

from src.ai.vision_client import VisionClient
from src.repositories.meal_repo import MealRepository
from src.services.dtos import MealDTO

logger = logging.getLogger(__name__)


class MealService:
    """Сервис для анализа и сохранения приёмов пищи."""

    def __init__(self, meal_repo: MealRepository, vision_client: VisionClient):
        self._repo = meal_repo
        self._vision = vision_client

    async def analyze_and_save(self, photo_file_id: str) -> MealDTO:
        """Анализирует фото еды через Vision API и сохраняет результат.

        Args:
            photo_file_id: Telegram file_id фотографии.

        Returns:
            MealDTO с распознанными nutrition данными.

        Raises:
            MealAnalysisError: Если AI вернул некорректные данные.
        """
        # 1. Вызываем AI для анализа фото
        nutrition_data = await self._vision.analyze_photo(photo_file_id)
        logger.info(f"AI анализ фото: {nutrition_data.get('dish_name', 'unknown')}")

        # 2. Валидируем данные от AI
        validated = self._validate_nutrition(nutrition_data)

        # 3. Сохраняем в БД
        meal = self._repo.create(**validated)

        logger.info(f"Сохранён приём пищи: {meal.dish_name}, {meal.calories} ккал")

        # 4. Возвращаем DTO (не ORM объект)
        return MealDTO.from_orm(meal)

    def get_last_meals(self, n: int = 10) -> list[MealDTO]:
        """Возвращает последние N приёмов пищи."""
        meals = self._repo.get_last_n(n)
        return [MealDTO.from_orm(m) for m in meals]

    def _validate_nutrition(self, data: dict) -> dict:
        """Валидирует nutrition данные от AI.

        Проверяет:
        - Наличие обязательных полей
        - Реалистичные диапазоны (калории 10-5000, белок 0-500г)
        - Конвертирует в правильные типы

        Args:
            data: Сырые данные от Vision API.

        Returns:
            Валидированный dict для сохранения.

        Raises:
            MealAnalysisError: Если данные некорректны.
        """
        required_fields = ["dish_name", "calories", "protein_g", "fat_g", "carbs_g"]

        for field in required_fields:
            if field not in data:
                raise MealAnalysisError(f"AI не вернул поле: {field}")

        # Валидация диапазонов
        calories = float(data["calories"])
        if not (10 <= calories <= 5000):
            raise MealAnalysisError(
                f"Калории {calories} вне реалистичного диапазона (10-5000)"
            )

        protein_g = float(data["protein_g"])
        if not (0 <= protein_g <= 500):
            raise MealAnalysisError(
                f"Белок {protein_g}г вне реалистичного диапазона (0-500)"
            )

        fat_g = float(data.get("fat_g", 0))
        if not (0 <= fat_g <= 500):
            raise MealAnalysisError(
                f"Жиры {fat_g}г вне реалистичного диапазона (0-500)"
            )

        carbs_g = float(data.get("carbs_g", 0))
        if not (0 <= carbs_g <= 1000):
            raise MealAnalysisError(
                f"Углеводы {carbs_g}г вне реалистичного диапазона (0-1000)"
            )

        return {
            "dish_name": str(data["dish_name"]).strip(),
            "weight_g": float(data.get("estimated_weight_g", 0)),
            "calories": round(calories, 1),
            "protein_g": round(protein_g, 1),
            "fat_g": round(fat_g, 1),
            "carbs_g": round(carbs_g, 1),
            "fiber_g": round(float(data.get("fiber_g", 0)), 1),
        }

    def get_avg_protein_7d(self) -> float:
        """Средний белок за последние 7 дней."""
        return self._repo.get_average_nutrition_7d()["avg_protein_g"]

    def get_total_protein_7d(self) -> float:
        """Суммарный белок за последние 7 дней."""
        return self._repo.get_total_protein_7d()


class MealAnalysisError(Exception):
    """Ошибка анализа фото еды."""

    pass

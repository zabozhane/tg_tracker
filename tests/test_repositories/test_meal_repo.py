"""Тесты MealRepository.

Проверяем:
- CRUD операции
- Агрегации за 7 дней
- Сортировка по дате
"""

from datetime import datetime, timedelta

from src.models.health import Meal


class TestMealRepositoryCreate:
    """Тесты создания записей."""

    def test_create_meal(self, meal_repo):
        meal = meal_repo.create(
            dish_name="Куриная грудка",
            weight_g=200.0,
            calories=330.0,
            protein_g=50.0,
            fat_g=7.0,
            carbs_g=0.0,
            fiber_g=0.0,
        )

        assert meal.id is not None
        assert meal.dish_name == "Куриная грудка"
        assert meal.calories == 330.0
        assert meal.protein_g == 50.0

    def test_create_meal_auto_timestamp(self, meal_repo):
        meal = meal_repo.create(
            dish_name="Тест",
            weight_g=100.0,
            calories=100.0,
            protein_g=10.0,
            fat_g=5.0,
            carbs_g=10.0,
        )

        assert meal.created_at is not None
        assert isinstance(meal.created_at, datetime)


class TestMealRepositoryQueries:
    """Тесты запросов."""

    def test_get_last_n_returns_ordered(self, meal_repo):
        # Создаём записи в обратном порядке
        meal_repo.create(dish_name="Первая", weight_g=100, calories=100, protein_g=10, fat_g=5, carbs_g=10)
        meal_repo.create(dish_name="Вторая", weight_g=100, calories=100, protein_g=10, fat_g=5, carbs_g=10)
        meal_repo.create(dish_name="Третья", weight_g=100, calories=100, protein_g=10, fat_g=5, carbs_g=10)

        last = meal_repo.get_last_n(2)

        assert len(last) == 2
        assert last[0].dish_name == "Третья"
        assert last[1].dish_name == "Вторая"

    def test_get_all_with_limit(self, meal_repo):
        for i in range(5):
            meal_repo.create(dish_name=f"Meal {i}", weight_g=100, calories=100, protein_g=10, fat_g=5, carbs_g=10)

        all_meals = meal_repo.get_all(limit=3)

        assert len(all_meals) == 3

    def test_count(self, meal_repo):
        meal_repo.create(dish_name="A", weight_g=100, calories=100, protein_g=10, fat_g=5, carbs_g=10)
        meal_repo.create(dish_name="B", weight_g=100, calories=100, protein_g=10, fat_g=5, carbs_g=10)

        assert meal_repo.count() == 2


class TestMealRepositoryAggregation:
    """Тесты агрегаций за 7 дней."""

    def test_average_nutrition_7d(self, meal_repo):
        meal_repo.create(dish_name="A", weight_g=100, calories=200, protein_g=30, fat_g=10, carbs_g=20)
        meal_repo.create(dish_name="B", weight_g=100, calories=300, protein_g=40, fat_g=15, carbs_g=30)

        result = meal_repo.get_average_nutrition_7d()

        assert result["avg_protein_g"] == 35.0
        assert result["avg_calories"] == 250.0
        assert result["meal_count"] == 2

    def test_average_nutrition_7d_empty(self, meal_repo):
        result = meal_repo.get_average_nutrition_7d()

        assert result["avg_protein_g"] == 0
        assert result["avg_calories"] == 0
        assert result["meal_count"] == 0

    def test_total_protein_7d(self, meal_repo):
        meal_repo.create(dish_name="A", weight_g=100, calories=200, protein_g=25, fat_g=10, carbs_g=20)
        meal_repo.create(dish_name="B", weight_g=100, calories=200, protein_g=35, fat_g=10, carbs_g=20)

        total = meal_repo.get_total_protein_7d()

        assert total == 60.0

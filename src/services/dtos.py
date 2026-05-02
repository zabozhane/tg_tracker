"""DTO (Data Transfer Objects) — чистые структуры данных между слоями.

Зачем DTO, а не ORM модели:
- Сервисы не возвращают SQLAlchemy объекты наружу — это leaking абстракции
- DTO — чистые dataclasses, не привязаны к ORM
- Можно менять ORM модель без изменения handlers
- Легче сериализовать в JSON (для тестов, логов)
"""

from dataclasses import dataclass
from datetime import date, datetime


@dataclass
class MealDTO:
    """Данные о приёме пищи."""

    id: int
    created_at: datetime
    dish_name: str
    weight_g: float
    calories: float
    protein_g: float
    fat_g: float
    carbs_g: float
    fiber_g: float = 0.0

    @classmethod
    def from_orm(cls, meal) -> "MealDTO":
        """Создаёт DTO из ORM модели."""
        return cls(
            id=meal.id,
            created_at=meal.created_at,
            dish_name=meal.dish_name,
            weight_g=meal.weight_g,
            calories=meal.calories,
            protein_g=meal.protein_g,
            fat_g=meal.fat_g,
            carbs_g=meal.carbs_g,
            fiber_g=meal.fiber_g,
        )


@dataclass
class SleepRecordDTO:
    """Данные о сне."""

    id: int
    bedtime: datetime
    wake_time: datetime
    duration_hours: float
    sleep_date: date

    @classmethod
    def from_orm(cls, record) -> "SleepRecordDTO":
        return cls(
            id=record.id,
            bedtime=record.bedtime,
            wake_time=record.wake_time,
            duration_hours=record.duration_hours,
            sleep_date=record.sleep_date,
        )


@dataclass
class ActivityRecordDTO:
    """Данные об активности."""

    id: int
    created_at: datetime
    activity_type: str
    duration_minutes: int
    activity_date: date

    @classmethod
    def from_orm(cls, record) -> "ActivityRecordDTO":
        return cls(
            id=record.id,
            created_at=record.created_at,
            activity_type=record.activity_type,
            duration_minutes=record.duration_minutes,
            activity_date=record.activity_date,
        )


@dataclass
class DailySummaryDTO:
    """Агрегированные данные за день (для отчётов)."""

    date: date
    total_calories: float
    total_protein_g: float
    total_activity_minutes: int
    sleep_hours: float

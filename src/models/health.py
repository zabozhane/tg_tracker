"""ORM модели для данных о здоровье.

Три основные сущности:
- Meal: запись о приёме пищи (результат анализа фото через Vision API)
- SleepRecord: запись о сне (время отхода ко сну и пробуждения)
- ActivityRecord: запись о физической активности

Почему не DailyStats (денормализация):
- Для одного пользователя запросы по 7 дням — это максимум ~50 записей
- SQLite справляется мгновенно
- Денормализация добавляет сложность: нужно обновлять stats при каждом изменении
- Добавим когда появится необходимость (преждевременная оптимизация — зло)
"""

from datetime import UTC, date, datetime

from sqlalchemy import DateTime, Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base


class Meal(Base):
    """Запись о приёме пищи."""

    __tablename__ = "meals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(UTC), nullable=False
    )
    dish_name: Mapped[str] = mapped_column(String, nullable=False)
    weight_g: Mapped[float] = mapped_column(Float, nullable=False)
    calories: Mapped[float] = mapped_column(Float, nullable=False)
    protein_g: Mapped[float] = mapped_column(Float, nullable=False)
    fat_g: Mapped[float] = mapped_column(Float, nullable=False)
    carbs_g: Mapped[float] = mapped_column(Float, nullable=False)
    fiber_g: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    def __repr__(self) -> str:
        return f"<Meal {self.dish_name} — {self.calories} ккал>"


class SleepRecord(Base):
    """Запись о сне."""

    __tablename__ = "sleep_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    bedtime: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    wake_time: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    @property
    def duration_hours(self) -> float:
        """Вычисляет длительность сна в часах."""
        delta = self.wake_time - self.bedtime
        return round(delta.total_seconds() / 3600, 2)

    @property
    def sleep_date(self) -> date:
        """Дата сна — считаем по дате пробуждения (утро)."""
        return self.wake_time.date()

    def __repr__(self) -> str:
        return f"<Sleep {self.duration_hours}h на {self.sleep_date}>"


class ActivityRecord(Base):
    """Запись о физической активности."""

    __tablename__ = "activity_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(UTC), nullable=False
    )
    activity_type: Mapped[str] = mapped_column(String, nullable=False)
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)

    @property
    def activity_date(self) -> date:
        """Дата активности."""
        return self.created_at.date()

    def __repr__(self) -> str:
        return f"<Activity {self.activity_type} — {self.duration_minutes}мин>"

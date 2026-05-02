"""Generic репозиторий — базовый CRUD для всех сущностей.

Зачем нужен GenericRepository:
- Базовые операции (create, get_by_id, get_all, delete) одинаковы для всех моделей
- Не нужно дублировать код в каждом репозитории
- Специфичные репозитории наследуют и добавляют свои методы

Почему синхронный, а не асинхронный:
- SQLite не поддерживает concurrent writes — async не нужен
- python-telegram-bot handlers запустят репозиторий в executor автоматически
- Для PostgreSQL — заменим engine на async + async_sessionmaker
"""

from collections.abc import Sequence
from typing import TypeVar

from sqlalchemy.orm import Session

from src.models.base import Base

# Generic type для ORM моделей
ModelT = TypeVar("ModelT", bound=Base)


class GenericRepository[ModelT: Base]:
    """Базовый CRUD репозиторий.

    Usage:
        class MealRepository(GenericRepository[Meal]):
            model_class = Meal
    """

    model_class: type[ModelT]

    def __init__(self, session: Session) -> None:
        self._session = session

    def create(self, **kwargs) -> ModelT:
        """Создаёт новую запись и сохраняет в БД."""
        instance = self.model_class(**kwargs)
        self._session.add(instance)
        self._session.commit()
        self._session.refresh(instance)
        return instance

    def get_by_id(self, entity_id: int) -> ModelT | None:
        """Возвращает запись по ID или None."""
        return self._session.get(self.model_class, entity_id)

    def get_all(self, limit: int = 100, offset: int = 0) -> Sequence[ModelT]:
        """Возвращает все записи (по умолчанию последние 100)."""
        return (
            self._session.query(self.model_class)
            .order_by(self._get_order_column().desc())
            .offset(offset)
            .limit(limit)
            .all()
        )

    def delete(self, entity_id: int) -> bool:
        """Удаляет запись по ID. Возвращает True если удалил."""
        instance = self.get_by_id(entity_id)
        if instance:
            self._session.delete(instance)
            self._session.commit()
            return True
        return False

    def count(self) -> int:
        """Возвращает количество записей."""
        return self._session.query(self.model_class).count()

    def _get_order_column(self):
        """Возвращает колонку для сортировки по умолчанию (created_at или id).

        Переопределяется в дочерних репозиториях.
        """
        return self.model_class.id

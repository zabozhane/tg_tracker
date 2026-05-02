"""Глобальные фикстуры для всех тестов.

SQLite in-memory — полная изоляция тестов, никаких side effects.
"""

import pytest

from src.models.base import Base, SessionFactory
from src.models.health import ActivityRecord, Meal, SleepRecord


@pytest.fixture
def db_session():
    """Создаёт SQLite in-memory БД для каждого теста.

    Каждый тест получает чистую БД — полная изоляция.
    """
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()

    yield session

    session.close()
    engine.dispose()


@pytest.fixture
def meal_repo(db_session):
    """Репозиторий для тестов с in-memory БД."""
    from src.repositories.meal_repo import MealRepository

    return MealRepository(db_session)


@pytest.fixture
def sleep_repo(db_session):
    """Репозиторий для тестов сна."""
    from src.repositories.sleep_repo import SleepRepository

    return SleepRepository(db_session)


@pytest.fixture
def activity_repo(db_session):
    """Репозиторий для тестов активности."""
    from src.repositories.activity_repo import ActivityRepository

    return ActivityRepository(db_session)

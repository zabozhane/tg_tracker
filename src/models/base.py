"""Database engine и session factory.

Почему sync engine для SQLite:
- SQLite не поддерживает concurrent writes — async не даёт преимуществ
- Для одного пользователя sync достаточно
- python-telegram-bot handlers async, но DB операции — через run_in_executor
- Для перехода на PostgreSQL заменим на asyncpg + async engine
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from src.config.settings import settings


# База для всех ORM моделей (SQLAlchemy 2.0 style)
class Base(DeclarativeBase):
    pass

# Sync engine — SQLite не нуждается в async, но мы используем aiosqlite
# для единообразия с async handlers python-telegram-bot
engine = create_engine(
    settings.database_url,
    echo=False,
    connect_args={"check_same_thread": False},  # Нужно для SQLite
)

# Session factory — создаём сессии по требованию
SessionFactory = sessionmaker(
    bind=engine,
    class_=Session,
    expire_on_commit=False,  # Атрибуты доступны после commit
)


def get_session() -> Session:
    """Возвращает новую session. Caller обязан вызвать session.close().

    Рекомендуется использовать через context manager:

    with get_session() as session:
        session.query(...)
    """
    return SessionFactory()


def init_db() -> None:
    """Создаёт все таблицы, если они не существуют.

    Для MVP — простой create_all().
    Для production — использовать Alembic миграции.
    """
    # Импортируем модели, чтобы они зарегистрировались в Base.metadata
    import src.models.health  # noqa: F401
    Base.metadata.create_all(engine)

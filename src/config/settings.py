"""Конфигурация приложения.

Загружает переменные окружения из .env через pydantic-settings.
Валидация происходит на старте — если обязательное поле отсутствует,
приложение упадёт сразу, а не в runtime.

Почему pydantic-settings вместо python-dotenv напрямую:
- Автоматическая валидация типов (str → datetime, str → int)
- Дефолтные значения с документацией
- Явное объявление обязательных полей (Field())
- Поддержка .env file автоматически
"""

from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Настройки приложения из переменных окружения."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,  # TELEGRAM_BOT_TOKEN = telegram_bot_token
    )

    # Обязательные — без них бот не запустится
    telegram_bot_token: str = Field(
        ...,
        description="Telegram Bot Token от @BotFather",
        min_length=1,
    )
    openai_api_key: str = Field(
        ...,
        description="OpenAI API Key",
        min_length=1,
    )

    # Опциональные — есть дефолты
    report_time: str = Field(
        default="09:00",
        description="Время ежедневного отчёта (HH:MM)",
        pattern=r"^\d{2}:\d{2}$",
    )
    timezone: str = Field(
        default="Europe/Amsterdam",
        description="Часовой пояс пользователя (IANA timezone)",
    )
    openai_vision_model: str = Field(
        default="gpt-4o-mini",
        description="Модель OpenAI для анализа фото еды",
    )
    openai_text_model: str = Field(
        default="gpt-4o-mini",
        description="Модель OpenAI для генерации рекомендаций",
    )
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Field(
        default="INFO",
        description="Уровень логирования",
    )

    # Путь к БД — по умолчанию в корне проекта
    database_url: str = Field(
        default="sqlite:///./health_tracker.db",
        description="SQLAlchemy connection URL",
    )

    @model_validator(mode="after")
    def ensure_db_dir_exists(self) -> "Settings":
        """Создаёт директорию для БД, если её нет."""
        if self.database_url.startswith("sqlite:///"):
            db_path = self.database_url.replace("sqlite:///", "")
            db_dir = Path(db_path).parent
            if db_dir and db_dir != Path("."):
                db_dir.mkdir(parents=True, exist_ok=True)
        return self


# Singleton — создаём один раз при импорте
settings = Settings()  # type: ignore[call-arg]

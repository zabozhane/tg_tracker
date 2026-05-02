"""Точка входа приложения.

Композиция всех зависимостей в одном месте:
1. Загрузка конфигурации (валидация .env)
2. Инициализация логирования
3. Создание БД
4. Создание бота и регистрация handlers
5. Запуск scheduler (APScheduler)
6. Запуск polling
"""

import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

from src.ai.text_client import TextClient
from src.ai.vision_client import VisionClient
from src.config.settings import settings
from src.handlers.activity import create_activity_handler
from src.handlers.commands import start_command
from src.handlers.food import create_food_handler
from src.handlers.history import show_history
from src.handlers.reports import show_report
from src.handlers.sleep import create_sleep_handler
from src.models.base import SessionFactory, init_db
from src.repositories.activity_repo import ActivityRepository
from src.repositories.meal_repo import MealRepository
from src.repositories.sleep_repo import SleepRepository
from src.scheduler.jobs import setup_scheduler
from src.services.activity_service import ActivityService
from src.services.analytics_service import AnalyticsService
from src.services.meal_service import MealService
from src.services.report_service import ReportService
from src.services.sleep_service import SleepService
from src.utils.logger import setup_logging

logger = logging.getLogger(__name__)


def create_application() -> Application:
    """Создаёт и настраивает Application с зарегистрированными handlers."""
    # Инициализация БД
    init_db()
    logger.info("Database initialized")

    # === Композиция зависимостей (DI) ===
    def get_session():
        return SessionFactory()

    meal_repo = MealRepository(get_session())
    sleep_repo = SleepRepository(get_session())
    activity_repo = ActivityRepository(get_session())

    vision_client = VisionClient()
    text_client = TextClient()

    meal_service = MealService(meal_repo, vision_client)
    sleep_service = SleepService(sleep_repo)
    activity_service = ActivityService(activity_repo)

    analytics_service = AnalyticsService(meal_service, sleep_service, activity_service)
    report_service = ReportService(analytics_service, text_client)

    # === Telegram Application ===
    app = Application.builder().token(settings.telegram_bot_token).build()

    # Сохраняем сервисы в bot_data
    app.bot_data["meal_service"] = meal_service
    app.bot_data["sleep_service"] = sleep_service
    app.bot_data["activity_service"] = activity_service
    app.bot_data["analytics_service"] = analytics_service
    app.bot_data["report_service"] = report_service

    # === Handlers ===
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("report", show_report))
    app.add_handler(CommandHandler("history", show_history))

    # Кнопки главного меню (текст, не команды)
    app.add_handler(MessageHandler(
        filters.Regex("^Показать отчёт$"),
        show_report,
    ))
    app.add_handler(MessageHandler(
        filters.Regex("^История$"),
        show_history,
    ))

    # Conversation handlers
    app.add_handler(create_food_handler(meal_service))
    app.add_handler(create_sleep_handler(sleep_service))
    app.add_handler(create_activity_handler(activity_service))

    # Глобальный error handler
    app.add_error_handler(error_handler)

    # === Scheduler — инициализируем, но запускаем позже в post_init ===
    scheduler = AsyncIOScheduler()

    async def start_scheduler(app: Application) -> None:
        """Запускает scheduler после старта бота (event loop уже работает)."""
        setup_scheduler(scheduler, app)
        scheduler.start()
        logger.info("Scheduler started")

    # post_init — вызывается после инициализации Application
    app.post_init = start_scheduler

    return app


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Ловит все необработанные ошибки в handlers и логирует их."""
    logger.error("Exception while handling an update:", exc_info=context.error)


def main() -> None:
    """Запускает бота."""
    setup_logging(settings.log_level)
    logger.info("Starting Health Assistant Bot...")

    app = create_application()

    logger.info("Bot started. Polling for updates...")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()

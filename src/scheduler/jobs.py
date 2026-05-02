"""APScheduler jobs для ежедневных отчётов.

Использует APScheduler для запуска job в заданное время (09:00).
Отправляет сгенерированные рекомендации пользователю через Telegram.

Почему APScheduler, а не cron:
- Работает внутри Python процесса — не нужен системный cron
- Поддержка часовых поясов (pytz)
- Легко менять время отчёта через .env
- Если бот перезапускается — job перерегистрируется
"""

import logging

import pytz
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from telegram.ext import Application

from src.config.settings import settings
from src.services.report_service import ReportGenerationError, ReportService

logger = logging.getLogger(__name__)


def setup_scheduler(
    scheduler: AsyncIOScheduler,
    app: Application,
) -> None:
    """Настраивает и запускает scheduler.

    Args:
        scheduler: AsyncIOScheduler экземпляр (связан с event loop бота).
        app: Telegram Application — нужен для отправки сообщений.
    """
    # Парсим время отчёта
    hour, minute = map(int, settings.report_time.split(":"))

    # Часовой пояс
    tz = pytz.timezone(settings.timezone)

    logger.info(
        f"Scheduled daily report at {settings.report_time} ({settings.timezone})"
    )

    scheduler.add_job(
        send_daily_report,
        trigger="cron",
        hour=hour,
        minute=minute,
        timezone=tz,
        args=[app],
        id="daily_report",
        name="Daily Health Report",
        replace_existing=True,
    )


async def send_daily_report(app: Application) -> None:
    """Отправляет ежедневный отчёт пользователю.

    Вызывается APScheduler в заданное время.

    Args:
        app: Telegram Application для отправки сообщений.
    """
    logger.info("Running daily report job...")

    # Получаем сервисы из bot_data
    report_service: ReportService = app.bot_data.get("report_service")
    if not report_service:
        logger.error("ReportService not found in bot_data")
        return

    # Получаем chat_id (для одного пользователя — из bot_data)
    chat_id = app.bot_data.get("user_chat_id")
    if not chat_id:
        logger.warning("No user chat_id found — report will not be sent")
        return

    try:
        # Генерируем отчёт
        report_text = await report_service.generate_daily_report()

        # Отправляем
        await app.bot.send_message(
            chat_id=chat_id,
            text=f"☀️ <b>Доброе утро!</b>\n\n{report_text}",
            parse_mode="HTML",
        )

        logger.info(f"Daily report sent to user {chat_id}")

    except ReportGenerationError as e:
        logger.error(f"Failed to generate daily report: {e}")

        # Пробуем отправить fallback
        try:
            await app.bot.send_message(
                chat_id=chat_id,
                text=(
                    "☀️ Доброе утро! Не удалось сгенерировать отчёт.\n"
                    "Попробуйте позже или нажмите кнопку «Показать отчёт»."
                ),
            )
        except Exception:
            logger.error("Failed to send fallback message", exc_info=True)

    except Exception:
        logger.error("Unexpected error in daily report job", exc_info=True)

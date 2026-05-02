"""Handler для показа отчёта по запросу.

При нажатии кнопки "Показать отчёт":
1. Собирает данные за 7 дней
2. Отправляет в OpenAI для генерации рекомендаций
3. Показывает результат пользователю
"""

import logging

from telegram import Update
from telegram.ext import ContextTypes

from src.services.analytics_service import AnalyticsService
from src.services.report_service import ReportGenerationError, ReportService

logger = logging.getLogger(__name__)


async def show_report(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Генерирует и показывает рекомендации по запросу."""
    report_service: ReportService = context.application.bot_data.get("report_service")
    analytics: AnalyticsService = context.application.bot_data.get("analytics_service")

    if not report_service or not analytics:
        await update.message.reply_text("❌ Ошибка: сервис отчётов не настроен")
        return

    status_msg = await update.message.reply_text("📊 Генерирую отчёт за 7 дней...")

    try:
        # Генерируем рекомендации
        report_text = await report_service.generate_daily_report()

        await status_msg.edit_text(
            f"📋 <b>Ваш отчёт</b>\n\n{report_text}",
            parse_mode="HTML",
        )

    except ReportGenerationError as e:
        await status_msg.edit_text(
            f"❌ Не удалось сгенерировать отчёт: {e}"
        )
        logger.warning(f"Ошибка генерации отчёта: {e}")

    except Exception as e:
        await status_msg.edit_text(
            "❌ Произошла ошибка. Попробуйте позже."
        )
        logger.error(f"Неожиданная ошибка при генерации отчёта: {e}", exc_info=True)

"""Handlers для работы со сном.

Conversation flow:
1. Пользователь нажимает "Добавить сон"
2. Бот просит ввести время (формат: ЧЧ:ММ ЧЧ:ММ)
3. Парсит → валидирует → сохраняет → показывает результат
"""

import logging

from telegram import Update
from telegram.ext import (
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)

from src.services.sleep_service import SleepService
from src.utils.validators import validate_sleep_input

logger = logging.getLogger(__name__)

# Состояния conversation
WAITING_SLEEP_TIME = 1


def create_sleep_handler(sleep_service: SleepService) -> ConversationHandler:
    """Создаёт ConversationHandler для сценария добавления сна."""
    return ConversationHandler(
        entry_points=[
            MessageHandler(
                filters.Regex("^Добавить сон$"),
                ask_sleep_time,
            ),
        ],
        states={
            WAITING_SLEEP_TIME: [
                MessageHandler(
                    filters.TEXT & ~filters.COMMAND,
                    handle_sleep_input,
                ),
            ],
        },
        fallbacks=[
            MessageHandler(
                filters.COMMAND,
                cancel_sleep,
            ),
        ],
    )


async def ask_sleep_time(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Просит ввести время сна."""
    await update.message.reply_text(
        "😴 Введите время когда вы легли и когда встали.\n\n"
        "Формат: <b>23:30 07:00</b>\n\n"
        "Или отправьте /cancel для отмены.",
        parse_mode="HTML",
    )
    return WAITING_SLEEP_TIME


async def handle_sleep_input(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    """Обрабатывает введённое время сна."""
    sleep_service: SleepService = context.application.bot_data.get("sleep_service")

    if not sleep_service:
        await update.message.reply_text("❌ Ошибка: сервис не настроен")
        return ConversationHandler.END

    try:
        # Парсим время
        bedtime, wake_time = validate_sleep_input(update.message.text)

        # Сохраняем
        record = sleep_service.record_sleep(bedtime, wake_time)

        # Показываем результат
        await update.message.reply_text(
            f"✅ Сон записан!\n\n"
            f"🌙 Лёг: {bedtime.strftime('%H:%M')}\n"
            f"☀️ Встал: {wake_time.strftime('%H:%M')}\n"
            f"⏱ Длительность: <b>{record.duration_hours:.1f} часов</b>",
            parse_mode="HTML",
        )

        logger.info(
            f"Сон записан: {record.duration_hours}h "
            f"({bedtime.strftime('%H:%M')} — {wake_time.strftime('%H:%M')})"
        )

    except ValueError as e:
        await update.message.reply_text(
            f"❌ {e}\n\n"
            "Попробуйте ещё раз или отправьте /cancel."
        )
        return WAITING_SLEEP_TIME

    return ConversationHandler.END


async def cancel_sleep(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Отменяет ввод сна."""
    await update.message.reply_text("Запись сна отменена.")
    return ConversationHandler.END

"""Handlers для работы с активностью.

Conversation flow:
1. Пользователь нажимает "Добавить активность"
2. Бот просит ввести тип активности
3. Пользователь вводит тип (например "бег")
4. Бот просит ввести длительность
5. Парсит → валидирует → сохраняет → показывает результат
"""

import logging

from telegram import Update
from telegram.ext import (
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)

from src.services.activity_service import ActivityService
from src.utils.validators import validate_duration_minutes

logger = logging.getLogger(__name__)

# Состояния conversation
WAITING_ACTIVITY_TYPE = 1
WAITING_DURATION = 2


def create_activity_handler(
    activity_service: ActivityService,
) -> ConversationHandler:
    """Создаёт ConversationHandler для сценария добавления активности."""
    return ConversationHandler(
        entry_points=[
            MessageHandler(
                filters.Regex("^Добавить активность$"),
                ask_activity_type,
            ),
        ],
        states={
            WAITING_ACTIVITY_TYPE: [
                MessageHandler(
                    filters.TEXT & ~filters.COMMAND,
                    handle_activity_type,
                ),
            ],
            WAITING_DURATION: [
                MessageHandler(
                    filters.TEXT & ~filters.COMMAND,
                    handle_duration,
                ),
            ],
        },
        fallbacks=[
            MessageHandler(
                filters.COMMAND,
                cancel_activity,
            ),
        ],
    )


async def ask_activity_type(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Просит ввести тип активности."""
    await update.message.reply_text(
        "🏃 Какой тип активности?\n\n"
        "Например: бег, ходьба, силовая, йога, велосипед\n\n"
        "Или отправьте /cancel для отмены."
    )
    return WAITING_ACTIVITY_TYPE


async def handle_activity_type(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    """Получает тип активности и просит длительность."""
    activity_type = update.message.text.strip()

    if not activity_type:
        await update.message.reply_text(
            "❌ Введите тип активности."
        )
        return WAITING_ACTIVITY_TYPE

    # Сохраняем в context для следующего шага
    context.user_data["activity_type"] = activity_type

    await update.message.reply_text(
        f"⏱ Сколько длилась активность <b>{activity_type}</b>?\n\n"
        "Введите количество <b>минут</b> (например: 30).\n\n"
        "Или отправьте /cancel.",
        parse_mode="HTML",
    )
    return WAITING_DURATION


async def handle_duration(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    """Получает длительность и сохраняет запись."""
    activity_service: ActivityService = context.application.bot_data.get(
        "activity_service"
    )

    if not activity_service:
        await update.message.reply_text("❌ Ошибка: сервис не настроен")
        return ConversationHandler.END

    activity_type = context.user_data.get("activity_type", "другое")

    try:
        # Парсим длительность
        duration = validate_duration_minutes(update.message.text)

        # Сохраняем
        record = activity_service.record_activity(activity_type, duration)

        # Показываем результат
        await update.message.reply_text(
            f"✅ Активность записана!\n\n"
            f"🏃 Тип: <b>{record.activity_type}</b>\n"
            f"⏱ Длительность: <b>{record.duration_minutes} минут</b>",
            parse_mode="HTML",
        )

        logger.info(f"Активность записана: {record.activity_type}, {record.duration_minutes}мин")

    except ValueError as e:
        await update.message.reply_text(
            f"❌ {e}\n\n"
            "Попробуйте ещё раз или отправьте /cancel."
        )
        return WAITING_DURATION

    return ConversationHandler.END


async def cancel_activity(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Отменяет ввод активности."""
    await update.message.reply_text("Запись активности отменена.")
    return ConversationHandler.END

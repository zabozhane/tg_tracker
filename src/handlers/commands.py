"""Handlers для команд /start и /help.

Самые простые handlers — не зависят от сервисов, только от клавиатур.
Также сохраняют chat_id пользователя — нужен для scheduler отчётов.
"""

import logging

from telegram import Update
from telegram.ext import ContextTypes

from src.handlers.keyboards import main_keyboard

logger = logging.getLogger(__name__)


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обрабатывает команду /start.

    Показывает приветствие и главное меню с кнопками.
    Сохраняет chat_id пользователя для ежедневных отчётов.
    """
    # Сохраняем chat_id — scheduler будет использовать его для отправки
    context.application.bot_data["user_chat_id"] = update.effective_chat.id

    await update.message.reply_text(
        "Привет! Я ваш Health Assistant.\n\n"
        "Я помогу отслеживать:\n"
        "🍽 Питание — отправьте фото еды\n"
        "😴 Сон — запишите время отхода ко сну\n"
        "🏃 Активность — укажите тип и длительность\n\n"
        "Каждое утро в 09:00 я буду присылать рекомендации.",
        reply_markup=main_keyboard(),
    )

    logger.info("User started the bot, chat_id: %s", update.effective_chat.id)

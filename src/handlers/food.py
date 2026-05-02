"""Handlers для работы с едой — фото и кнопки.

Conversation flow:
1. Пользователь нажимает "Добавить еду" или отправляет фото
2. Бот просит фото (если нажал кнопку)
3. Получаем фото → Vision API → показываем результат
"""

import logging

from telegram import Update
from telegram.ext import (
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)

from src.services.dtos import MealDTO
from src.services.meal_service import MealAnalysisError, MealService

logger = logging.getLogger(__name__)

# Состояния conversation
WAITING_PHOTO = 1


def create_food_handler(meal_service: MealService) -> ConversationHandler:
    """Создаёт ConversationHandler для сценария добавления еды.

    Args:
        meal_service: Сервис для анализа и сохранения еды.

    Returns:
        ConversationHandler с полным flow.
    """
    return ConversationHandler(
        entry_points=[
            MessageHandler(
                filters.Regex("^Добавить еду$"),
                ask_for_photo,
            ),
            # Прямая отправка фото без нажатия кнопки
            MessageHandler(
                filters.PHOTO,
                handle_photo,
            ),
        ],
        states={
            WAITING_PHOTO: [
                MessageHandler(
                    filters.PHOTO,
                    handle_photo,
                ),
            ],
        },
        fallbacks=[],
    )


async def ask_for_photo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Просит пользователя отправить фото еды."""
    await update.message.reply_text(
        "📸 Отправьте фото блюда, и я рассчитаю его калорийность и состав."
    )
    return WAITING_PHOTO


async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Обрабатывает фото: Vision API → сохранение → результат."""
    # Получаем сервис из bot_data (установлено в main.py)
    meal_service: MealService = context.application.bot_data.get("meal_service")

    if not meal_service:
        await update.message.reply_text("❌ Ошибка: сервис не настроен")
        return ConversationHandler.END

    # Показываем что обрабатываем
    status_msg = await update.message.reply_text("🔍 Анализирую фото...")

    try:
        # Берём лучшее качество фото
        photo = update.message.photo[-1]
        file_id = photo.file_id

        # Анализируем и сохраняем
        meal = await meal_service.analyze_and_save(file_id)

        # Форматируем результат
        text = format_meal_result(meal)

        await status_msg.edit_text(text, parse_mode="HTML")
        logger.info(f"Еда сохранена: {meal.dish_name}")

    except MealAnalysisError as e:
        await status_msg.edit_text(f"❌ Не удалось распознать блюдо: {e}")
        logger.warning(f"Ошибка анализа: {e}")

    except Exception as e:
        await status_msg.edit_text(
            "❌ Произошла ошибка при анализе. Попробуйте ещё раз."
        )
        logger.error(f"Неожиданная ошибка: {e}", exc_info=True)

    return ConversationHandler.END


def format_meal_result(meal: MealDTO) -> str:
    """Форматирует результат анализа еды для отображения."""
    return (
        f"✅ <b>{meal.dish_name}</b>\n\n"
        f"📊 Вес: ~{meal.weight_g:.0f}г\n"
        f"🔥 Калории: {meal.calories:.0f} ккал\n"
        f"🥩 Белки: {meal.protein_g:.1f}г\n"
        f"🧈 Жиры: {meal.fat_g:.1f}г\n"
        f"🌾 Углеводы: {meal.carbs_g:.1f}г\n"
        f"🥬 Клетчатка: {meal.fiber_g:.1f}г"
    )

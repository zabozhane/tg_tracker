"""Handler для просмотра истории записей.

Показывает последние записи по категориям:
- Последние 5 приёмов пищи
- Последние 5 записей о сне
- Последние 5 записей об активности
"""

import logging

from telegram import Update
from telegram.ext import ContextTypes

from src.services.activity_service import ActivityService
from src.services.meal_service import MealService
from src.services.sleep_service import SleepService

logger = logging.getLogger(__name__)


async def show_history(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Показывает историю записей."""
    meal_service: MealService = context.application.bot_data.get("meal_service")
    sleep_service: SleepService = context.application.bot_data.get("sleep_service")
    activity_service: ActivityService = context.application.bot_data.get(
        "activity_service"
    )

    if not all([meal_service, sleep_service, activity_service]):
        await update.message.reply_text("❌ Ошибка: сервисы не настроены")
        return

    text_parts = []

    # Еда
    meals = meal_service.get_last_meals(n=5)
    if meals:
        meals_text = "\n".join(
            f"• {m.dish_name} — {m.calories:.0f} ккал "
            f"(Б: {m.protein_g:.0f} Ж: {m.fat_g:.0f} У: {m.carbs_g:.0f})"
            for m in meals
        )
        text_parts.append(f"🍽 <b>Последние приёмы пищи:</b>\n{meals_text}")
    else:
        text_parts.append("🍽 <b>Последние приёмы пищи:</b>\nПока нет записей")

    # Сон
    sleeps = sleep_service.get_last_records(n=5)
    if sleeps:
        sleeps_text = "\n".join(
            f"• {s.sleep_date}: {s.duration_hours:.1f}ч "
            f"({s.bedtime.strftime('%H:%M')} — {s.wake_time.strftime('%H:%M')})"
            for s in sleeps
        )
        text_parts.append(f"😴 <b>Последние записи о сне:</b>\n{sleeps_text}")
    else:
        text_parts.append("😴 <b>Последние записи о сне:</b>\nПока нет записей")

    # Активность
    activities = activity_service.get_last_records(n=5)
    if activities:
        activities_text = "\n".join(
            f"• {a.activity_type} — {a.duration_minutes}мин"
            for a in activities
        )
        text_parts.append(f"🏃 <b>Последняя активность:</b>\n{activities_text}")
    else:
        text_parts.append("🏃 <b>Последняя активность:</b>\nПока нет записей")

    # Собираем всё вместе
    full_text = "\n\n".join(text_parts)

    await update.message.reply_text(
        f"📜 <b>История</b>\n\n{full_text}",
        parse_mode="HTML",
    )

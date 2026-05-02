"""Фабрика Telegram клавиатур.

Вынесено в отдельный модуль — клавиатуры переиспользуются
в разных handlers и должны быть консистентны.

Почему ReplyKeyboardMarkup, а не InlineKeyboard:
- Главное меню — ReplyKeyboard (кнопки под полем ввода)
- Пользователь всегда видит доступные действия
- InlineKeyboard — для выборов внутри conversation (например, тип активности)
"""

from telegram import KeyboardButton, ReplyKeyboardMarkup


def main_keyboard() -> ReplyKeyboardMarkup:
    """Главное меню бота."""
    keyboard = [
        [
            KeyboardButton("Добавить еду"),
            KeyboardButton("Добавить сон"),
        ],
        [
            KeyboardButton("Добавить активность"),
            KeyboardButton("Показать отчёт"),
        ],
        [
            KeyboardButton("История"),
        ],
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
def confirm_new_order_kb() -> InlineKeyboardMarkup:
    """Клавиатура подтверждения нового заказа."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Все верно", callback_data="wright_add_order"),
                InlineKeyboardButton(text="✍️ Изменить", callback_data="edit_add_order"),
                InlineKeyboardButton(text="❌ Отменить", callback_data="cancel_add_order"),
            ]
        ]
    )

def confirm_edit_order_kb() -> InlineKeyboardMarkup:
    """Клавиатура подтверждения редактирования существующего заказа."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Сохранить", callback_data="save_exist_order"),
                InlineKeyboardButton(text="✍️ Изменить", callback_data="edit_exist_order"),
                InlineKeyboardButton(text="❌ Не изменять", callback_data="cancel_exist_order"),
            ]
        ]
    )
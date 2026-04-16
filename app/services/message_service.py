"""Сервис для работы с сообщениями."""
import logging

from aiogram import Bot

from app.models import User

logger = logging.getLogger(__name__)


class MessageService:
    """Сервис для управления сообщениями."""

    def __init__(self, bot: Bot):
        self.bot = bot

    async def delete_last_message(self, user: User) -> None:
        """Удалить последнее сообщение бота пользователю."""
        if not user.last_message_id:
            return
        try:
            await self.bot.delete_message(
                chat_id=user.telegram_id,
                message_id=user.last_message_id,
            )
        except Exception as e:
            logger.debug(f"Failed to delete message {user.last_message_id}: {e}")

    async def send_error(self, chat_id: int, error: Exception, reply_markup=None) -> None:
        """Отправить сообщение об ошибке."""
        error_text = f"❌ Ошибка: {str(error)}"
        try:
            await self.bot.send_message(
                chat_id=chat_id,
                text=error_text,
                reply_markup=reply_markup,
            )
        except Exception as e:
            logger.error(f"Failed to send error message: {e}")


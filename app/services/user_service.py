"""Сервис для работы с пользователями."""
import logging
from typing import Optional

from app.db import Database
from app.models import User

logger = logging.getLogger(__name__)


class UserService:
    """Сервис для управления пользователями."""

    def __init__(self, db: Database):
        self.db = db

    async def get_or_create_user(self, telegram_id: int) -> User:
        """Получить пользователя или создать нового."""
        user = await self.get_user(telegram_id)
        if user:
            return user
        await self.db.upsert_user(telegram_id=telegram_id)
        user = await self.get_user(telegram_id)
        if not user:
            raise RuntimeError(f"Failed to create user {telegram_id}")
        return user

    async def get_user(self, telegram_id: int) -> Optional[User]:
        """Получить пользователя по telegram_id."""
        row = await self.db.get_user(telegram_id)
        if not row:
            return None
        return User.from_db_row(row)

    async def update_user_status(
        self,
        telegram_id: int,
        *,
        app_status: Optional[str] = None,
        order: Optional[dict] = None,
        last_message_id: Optional[int] = None,
        reset_order: bool = False,
        reset_last_message: bool = False,
    ) -> None:
        """Обновить статус пользователя."""
        await self.db.update_user_fields(
            telegram_id=telegram_id,
            app_status=app_status,
            order=order,
            last_message_id=last_message_id,
            reset_order=reset_order,
            reset_last_message=reset_last_message,
        )

    async def reset_user_state(self, telegram_id: int) -> None:
        """Сбросить состояние пользователя."""
        await self.update_user_status(
            telegram_id,
            app_status=None,
            order=None,
            last_message_id=None,
            reset_order=True,
            reset_last_message=True,
        )


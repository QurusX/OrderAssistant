"""
Запуск бота OrderAssistant локально в режиме polling.
Использует официальный OpenAI API (Responses API) и модель gpt-4.1-nano.
"""
import asyncio
import logging
import sys
from pathlib import Path

from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from aiogram.types import BotCommand

from app.bot.handlers import build_router
from app.config import get_settings
from app.db import Database
from app.services.llm_service import LlmService
from app.services.message_service import MessageService
from app.services.order_service import OrderService
from app.services.stt_service import SttService
from app.services.user_service import UserService
from app.sheets import SheetsClient
from app.utils.message_deduplication import MessageDeduplicator

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


async def main():
    """Главная функция для запуска бота."""

    # 1. Проверка наличия .env файла
    if not Path(".env").exists():
        logger.error("Файл .env не найден! Создайте его из env.example.txt")
        sys.exit(1)

    cfg = get_settings()
    logger.info("Инициализация бота (Официальный OpenAI API)...")

    # 2. Инициализация базы данных (Postgres)
    # Убедитесь, что в .env указан порт 5433, если вы его меняли
    db = Database(cfg.postgres_dsn)
    await db.init()
    await db.ensure_schema()

    # 3. Инициализация клиента Google Sheets
    sheets = SheetsClient(cfg.gsheets_doc_id, cfg.gsheets_credentials_path)

    # 4. Инициализация сервисов OpenAI (LLM и STT)
    # Используем официальный base_url (https://api.openai.com/v1)
    llm_service = LlmService(cfg.openai_api_key, base_url=cfg.openai_base_url)
    stt_service = SttService(cfg.openai_api_key)

    # 5. Инициализация бота
    bot = Bot(
        token=cfg.telegram_bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )

    # 6. Инициализация вспомогательных сервисов
    user_service = UserService(db)
    order_service = OrderService(sheets)
    message_service = MessageService(bot)
    deduplicator = MessageDeduplicator()

    # 7. Создание контекста для обработчиков
    # Создаем простой объект-контейнер, который handlers.py ожидает как 'ctx'
    class HandlerContext:
        def __init__(self, **kwargs):
            self.__dict__.update(kwargs)

    ctx = HandlerContext(
        bot=bot,
        user_service=user_service,
        order_service=order_service,
        llm_service=llm_service,
        stt_service=stt_service,
        message_service=message_service,
        deduplicator=deduplicator,
    )

    # 8. Регистрация команд в меню Telegram (кнопка "Menu" у пользователя)
    await bot.set_my_commands([
        BotCommand(command="add_order", description="Добавить новый заказ"),
        BotCommand(command="edit_order", description="Редактировать заказ по номеру"),
        BotCommand(command="menu", description="Инструкция и список команд"),
    ])

    # 9. Настройка Dispatcher и роутеров
    dp = Dispatcher()
    dp.include_router(build_router(ctx))

    # 10. Сброс вебхуков (важно для локального запуска)
    await bot.delete_webhook(drop_pending_updates=True)

    logger.info("Бот успешно запущен в режиме Polling!")
    logger.info("Доступные команды: /add_order, /edit_order, /menu")

    try:
        # Запуск бесконечного цикла опроса Telegram
        await dp.start_polling(bot)
    except Exception as e:
        logger.exception(f"Ошибка во время работы бота: {e}")
    finally:
        # Корректное закрытие соединений
        logger.info("Завершение работы...")
        if db._pool:
            await db._pool.close()
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Бот остановлен пользователем")
    except Exception as e:
        logger.critical(f"Критическая ошибка при запуске: {e}")
        sys.exit(1)
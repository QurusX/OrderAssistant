import logging
from functools import lru_cache

from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from aiogram.types import Update
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.bot.handlers import build_router
from app.config import get_settings, Settings
from app.db import Database
from app.services.llm_service import LlmService
from app.services.message_service import MessageService
from app.services.order_service import OrderService
from app.services.stt_service import SttService
from app.services.user_service import UserService
from app.sheets import SheetsClient
from app.utils.message_deduplication import MessageDeduplicator

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

@lru_cache()
def settings() -> Settings:
    return get_settings()

def create_bot(cfg: Settings) -> Bot:
    return Bot(
        token=cfg.telegram_bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )

async def init_dispatcher(cfg: Settings) -> tuple[Dispatcher, any]:
    db = Database(cfg.postgres_dsn)
    await db.init()
    await db.ensure_schema()

    sheets = SheetsClient(cfg.gsheets_doc_id, cfg.gsheets_credentials_path)
    llm_service = LlmService(cfg.openai_api_key, base_url=cfg.openai_base_url)
    stt_service = SttService(cfg.openai_api_key)
    bot = create_bot(cfg)

    user_service = UserService(db)
    order_service = OrderService(sheets)
    message_service = MessageService(bot)
    deduplicator = MessageDeduplicator()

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

    dp = Dispatcher()
    dp.include_router(build_router(ctx))

    return dp, ctx

def build_app() -> FastAPI:
    cfg = settings()
    if not cfg.webhook_url:
        raise ValueError("WEBHOOK_URL is required for webhook mode.")
    
    webhook_base = cfg.webhook_url.rstrip("/")
    bot = create_bot(cfg)
    fastapi_app = FastAPI(title="OrderAssistant Bot")

    @fastapi_app.on_event("startup")
    async def on_startup():
        dp, ctx = await init_dispatcher(cfg)
        fastapi_app.state.dp = dp
        fastapi_app.state.bot = bot
        fastapi_app.state.ctx = ctx
        await bot.set_webhook(webhook_base + "/telegram/webhook", drop_pending_updates=True)

    @fastapi_app.on_event("shutdown")
    async def on_shutdown():
        await bot.delete_webhook(drop_pending_updates=True)
        db: Database = fastapi_app.state.ctx.user_service.db
        if db._pool:
            await db._pool.close()

    @fastapi_app.get("/health")
    async def health():
        return {"status": "ok"}

    @fastapi_app.post("/telegram/webhook")
    async def telegram_webhook(request: Request):
        try:
            data = await request.json()
            update = Update.model_validate(data)
            dp: Dispatcher = fastapi_app.state.dp
            bot: Bot = fastapi_app.state.bot
            await dp.feed_update(bot, update)
            return JSONResponse({"ok": True})
        except Exception as e:
            logger.exception("Webhook error")
            return JSONResponse({"ok": False, "error": str(e)}, status_code=500)

    return fastapi_app

app = build_app()

def main():
    import uvicorn
    cfg = settings()
    uvicorn.run(
        "app.main:app",
        host=cfg.host,
        port=cfg.port,
        reload=False,
        log_level=cfg.log_level,
    )

if __name__ == "__main__":
    main()
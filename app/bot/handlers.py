import logging
from datetime import datetime
from zoneinfo import ZoneInfo

from aiogram import Router, F
from aiogram.filters import CommandStart, Command
from aiogram.types import CallbackQuery, Message
from aiogram.enums import ParseMode

from app.bot import keyboards, texts
from app.models import AppStatus, OrderData

logger = logging.getLogger(__name__)


async def process_order_logic(message: Message, ctx: any, text: str, is_new: bool):
    """Общая логика для парсинга нового или редактируемого заказа."""
    user = await ctx.user_service.get_or_create_user(message.from_user.id)

    processing_msg = await message.answer(texts.PLEASE_WAIT)
    
    try:
        if is_new:
            order = await ctx.llm_service.parse_new_order(text)
            if not order.order_date:
                order.order_date = datetime.now(ZoneInfo("Europe/Moscow")).date().isoformat()

            await processing_msg.edit_text(
                texts.confirm_new_order_msg(order),
                reply_markup=keyboards.confirm_new_order_kb(),
                parse_mode=ParseMode.HTML
            )
            new_status = AppStatus.AWAITING_ADD_ORDER
        else:
            current_order = OrderData(**user.order) if user.order else OrderData()
            order = await ctx.llm_service.parse_edit_order(text, current=current_order)
            
            await processing_msg.edit_text(
                texts.confirm_edit_order_msg(order, order.order_date or "—"),
                reply_markup=keyboards.confirm_edit_order_kb(),
                parse_mode=ParseMode.HTML
            )
            new_status = AppStatus.AWAITING_EDIT_EXIST_ORDER

        await ctx.user_service.update_user_status(
            message.from_user.id,
            app_status=new_status,
            order=order.model_dump(exclude_none=True),
            last_message_id=processing_msg.message_id
        )

    except Exception as e:
        logger.exception("LLM Processing failed")
        await processing_msg.edit_text(f"❌ Ошибка при обработке: {str(e)}")
        await ctx.user_service.reset_user_state(message.from_user.id)


async def handle_start(message: Message, ctx: any):
    await message.answer(texts.MAIN_GREETING, parse_mode=ParseMode.HTML)
    await ctx.user_service.reset_user_state(message.from_user.id)

async def cmd_add_order(message: Message, ctx: any):
    await message.answer(texts.ASK_NEW_ORDER)
    await ctx.user_service.update_user_status(
        message.from_user.id,
        app_status=AppStatus.AWAITING_ADD_ORDER,
        reset_order=True
    )

async def cmd_edit_order(message: Message, ctx: any):
    await message.answer(texts.ASK_ORDER_NUMBER)
    await ctx.user_service.update_user_status(
        message.from_user.id,
        app_status=AppStatus.AWAITING_FIND_EXIST_ORDER
    )


async def handle_input(message: Message, ctx: any):
    user = await ctx.user_service.get_or_create_user(message.from_user.id)

    text = message.text
    if message.voice:
        if ctx.deduplicator.is_processed(message): return
        processing_stt = await message.answer("🎤 Распознаю голос...")
        file = await ctx.bot.get_file(message.voice.file_id)
        voice_io = await ctx.bot.download_file(file.file_path)
        text = await ctx.stt_service.transcribe(voice_io.read())
        await processing_stt.delete()

    if not text: return

    if user.app_status == AppStatus.AWAITING_ADD_ORDER:
        await process_order_logic(message, ctx, text, is_new=True)
    
    elif user.app_status == AppStatus.AWAITING_EDIT_ORDER:
        await process_order_logic(message, ctx, text, is_new=False)
        
    elif user.app_status == AppStatus.AWAITING_FIND_EXIST_ORDER:
        order = await ctx.order_service.find_order_by_number(text.strip())
        if not order:
            await message.answer(texts.ORDER_NOT_FOUND)
            return
        
        sent = await message.answer(
            texts.confirm_edit_order_msg(order, order.order_date or "—"),
            reply_markup=keyboards.confirm_edit_order_kb(),
            parse_mode=ParseMode.HTML
        )
        await ctx.user_service.update_user_status(
            message.from_user.id,
            app_status=AppStatus.AWAITING_EDIT_EXIST_ORDER,
            order=order.model_dump(exclude_none=True),
            last_message_id=sent.message_id
        )
    else:
        await message.answer("Используйте /add_order или /edit_order")


async def handle_callbacks(query: CallbackQuery, ctx: any):
    user = await ctx.user_service.get_or_create_user(query.from_user.id)
    data = query.data

    try:
        await query.message.edit_reply_markup(reply_markup=None)
    except: pass

    if data == "wright_add_order":
        order = OrderData(**user.order)
        order_num = await ctx.order_service.create_order(order, order.order_date)
        await query.message.answer(f"✅ Заказ №{order_num} добавлен!")
        await ctx.user_service.reset_user_state(query.from_user.id)

    elif data == "edit_add_order" or data == "edit_exist_order":
        await query.message.answer(texts.ASK_EDIT_ORDER)
        new_status = AppStatus.AWAITING_ADD_ORDER if "add" in data else AppStatus.AWAITING_EDIT_ORDER
        await ctx.user_service.update_user_status(query.from_user.id, app_status=new_status)

    elif data == "cancel_add_order":
        await query.message.edit_text(texts.ADD_CANCELLED)
        await ctx.user_service.reset_user_state(query.from_user.id)

    elif data == "save_exist_order":
        order = OrderData(**user.order)
        await ctx.order_service.update_order(order.row_number, order)
        await query.message.answer(texts.ORDER_SAVED)
        await ctx.user_service.reset_user_state(query.from_user.id)

    elif data == "cancel_exist_order":
        await query.message.edit_text(texts.EDIT_CANCELLED)
        await ctx.user_service.reset_user_state(query.from_user.id)

    await query.answer()


def build_router(ctx: any) -> Router:
    router = Router()


    @router.message(CommandStart())
    @router.message(Command("menu"))
    async def _handle_start(message: Message):
        await handle_start(message, ctx)

    @router.message(Command("add_order"))
    async def _cmd_add_order(message: Message):
        await cmd_add_order(message, ctx)

    @router.message(Command("edit_order"))
    async def _cmd_edit_order(message: Message):
        await cmd_edit_order(message, ctx)

    @router.callback_query()
    async def _handle_callbacks(query: CallbackQuery):
        await handle_callbacks(query, ctx)

    @router.message(F.text | F.voice)
    async def _handle_input(message: Message):
        if message.text and message.text.startswith('/'):
            return
        await handle_input(message, ctx)

    return router
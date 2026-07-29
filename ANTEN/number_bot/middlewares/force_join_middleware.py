from typing import Any, Awaitable, Callable, Dict

from aiogram import BaseMiddleware, Bot
from aiogram.types import Message, CallbackQuery, TelegramObject, ReplyKeyboardRemove

from utils.force_join import check_membership, force_join_keyboard, JOIN_MESSAGES
from database import get_user


class ForceJoinMiddleware(BaseMiddleware):
    """
    جوین اجباری خودکار:
    - اگر عضو نیست → پیام جوین + دکمه کانال
    - اگر عضو شد و هر پیامی فرستاد → بدون کلیک «عضو شدم» ادامه می‌دهد
    """

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        bot: Bot = data["bot"]
        user = None
        lang = "fa"

        if isinstance(event, Message):
            user = event.from_user
        elif isinstance(event, CallbackQuery):
            user = event.from_user
            # callbackهای خرید و ... بعد از عضویت آزادند
            if event.data and event.data.startswith("check_force_join"):
                return await handler(event, data)

        if not user:
            return await handler(event, data)

        try:
            db_user = await get_user(user.id)
            if db_user and db_user.get("language"):
                lang = db_user["language"]
        except Exception:
            pass

        is_member = await check_membership(bot, user.id)
        if is_member:
            return await handler(event, data)

        text = JOIN_MESSAGES.get(lang, JOIN_MESSAGES["fa"])
        kb = force_join_keyboard(lang)

        if isinstance(event, Message):
            try:
                await event.answer(text, reply_markup=ReplyKeyboardRemove(), parse_mode="HTML")
            except Exception:
                pass
            try:
                await event.answer(text, reply_markup=kb, parse_mode="HTML")
            except Exception:
                await bot.send_message(user.id, text, reply_markup=kb, parse_mode="HTML")
            return None

        if isinstance(event, CallbackQuery):
            alert = {
                "fa": "❌ ابتدا در کانال عضو شوید، سپس هر پیامی بفرستید.",
                "en": "❌ Join the channel first, then send any message.",
                "ru": "❌ Сначала подпишитесь, затем отправьте любое сообщение.",
            }
            await event.answer(alert.get(lang, alert["fa"]), show_alert=True)
            try:
                await event.message.answer(text, reply_markup=kb, parse_mode="HTML")
            except Exception:
                pass
            return None

        return await handler(event, data)

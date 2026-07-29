"""پاک‌سازی چت: حذف پیام‌های قبلی ربات (به‌جز جریان خرید فعال)."""
from aiogram import Bot
from aiogram.fsm.context import FSMContext


async def track_bot_message(state: FSMContext, message_id: int, chat_id: int = None):
    data = await state.get_data()
    ids = list(data.get("bot_msg_ids") or [])
    ids.append(message_id)
    # حداکثر ۲۰ پیام آخر را نگه دار
    ids = ids[-20:]
    await state.update_data(bot_msg_ids=ids, bot_chat_id=chat_id)


async def clean_bot_messages(bot: Bot, state: FSMContext, keep_last: int = 0):
    """پیام‌های قبلی ربات را پاک می‌کند. keep_last=1 یعنی آخرین را نگه دار."""
    data = await state.get_data()
    ids = list(data.get("bot_msg_ids") or [])
    chat_id = data.get("bot_chat_id")
    if not ids or not chat_id:
        return
    to_delete = ids[:-keep_last] if keep_last else ids
    remain = ids[-keep_last:] if keep_last else []
    for mid in to_delete:
        try:
            await bot.delete_message(chat_id, mid)
        except Exception:
            pass
    await state.update_data(bot_msg_ids=remain)


async def send_clean(bot: Bot, state: FSMContext, chat_id: int, text: str, **kwargs):
    """ارسال پیام بعد از پاک کردن پیام‌های قبلی ربات."""
    await clean_bot_messages(bot, state, keep_last=0)
    msg = await bot.send_message(chat_id, text, **kwargs)
    await track_bot_message(state, msg.message_id, chat_id)
    return msg

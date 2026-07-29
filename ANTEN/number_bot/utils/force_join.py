from aiogram import Bot
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.enums import ChatMemberStatus
from config import FORCE_JOIN_CHANNEL, FORCE_JOIN_ENABLED


async def check_membership(bot: Bot, user_id: int) -> bool:
    if not FORCE_JOIN_ENABLED:
        return True
    try:
        member = await bot.get_chat_member(
            chat_id=f"@{FORCE_JOIN_CHANNEL}",
            user_id=user_id,
        )
        return member.status in (
            ChatMemberStatus.MEMBER,
            ChatMemberStatus.ADMINISTRATOR,
            ChatMemberStatus.CREATOR,
            ChatMemberStatus.RESTRICTED,
        )
    except Exception as e:
        print(f"Force join check error: {e}")
        return False


def force_join_keyboard(lang: str = "fa") -> InlineKeyboardMarkup:
    """فقط دکمه عضویت — بررسی خودکار با ارسال هر پیام"""
    texts = {
        "fa": {"join": "📢 عضویت در کانال"},
        "en": {"join": "📢 Join Channel"},
        "ru": {"join": "📢 Подписаться на канал"},
    }
    t = texts.get(lang, texts["fa"])
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=t["join"], url=f"https://t.me/{FORCE_JOIN_CHANNEL}")],
    ])


JOIN_MESSAGES = {
    "fa": (
        "🔐 برای استفاده از ربات باید در کانال عضو باشید.\n\n"
        "روی دکمه زیر بزنید و عضو شوید، سپس <b>هر پیامی</b> بفرستید — "
        "عضویت به‌صورت خودکار بررسی می‌شود."
    ),
    "en": (
        "🔐 You must join our channel to use this bot.\n\n"
        "Tap the button below, join, then send <b>any message</b> — "
        "membership is checked automatically."
    ),
    "ru": (
        "🔐 Для использования бота нужно подписаться на канал.\n\n"
        "Нажмите кнопку ниже, подпишитесь и отправьте <b>любое сообщение</b> — "
        "проверка автоматическая."
    ),
}

FJ_MESSAGES = JOIN_MESSAGES
MESSAGES = JOIN_MESSAGES

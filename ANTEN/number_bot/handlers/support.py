from aiogram import Router, F
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext

router = Router()

MESSAGES = {
    "fa": {
        "text": (
            "🛠 <b>پشتیبانی آنتن نامبر</b>\n\n"
            "اگر سوال یا مشکلی داری، با پشتیبانی در ارتباط باش.\n\n"
            "🕐 پاسخگویی: ۲۴ ساعته"
        ),
        "btn": "💬 گفتگو با پشتیبانی"
    },
    "en": {
        "text": "🛠 <b>Anten Number Support</b>\n\nContact support if you need help.",
        "btn": "💬 Contact Support"
    },
    "ru": {
        "text": "🛠 <b>Поддержка Anten Number</b>\n\nСвяжитесь с поддержкой при необходимости.",
        "btn": "💬 Связаться с поддержкой"
    }
}


@router.message(F.text.in_(["🛠 پشتیبانی", "🛠 Support", "🛠 Поддержка"]))
async def support(message: Message, state: FSMContext):
    data = await state.get_data()
    lang = data.get("language", "fa")
    msg = MESSAGES.get(lang, MESSAGES["fa"])

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=msg["btn"], url="https://t.me/anten_agent")]
    ])
    await message.answer(msg["text"], reply_markup=keyboard, parse_mode="HTML")
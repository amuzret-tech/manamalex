from aiogram import Router, F
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext

router = Router()

MESSAGES = {
    "fa": {
        "text": (
            "🔗 <b>دیگر ربات‌های آنتن</b>\n\n"
            "📱 <b>آنتن هاب</b>\n"
            "خدمات SMM: فالوور، لایک، ویو و ...\n\n"
            "برای ورود روی دکمه زیر کلیک کن 👇"
        ),
        "btn": "📱 ورود به آنتن هاب"
    },
    "en": {
        "text": "🔗 <b>Our Other Bots</b>\n\n📱 <b>Anten Hub</b>\nSMM services\n\nClick below 👇",
        "btn": "📱 Open Anten Hub"
    },
    "ru": {
        "text": "🔗 <b>Наши другие боты</b>\n\n📱 <b>Anten Hub</b>\nSMM услуги\n\nНажмите ниже 👇",
        "btn": "📱 Открыть Anten Hub"
    }
}


@router.message(F.text.in_(["🔗 دیگر ربات‌ها", "🔗 Other Bots", "🔗 Другие боты"]))
async def other_bots(message: Message, state: FSMContext):
    data = await state.get_data()
    lang = data.get("language", "fa")
    msg = MESSAGES.get(lang, MESSAGES["fa"])

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=msg["btn"], url="https://t.me/AnTenHUB_bot")]
    ])
    await message.answer(msg["text"], reply_markup=keyboard, parse_mode="HTML")
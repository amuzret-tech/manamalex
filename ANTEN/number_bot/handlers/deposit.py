from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from keyboards.reply import main_menu
from states.user_states import UserState

router = Router()

MESSAGES = {
    "fa": {
        "choose_deposit": "نوع شارژ را انتخاب کنید:",
        "rial": "💵 ریالی",
        "crypto": "💎 کریپتو",
        "voucher": "🎟 ووچر",
        "coming_soon": "⏳ این روش شارژ به زودی فعال می‌شود."
    },
    "en": {
        "choose_deposit": "Choose deposit method:",
        "rial": "💵 Rial",
        "crypto": "💎 Crypto",
        "voucher": "🎟 Voucher",
        "coming_soon": "⏳ This deposit method will be available soon."
    },
    "ru": {
        "choose_deposit": "Выберите способ пополнения:",
        "rial": "💵 Риал",
        "crypto": "💎 Крипто",
        "voucher": "🎟 Ваучер",
        "coming_soon": "⏳ Этот способ пополнения скоро будет доступен."
    }
}

@router.message(F.text.in_(["💰 شارژ حساب", "💰 Deposit", "💰 Пополнить счет"]))
async def deposit_menu(message: Message, state: FSMContext):
    data = await state.get_data()
    lang = data.get("language", "fa")
    msg = MESSAGES.get(lang, MESSAGES["fa"])

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=msg["rial"], callback_data="dep_rial")],
        [InlineKeyboardButton(text=msg["crypto"], callback_data="dep_crypto")],
        [InlineKeyboardButton(text=msg["voucher"], callback_data="dep_voucher")]
    ])

    await message.answer(msg["choose_deposit"], reply_markup=keyboard)

@router.callback_query(F.data.startswith("dep_"))
async def deposit_callback(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    lang = data.get("language", "fa")
    msg = MESSAGES.get(lang, MESSAGES["fa"])
    
    await callback.message.answer(msg["coming_soon"])
    await callback.answer()
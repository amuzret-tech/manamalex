from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.utils.deep_linking import create_start_link
from keyboards.reply import main_menu
from keyboards.inline import language_keyboard
from database import get_user, get_referral_stats, get_user_orders, get_user_transactions
from config import REFERRAL_BONUS_TOMAN

router = Router()

MESSAGES = {
    "fa": {
        "account": (
            "👤 <b>حساب کاربری شما</b>\n\n"
            "🆔 آیدی: <code>{user_id}</code>\n"
            "💰 موجودی: <b>{balance}</b> تومان\n"
            "📦 تعداد سفارشات: <b>{orders}</b>\n"
            "🎁 امتیاز دعوت: <b>{referral}</b>\n\n"
            "از دکمه‌های زیر برای مدیریت حساب استفاده کن:"
        ),
        "transactions": "📋 تراکنش‌ها",
        "orders": "📦 سفارشات من",
        "deposit": "💰 شارژ حساب",
        "referral": "🎁 دعوت دوستان",
        "language": "🌐 تغییر زبان",
        "coming_soon": "⏳ این بخش به زودی فعال می‌شود.",
        "choose_lang": "🌐 لطفاً زبان خود را انتخاب کنید:",
        "no_orders": "📦 هنوز سفارشی ثبت نکرده‌اید.",
        "no_transactions": "📋 هنوز تراکنشی ندارید.",
        "orders_title": "📦 <b>آخرین سفارشات شما</b>\n\n",
        "transactions_title": "📋 <b>آخرین تراکنش‌های شما</b>\n\n",
    },
    "en": {
        "account": (
            "👤 <b>Your Account</b>\n\n"
            "🆔 ID: <code>{user_id}</code>\n"
            "💰 Balance: <b>{balance}</b> Toman\n"
            "📦 Orders: <b>{orders}</b>\n"
            "🎁 Referral Points: <b>{referral}</b>\n\n"
            "Use the buttons below to manage your account:"
        ),
        "transactions": "📋 Transactions",
        "orders": "📦 My Orders",
        "deposit": "💰 Deposit",
        "referral": "🎁 Invite Friends",
        "language": "🌐 Change Language",
        "coming_soon": "⏳ This section will be available soon.",
        "choose_lang": "🌐 Please choose your language:",
        "no_orders": "📦 You have no orders yet.",
        "no_transactions": "📋 You have no transactions yet.",
        "orders_title": "📦 <b>Your Recent Orders</b>\n\n",
        "transactions_title": "📋 <b>Your Recent Transactions</b>\n\n",
    },
    "ru": {
        "account": (
            "👤 <b>Ваш аккаунт</b>\n\n"
            "🆔 ID: <code>{user_id}</code>\n"
            "💰 Баланс: <b>{balance}</b> Toman\n"
            "📦 Заказы: <b>{orders}</b>\n"
            "🎁 Реферальные очки: <b>{referral}</b>\n\n"
            "Используйте кнопки ниже:"
        ),
        "transactions": "📋 Транзакции",
        "orders": "📦 Мои заказы",
        "deposit": "💰 Пополнить",
        "referral": "🎁 Пригласить друзей",
        "language": "🌐 Сменить язык",
        "coming_soon": "⏳ Этот раздел скоро будет доступен.",
        "choose_lang": "🌐 Пожалуйста, выберите язык:",
        "no_orders": "📦 У вас пока нет заказов.",
        "no_transactions": "📋 У вас пока нет транзакций.",
        "orders_title": "📦 <b>Ваши последние заказы</b>\n\n",
        "transactions_title": "📋 <b>Ваши последние транзакции</b>\n\n",
    }
}


def account_keyboard(lang: str = "fa"):
    msg = MESSAGES.get(lang, MESSAGES["fa"])
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text=msg["transactions"], callback_data="acc_transactions"),
            InlineKeyboardButton(text=msg["orders"], callback_data="acc_orders")
        ],
        [
            InlineKeyboardButton(text=msg["deposit"], callback_data="acc_deposit"),
            InlineKeyboardButton(text=msg["referral"], callback_data="acc_referral")
        ],
        [
            InlineKeyboardButton(text=msg["language"], callback_data="acc_language")
        ]
    ])


@router.message(F.text.in_(["👤 حساب کاربری", "👤 Account", "👤 Аккаунт"]))
async def account(message: Message, state: FSMContext):
    data = await state.get_data()
    lang = data.get("language", "fa")
    msg = MESSAGES.get(lang, MESSAGES["fa"])

    user = await get_user(message.from_user.id)

    if user:
        balance = f"{int(user['balance']):,}"
        orders = user["orders_count"]
        referral = f"{int(user['referral_balance']):,}"
    else:
        balance = "۰"
        orders = "۰"
        referral = "۰"

    text = msg["account"].format(
        user_id=message.from_user.id,
        balance=balance,
        orders=orders,
        referral=referral
    )

    await message.answer(text, reply_markup=account_keyboard(lang), parse_mode="HTML")


@router.callback_query(F.data.startswith("acc_"))
async def account_callbacks(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    lang = data.get("language", "fa")
    msg = MESSAGES.get(lang, MESSAGES["fa"])
    action = callback.data
    user_id = callback.from_user.id

    if action == "acc_language":
        await callback.message.answer(msg["choose_lang"], reply_markup=language_keyboard())
        await callback.answer()

    elif action == "acc_deposit":
        await callback.message.answer(
            "💰 برای شارژ حساب از دکمه «شارژ حساب» در منوی اصلی استفاده کنید.",
            reply_markup=main_menu(lang)
        )
        await callback.answer()

    elif action == "acc_referral":
        stats = await get_referral_stats(user_id)
        link = await create_start_link(callback.bot, f"ref{user_id}", encode=False)

        ref_count = stats["referral_count"] if stats else 0
        ref_balance = int(stats["referral_balance"]) if stats else 0

        if lang == "fa":
            text = (
                "🎁 <b>سیستم دعوت دوستان</b>\n\n"
                f"🔗 لینک اختصاصی شما:\n<code>{link}</code>\n\n"
                f"👥 تعداد دعوت‌شده‌ها: <b>{ref_count}</b>\n"
                f"💰 درآمد از دعوت: <b>{ref_balance:,}</b> تومان\n\n"
                f"با هر دعوت موفق (بعد از حل کپچا توسط دوستتان)\n"
                f"<b>{REFERRAL_BONUS_TOMAN:,}</b> تومان به حساب شما اضافه می‌شود.\n\n"
                "لینک را برای دوستانتان ارسال کنید و کسب درآمد کنید!"
            )
        elif lang == "en":
            text = (
                "🎁 <b>Referral System</b>\n\n"
                f"🔗 Your personal link:\n<code>{link}</code>\n\n"
                f"👥 Invited: <b>{ref_count}</b>\n"
                f"💰 Earned: <b>{ref_balance:,}</b>\n\n"
                "You receive a bonus after your friend completes the captcha."
            )
        else:
            text = (
                "🎁 <b>Реферальная система</b>\n\n"
                f"🔗 Ваша ссылка:\n<code>{link}</code>\n\n"
                f"👥 Приглашено: <b>{ref_count}</b>\n"
                f"💰 Заработано: <b>{ref_balance:,}</b>\n\n"
                "Бонус начисляется после прохождения капчи другом."
            )

        await callback.message.answer(text, parse_mode="HTML")
        await callback.answer()

    elif action == "acc_orders":
        orders = await get_user_orders(user_id, limit=8)

        if not orders:
            await callback.answer(msg["no_orders"], show_alert=True)
            return

        text = msg["orders_title"]
        for o in orders:
            status_emoji = {
                "pending": "⏳",
                "waiting_sms": "📩",
                "completed": "✅",
                "canceled": "❌",
                "cancelled": "❌",
                "failed": "❌",
                "refunded": "💸"
            }.get(o.get("status", ""), "❔")

            phone = o.get("phone") or "—"
            service = o.get("service_type") or "—"
            price = int(o.get("price") or 0)

            text += (
                f"{status_emoji} <b>{service}</b>\n"
                f"   📱 {phone} | 💰 {price:,} | <code>{o.get('status')}</code>\n\n"
            )

        await callback.message.answer(text, parse_mode="HTML")
        await callback.answer()

    elif action == "acc_transactions":
        transactions = await get_user_transactions(user_id, limit=10)

        if not transactions:
            await callback.answer(msg["no_transactions"], show_alert=True)
            return

        text = msg["transactions_title"]
        for t in transactions:
            sign = "+" if t["amount"] > 0 else ""
            emoji = "🟢" if t["amount"] > 0 else "🔴"
            text += (
                f"{emoji} {sign}{int(t['amount']):,} تومان\n"
                f"   {t['description'] or t['type']}\n\n"
            )

        await callback.message.answer(text, parse_mode="HTML")
        await callback.answer()

    else:
        await callback.answer(msg["coming_soon"], show_alert=True)
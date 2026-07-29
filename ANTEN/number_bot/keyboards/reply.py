from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from aiogram.types import (
    Message, CallbackQuery,
    InlineKeyboardMarkup, InlineKeyboardButton,
    ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove,
)
BUTTONS = {
    "fa": {
        "buy_number": "🛒 شماره مجازی",
        "buy_session": "🛍 خرید سشن",
        "stars": "⭐ استارز تلگرام",
        "premium": "👑 پرمیوم تلگرام",
        "deposit": "💰 شارژ حساب",
        "account": "👤 حساب کاربری",
        "support": "🛠 پشتیبانی",
        "other_bots": "🔗 دیگر ربات‌ها",
        "back": "🔙 بازگشت به منو اصلی"
    },
    "en": {
        "buy_number": "🛒 Virtual Number",
        "buy_session": "🛍 Buy Session",
        "stars": "⭐ Telegram Stars",
        "premium": "👑 Telegram Premium",
        "deposit": "💰 Deposit",
        "account": "👤 Account",
        "support": "🛠 Support",
        "other_bots": "🔗 Other Bots",
        "back": "🔙 Back to Main Menu"
    },
    "ru": {
        "buy_number": "🛒 Виртуальный номер",
        "buy_session": "🛍 Купить сессию",
        "stars": "⭐ Звезды Телеграм",
        "premium": "👑 Премиум Телеграм",
        "deposit": "💰 Пополнить счет",
        "account": "👤 Аккаунт",
        "support": "🛠 Поддержка",
        "other_bots": "🔗 Другие боты",
        "back": "🔙 В главное меню"
    }
}

def main_menu(lang: str = "fa"):
    texts = BUTTONS.get(lang, BUTTONS["fa"])
    return ReplyKeyboardMarkup(keyboard=[
        [KeyboardButton(text=texts["buy_number"])],
        [KeyboardButton(text=texts["buy_session"])],
        [KeyboardButton(text=texts["stars"]), KeyboardButton(text=texts["premium"])],
        [KeyboardButton(text=texts["deposit"]), KeyboardButton(text=texts["account"])],
        [KeyboardButton(text=texts["support"]), KeyboardButton(text=texts["other_bots"])]
    ], resize_keyboard=True)

def back_keyboard(lang: str = "fa"):
    texts = BUTTONS.get(lang, BUTTONS["fa"])
    return ReplyKeyboardMarkup(keyboard=[
        [KeyboardButton(text=texts["back"])]
    ], resize_keyboard=True)
    

from aiogram import Router, F
from aiogram.types import (
    Message, CallbackQuery,
    InlineKeyboardMarkup, InlineKeyboardButton,
    ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove,
)
from aiogram.fsm.context import FSMContext

from states.user_states import UserState
from keyboards.reply import main_menu
from database import get_user, get_balance, update_balance, create_number_order
from utils.force_join import check_membership, force_join_keyboard
from services.combined_sms import get_countries_for_service, get_number

router = Router()
MAX_NUMBER_PRICE = 5_000_000

# نام نمایشی → کد Grizzly
FIXED_SERVICES = [
    ("WhatsApp", "wa"),
    ("Telegram", "tg"),
    ("Facebook", "fb"),
    ("Apple", "wx"),
    ("Google / Gmail / YouTube", "go"),
    ("Any Other", "ot"),
    ("Amazon", "am"),
    ("TikTok", "tt"),
    ("Instagram + Threads", "ig"),
    ("AI Chat", "ai"),
    ("Sipay", "sp"),
    ("Vinted", "vr"),
    ("PayPal", "ts"),
    ("Walmart", "wr"),
    ("Flipkart", "fk"),
    ("Noon", "no"),
    ("Discord", "ds"),
    ("Netflix", "nf"),
    ("Signal", "sg"),
    ("Uber", "ub"),
    ("Fiverr", "cn"),
    ("Oldubil", "ol"),
    ("Twitter / X", "tw"),
    ("MyJio", "ji"),
    ("Paycell", "pc"),
    ("Imo", "im"),
    ("Viber", "vi"),
    ("Shopee", "sh"),
    ("Yahoo", "mb"),
    ("Line messenger", "me"),
    ("Wolt", "wl"),
    ("Claude", "cl"),
    ("Jio", "jo"),
    ("Bumble", "mo"),
    ("eBay", "dh"),
    ("Snapchat", "fu"),
    ("WeChat", "wb"),
    ("LinkedIn", "tn"),
    ("OurTime", "ou"),
]

MESSAGES = {
    "fa": {
        "choose_service": "📱 سرویس را انتخاب کنید:",
        "choose_country": "🌍 کشور را انتخاب کنید:",
        "loading_countries": "🔄 در حال دریافت کشورها و قیمت‌ها از Grizzly...",
        "loading_number": "🔄 در حال دریافت شماره...",
        "coming_soon": "⏳ به زودی...",
        "back": "🔙 بازگشت",
        "no_balance": "❌ موجودی کافی نیست.\nموجودی: {balance:,} تومان",
        "order_success": (
            "✅ <b>سفارش ثبت شد</b>\n\n"
            "📱 <code>{phone}</code>\n"
            "🆔 <code>{activation_id}</code>\n"
            "🌍 {country}\n"
            "💰 {price:,} تومان"
        ),
        "order_error": "❌ {error}",
        "confirm": "✅ تأیید خرید",
        "cancel": "❌ انصراف",
        "banned": "🚫 حساب مسدود است.",
        "invalid_price": "❌ قیمت نامعتبر",
        "join_required": "🔒 ابتدا عضو کانال شوید.",
        "deduct_error": "❌ خطا در کسر موجودی",
        "no_countries": "❌ کشوری با موجودی برای این سرویس نیست.",
        "page": "صفحه {page}",
    },
    "en": {
        "choose_service": "📱 Choose a service:",
        "choose_country": "🌍 Choose a country:",
        "loading_countries": "🔄 Loading countries & prices...",
        "loading_number": "🔄 Getting number...",
        "coming_soon": "⏳ Coming soon...",
        "back": "🔙 Back",
        "no_balance": "❌ Insufficient balance: {balance:,}",
        "order_success": (
            "✅ <b>Order placed</b>\n\n"
            "📱 <code>{phone}</code>\n"
            "🆔 <code>{activation_id}</code>\n"
            "🌍 {country}\n"
            "💰 {price:,} Toman"
        ),
        "order_error": "❌ {error}",
        "confirm": "✅ Confirm",
        "cancel": "❌ Cancel",
        "banned": "🚫 Banned",
        "invalid_price": "❌ Invalid price",
        "join_required": "🔒 Join the channel first.",
        "deduct_error": "❌ Balance error",
        "no_countries": "❌ No countries in stock.",
        "page": "Page {page}",
    },
    "ru": {
        "choose_service": "📱 Выберите сервис:",
        "choose_country": "🌍 Выберите страну:",
        "loading_countries": "🔄 Загрузка стран и цен...",
        "loading_number": "🔄 Получение номера...",
        "coming_soon": "⏳ Скоро...",
        "back": "🔙 Назад",
        "no_balance": "❌ Недостаточно средств: {balance:,}",
        "order_success": (
            "✅ <b>Заказ создан</b>\n\n"
            "📱 <code>{phone}</code>\n"
            "🆔 <code>{activation_id}</code>\n"
            "🌍 {country}\n"
            "💰 {price:,} Toman"
        ),
        "order_error": "❌ {error}",
        "confirm": "✅ Подтвердить",
        "cancel": "❌ Отмена",
        "banned": "🚫 Заблокирован",
        "invalid_price": "❌ Неверная цена",
        "join_required": "🔒 Сначала подписка.",
        "deduct_error": "❌ Ошибка баланса",
        "no_countries": "❌ Нет стран с наличием.",
        "page": "Стр. {page}",
    },
}

def _short(text: str, n: int = 20) -> str:
    text = (text or "").strip()
    return text if len(text) <= n else text[: n - 1] + "…"

def services_reply_keyboard(lang="fa"):
    msg = MESSAGES.get(lang, MESSAGES["fa"])
    rows = []
    row = []
    for name, _code in FIXED_SERVICES:
        label = name if len(name) <= 20 else name[:18] + "…"
        row.append(KeyboardButton(text=label))
        if len(row) == 3:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append([KeyboardButton(text=msg["back"])])
    return ReplyKeyboardMarkup(
        keyboard=rows,
        resize_keyboard=True,
    )


def service_code_from_label(text):
    t = (text or "").strip()
    for name, code in FIXED_SERVICES:
        short = name if len(name) <= 20 else name[:18] + "…"
        if t == name or t == short:
            return code
    return None

def service_code_from_label(text: str) -> str | None:
    t = (text or "").strip()
    for name, code in FIXED_SERVICES:
        short = name if len(name) <= 24 else name[:22] + "…"
        if t == name or t == short:
            return code
    return None


def countries_keyboard(
    rows: list,
    service: str,
    page: int = 0,
    per_page: int = 6,
    lang: str = "fa",
) -> InlineKeyboardMarkup:
    """کشورها — اینلاین شیشه‌ای: [پرچم نام] [قیمت] [#کد]"""
    msg = MESSAGES.get(lang, MESSAGES["fa"])
    start = page * per_page
    chunk = rows[start:start + per_page]
    buttons = []

    for r in chunk:
        flag = r.get("flag") or "🏳️"
        name = _short(str(r.get("name") or ""), 14)
        price = f"{int(r['price_toman']):,}"
        cid = str(r["country_id"])
        cb = f"numc_{service}_{cid}_{int(r['price_toman'])}"

        buttons.append([
            InlineKeyboardButton(text=f"{flag} {name}", callback_data=cb),
            InlineKeyboardButton(text=f"{price} ت", callback_data=cb),
            InlineKeyboardButton(text=f"#{cid}", callback_data=cb),
        ])

    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton(text="⬅️", callback_data=f"nump_{service}_{page - 1}"))
    nav.append(InlineKeyboardButton(text=msg["page"].format(page=page + 1), callback_data="noop"))
    if start + per_page < len(rows):
        nav.append(InlineKeyboardButton(text="➡️", callback_data=f"nump_{service}_{page + 1}"))
    buttons.append(nav)
    buttons.append([InlineKeyboardButton(text=msg["back"], callback_data="num_menu")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


# ---------- منوی شماره مجازی ----------
@router.message(F.text.in_(["🛒 شماره مجازی", "🛒 Virtual Number", "🛒 Виртуальный номер"]))
async def buy_number_menu(message: Message, state: FSMContext):
    data = await state.get_data()
    lang = data.get("language", "fa")
    msg = MESSAGES.get(lang, MESSAGES["fa"])

    user = await get_user(message.from_user.id)
    if user and user.get("is_banned"):
        return await message.answer(msg["banned"])
    if not await check_membership(message.bot, message.from_user.id):
        return await message.answer(msg["join_required"], reply_markup=force_join_keyboard(lang))

    await message.answer(
        msg["choose_service"],
        reply_markup=services_reply_keyboard(lang),
    )
    await state.set_state(UserState.waiting_for_action)


# ---------- انتخاب سرویس از کیبورد معمولی ----------
@router.message(UserState.waiting_for_action)
async def service_chosen_by_reply(message: Message, state: FSMContext):
    data = await state.get_data()
    lang = data.get("language", "fa")
    msg = MESSAGES.get(lang, MESSAGES["fa"])
    text = (message.text or "").strip()

    if text in (msg["back"], "🔙 بازگشت", "🔙 Back", "🔙 Назад"):
        await message.answer("•", reply_markup=main_menu(lang))
        await state.set_state(UserState.main_menu)
        return

    service_code = service_code_from_label(text)
    if not service_code:
        return

    user = await get_user(message.from_user.id)
    if user and user.get("is_banned"):
        return await message.answer(msg["banned"])
    if not await check_membership(message.bot, message.from_user.id):
        return await message.answer(msg["join_required"], reply_markup=force_join_keyboard(lang))

    wait = await message.answer(
        msg["loading_countries"],
        reply_markup=ReplyKeyboardRemove(),
    )

    try:
        rows = await get_countries_for_service(service_code, lang=lang)
    except Exception as e:
        await wait.edit_text(msg["order_error"].format(error=str(e)))
        await message.answer(msg["choose_service"], reply_markup=services_reply_keyboard(lang))
        return

    if not rows:
        await wait.edit_text(msg["no_countries"])
        await message.answer(msg["choose_service"], reply_markup=services_reply_keyboard(lang))
        return
    if len(rows) == 1 and rows[0].get("error"):
        await wait.edit_text(msg["order_error"].format(error=rows[0]["error"]))
        await message.answer(msg["choose_service"], reply_markup=services_reply_keyboard(lang))
        return

    await state.update_data(selected_service=service_code, country_rows=rows, country_page=0)

    body = (
        f"🌍 <b>{msg['choose_country']}</b>\n"
        f"🔹 <code>{service_code}</code> — <b>{len(rows)}</b>\n\n"
        f"<code>نام</code> · <code>قیمت</code> · <code>کد</code>"
    )
    await wait.edit_text(
        body,
        reply_markup=countries_keyboard(rows, service_code, 0, lang=lang),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "num_menu")
async def back_to_services(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    lang = data.get("language", "fa")
    msg = MESSAGES.get(lang, MESSAGES["fa"])
    try:
        await callback.message.delete()
    except Exception:
        pass
    await callback.message.answer(
        msg["choose_service"],
        reply_markup=services_reply_keyboard(lang),
    )
    await state.set_state(UserState.waiting_for_action)
    await callback.answer()


@router.callback_query(F.data == "noop")
async def noop_cb(callback: CallbackQuery):
    await callback.answer()


# ---------- صفحه‌بندی کشورها (اینلاین) ----------
@router.callback_query(F.data.startswith("nump_"))
async def countries_page(callback: CallbackQuery, state: FSMContext):
    parts = callback.data.split("_")
    if len(parts) < 3:
        return await callback.answer("!", show_alert=True)

    service_code = parts[1]
    try:
        page = int(parts[2])
    except ValueError:
        page = 0

    data = await state.get_data()
    lang = data.get("language", "fa")
    msg = MESSAGES.get(lang, MESSAGES["fa"])
    rows = data.get("country_rows") or []

    if not rows:
        try:
            rows = await get_countries_for_service(service_code, lang=lang)
            await state.update_data(country_rows=rows)
        except Exception as e:
            return await callback.answer(str(e)[:120], show_alert=True)

    await state.update_data(country_page=page)
    text = (
        f"🌍 <b>{msg['choose_country']}</b>\n"
        f"🔹 <code>{service_code}</code> — {msg['page'].format(page=page + 1)}"
    )
    await callback.message.edit_text(
        text,
        reply_markup=countries_keyboard(rows, service_code, page, lang=lang),
        parse_mode="HTML",
    )
    await callback.answer()


# ---------- انتخاب کشور (اینلاین) ----------
@router.callback_query(F.data.startswith("numc_"))
async def select_country(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    lang = data.get("language", "fa")
    msg = MESSAGES.get(lang, MESSAGES["fa"])

    parts = callback.data.split("_")
    if len(parts) < 4:
        return await callback.answer("!", show_alert=True)

    service_code = parts[1]
    country_id = parts[2]
    try:
        price_toman = int(parts[3])
    except ValueError:
        return await callback.answer(msg["invalid_price"], show_alert=True)

    rows = data.get("country_rows") or []
    country_name, flag = country_id, "🏳️"
    for r in rows:
        if str(r.get("country_id")) == str(country_id):
            country_name = r.get("name") or country_id
            flag = r.get("flag") or "🏳️"
            price_toman = int(r.get("price_toman") or price_toman)
            break

    if price_toman <= 0 or price_toman > MAX_NUMBER_PRICE:
        return await callback.answer(msg["invalid_price"], show_alert=True)

    await callback.message.edit_text(msg["loading_number"])
    await callback.answer()

    result = await get_number(service_code, country_id)
    if not isinstance(result, dict) or result.get("error"):
        err = result.get("error", "?") if isinstance(result, dict) else str(result)
        return await callback.message.edit_text(msg["order_error"].format(error=err))

    phone = result.get("phone") or "—"
    activation_id = str(result.get("id") or "—")

    await state.update_data(
        selected_service=service_code,
        country_id=country_id,
        country_name=f"{flag} {country_name}",
        phone=phone,
        price=price_toman,
        provider="grizzly",
        activation_id=activation_id,
    )

    text = (
        f"{flag} <b>{country_name}</b>\n"
        f"📱 <code>{phone}</code>\n"
        f"💰 <b>{price_toman:,}</b> تومان\n"
        f"🔹 <code>{service_code}</code> / #{country_id}"
    )
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text=msg["confirm"], callback_data="num_confirm"),
            InlineKeyboardButton(text=msg["cancel"], callback_data="num_cancel"),
        ],
        [InlineKeyboardButton(text=msg["back"], callback_data=f"num_menu")],
    ])
    await callback.message.edit_text(text, reply_markup=kb, parse_mode="HTML")


@router.callback_query(F.data == "num_confirm")
async def confirm_number_order(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    lang = data.get("language", "fa")
    msg = MESSAGES.get(lang, MESSAGES["fa"])
    user_id = callback.from_user.id

    existing = await get_user(user_id)
    if existing and existing.get("is_banned"):
        await callback.message.edit_text(msg["banned"])
        await state.clear()
        return await callback.answer()
    if not await check_membership(callback.bot, user_id):
        await callback.message.edit_text(msg["join_required"])
        await state.clear()
        return await callback.answer()

    price = float(data.get("price") or 0)
    phone = data.get("phone") or ""
    activation_id = data.get("activation_id") or ""
    service_code = data.get("selected_service") or "tg"
    country_name = data.get("country_name") or "—"

    if price <= 0 or price > MAX_NUMBER_PRICE:
        await callback.message.edit_text(msg["invalid_price"])
        await state.clear()
        return await callback.answer()

    balance = await get_balance(user_id)
    if balance < price:
        await callback.message.edit_text(msg["no_balance"].format(balance=int(balance)))
        return await callback.answer()

    ok = await update_balance(
        user_id,
        -price,
        "order",
        description=f"شماره {phone} ({service_code})",
    )
    if not ok:
        await callback.message.edit_text(msg["deduct_error"])
        await state.clear()
        return await callback.answer()

    try:
        await create_number_order(
            user_id=user_id,
            service_type=service_code,
            provider="grizzly",
            phone=phone,
            activation_id=activation_id,
            price=price,
        )
    except Exception as e:
        await update_balance(user_id, price, "refund", "برگشت وجه - خطای ثبت")
        await callback.message.edit_text(msg["order_error"].format(error=str(e)))
        await state.clear()
        return await callback.answer()

    await callback.message.edit_text(
        msg["order_success"].format(
            phone=phone,
            activation_id=activation_id,
            country=country_name,
            price=int(price),
        ),
        parse_mode="HTML",
    )
    await state.set_state(UserState.main_menu)
    await callback.answer()


@router.callback_query(F.data.in_(["num_cancel", "num_back"]))
async def cancel_number(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    lang = data.get("language", "fa")
    try:
        await callback.message.edit_text("❌")
    except Exception:
        pass
    await callback.message.answer("•", reply_markup=main_menu(lang))
    await state.set_state(UserState.main_menu)
    await callback.answer()


@router.message(F.text.in_(["🛍 خرید سشن", "🛍 Buy Session", "🛍 Купить сессию"]))
@router.message(F.text.in_(["⭐ استارز تلگرام", "⭐ Telegram Stars", "⭐ Звезды Телеграм"]))
@router.message(F.text.in_(["👑 پرمیوم تلگرام", "👑 Telegram Premium", "👑 Премиум Телеграм"]))
async def soon(message: Message, state: FSMContext):
    data = await state.get_data()
    lang = data.get("language", "fa")
    await message.answer(MESSAGES[lang]["coming_soon"], reply_markup=main_menu(lang))
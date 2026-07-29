"""
خرید شماره مجازی — نسخه نهایی UI
- قیمت تومان برای fa، دلار برای en/ru
- بدون نام تأمین‌کننده و بدون نمایش سطح کیفیت
- تعویض شماره = cancel + شماره جدید (بدون شارژ مجدد)
- کیفیت با alert شناور
- فیلتر غیرریپورت = کیفیت ۲
- پاک‌سازی چت
"""
from aiogram import Router, F
from aiogram.types import (
    Message,
    CallbackQuery,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    ReplyKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardRemove,
)
from aiogram.fsm.context import FSMContext

from states.user_states import UserState
from keyboards.reply import main_menu
from database import (
    get_user,
    get_balance,
    update_balance,
    create_number_order,
    update_order_status,
    get_order_by_id,
    DB_PATH,
)
from utils.force_join import check_membership, force_join_keyboard
from utils.chat_clean import track_bot_message, clean_bot_messages
from services.combined_sms import (
    get_countries_for_service,
    get_number,
    cancel_number,
    request_another_sms,
    change_number,
    DEFAULT_QUALITY,
)
from services.sms_status import get_sms_code
from services.buy_logger import format_buy_log, send_buy_log
import aiosqlite
import time

router = Router()
MAX_NUMBER_PRICE = 5_000_000

FIXED_SERVICES = [
    ("واتساپ", "WhatsApp", "wa"),
    ("تلگرام", "Telegram", "tg"),
    ("فیسبوک", "Facebook", "fb"),
    ("اپل", "Apple", "wx"),
    ("گوگل / جیمیل / یوتیوب", "Google / Gmail / YouTube", "go"),
    ("سایر", "Any Other", "ot"),
    ("آمازون", "Amazon", "am"),
    ("تیک‌تاک", "TikTok", "tt"),
    ("اینستاگرام + Threads", "Instagram + Threads", "ig"),
    ("AI Chat", "AI Chat", "ai"),
    ("Sipay", "Sipay", "sp"),
    ("Vinted", "Vinted", "vr"),
    ("پی‌پال", "PayPal", "ts"),
    ("والمارت", "Walmart", "wr"),
    ("Flipkart", "Flipkart", "fk"),
    ("Noon", "Noon", "no"),
    ("دیسکورد", "Discord", "ds"),
    ("نتفلیکس", "Netflix", "nf"),
    ("سیگنال", "Signal", "sg"),
    ("اوبر", "Uber", "ub"),
    ("Fiverr", "Fiverr", "cn"),
    ("Oldubil", "Oldubil", "ol"),
    ("توییتر / X", "Twitter / X", "tw"),
    ("MyJio", "MyJio", "ji"),
    ("Paycell", "Paycell", "pc"),
    ("ایمو", "Imo", "im"),
    ("وایبر", "Viber", "vi"),
    ("Shopee", "Shopee", "sh"),
    ("یاهو", "Yahoo", "mb"),
    ("لاین", "Line messenger", "me"),
    ("Wolt", "Wolt", "wl"),
    ("Claude", "Claude", "cl"),
    ("Jio", "Jio", "jo"),
    ("بامبل", "Bumble", "mo"),
    ("ای‌بی", "eBay", "dh"),
    ("اسنپ‌چت", "Snapchat", "fu"),
    ("وی‌چت", "WeChat", "wb"),
    ("لینکدین", "LinkedIn", "tn"),
    ("OurTime", "OurTime", "ou"),
]


def service_label(item, lang="fa"):
    fa, en, code = item
    return fa if lang == "fa" else en


def format_price(price_toman: int, cost_usd: float, lang: str) -> str:
    """fa → تومان | en/ru → دلار (با ضریب سود)"""
    if (lang or "fa") == "fa":
        return f"{int(price_toman):,} تومان"
    return f"${float(cost_usd or 0):.2f}"


def format_price_short(price_toman: int, cost_usd: float, lang: str) -> str:
    if (lang or "fa") == "fa":
        return f"{int(price_toman):,}"
    return f"${float(cost_usd or 0):.2f}"


async def _user_lang(state: FSMContext, user_id: int) -> str:
    data = await state.get_data()
    lang = data.get("language")
    if lang in ("fa", "en", "ru"):
        return lang
    try:
        u = await get_user(user_id)
        if u and u.get("language") in ("fa", "en", "ru"):
            await state.update_data(language=u["language"])
            return u["language"]
    except Exception:
        pass
    return "fa"


MESSAGES = {
    "fa": {
        "choose_service": "📱 سرویس را انتخاب کنید:",
        "choose_country": "🌍 کشور را انتخاب کنید:",
        "loading_countries": "🔄 در حال دریافت لیست کشورها...",
        "loading_number": "🔄 در حال دریافت شماره...",
        "back": "🔙 بازگشت",
        "no_balance": "❌ موجودی کافی نیست.\nموجودی: {balance}",
        "order_success": (
            "✅ <b>شماره آماده است</b>\n"
            "━━━━━━━━━━━━━━━━━━\n"
            "📱 شماره: <code>{phone}</code>\n"
            "🆔 کد فعال‌سازی: <code>{activation_id}</code>\n"
            "🌍 کشور: {country}\n"
            "🔧 سرویس: {service}\n"
            "💰 قیمت: <b>{price}</b>\n"
            "📦 سفارش: <code>#{order_id}</code>\n"
            "━━━━━━━━━━━━━━━━━━\n"
            "⏱ حداکثر ۲۰ دقیقه فرصت دارید."
        ),
        "order_error": "❌ {error}",
        "banned": "🚫 حساب مسدود است.",
        "join_required": "🔒 ابتدا عضو کانال شوید.",
        "deduct_error": "❌ خطا در کسر موجودی",
        "no_countries": "❌ کشوری با موجودی برای این سرویس نیست.",
        "page": "صفحه {page}",
        "price_asc": "💰 قیمت ↑",
        "price_desc": "💰 قیمت ↓",
        "all_report": "📋 همه",
        "non_report": "✅ غیرریپورت",
        "search": "🔍 جستجو",
        "search_prompt": "🔍 نام کشور را بنویسید:",
        "search_none": "❌ نتیجه‌ای یافت نشد.",
        "search_results": "🔍 نتایج ({n}):",
        "btn_get_code": "📩 دریافت کد",
        "btn_get_code_again": "🔄 دریافت مجدد کد",
        "btn_cancel_order": "❌ لغو خرید و برگشت وجه",
        "btn_quality": "⭐ کیفیت شماره",
        "btn_change": "🔀 تعویض شماره",
        "code_wait": "⏳ هنوز کدی دریافت نشده. چند لحظه دیگر دوباره بزنید.",
        "code_ok": "✅ کد پیامک:\n\n<code>{code}</code>\n\n📱 {phone}",
        "code_again_ok": "🔄 درخواست پیامک مجدد ارسال شد.",
        "code_again_fail": "❌ امکان دریافت مجدد وجود ندارد.",
        "cancel_ok": "✅ سفارش لغو و مبلغ برگشت داده شد.\n💰 {price}",
        "quality_alert": "کیفیت این شماره در سطح استاندارد (غیرریپورت) است.",
        "change_fail": "❌ تعویض شماره ممکن نشد.",
        "filter_applied": "✅ {n} کشور",
        "main_menu": "منوی اصلی:",
    },
    "en": {
        "choose_service": "📱 Choose a service:",
        "choose_country": "🌍 Choose a country:",
        "loading_countries": "🔄 Loading countries...",
        "loading_number": "🔄 Getting number...",
        "back": "🔙 Back",
        "no_balance": "❌ Insufficient balance.\nBalance: {balance}",
        "order_success": (
            "✅ <b>Number ready</b>\n"
            "━━━━━━━━━━━━━━━━━━\n"
            "📱 Phone: <code>{phone}</code>\n"
            "🆔 Activation: <code>{activation_id}</code>\n"
            "🌍 Country: {country}\n"
            "🔧 Service: {service}\n"
            "💰 Price: <b>{price}</b>\n"
            "📦 Order: <code>#{order_id}</code>\n"
            "━━━━━━━━━━━━━━━━━━\n"
            "⏱ Up to 20 minutes."
        ),
        "order_error": "❌ {error}",
        "banned": "🚫 Banned",
        "join_required": "🔒 Join the channel first.",
        "deduct_error": "❌ Balance error",
        "no_countries": "❌ No countries in stock.",
        "page": "Page {page}",
        "price_asc": "💰 Price ↑",
        "price_desc": "💰 Price ↓",
        "all_report": "📋 All",
        "non_report": "✅ Non-report",
        "search": "🔍 Search",
        "search_prompt": "🔍 Type country name:",
        "search_none": "❌ No results.",
        "search_results": "🔍 Results ({n}):",
        "btn_get_code": "📩 Get code",
        "btn_get_code_again": "🔄 Request SMS again",
        "btn_cancel_order": "❌ Cancel & refund",
        "btn_quality": "⭐ Number quality",
        "btn_change": "🔀 Change number",
        "code_wait": "⏳ No code yet. Try again shortly.",
        "code_ok": "✅ SMS code:\n\n<code>{code}</code>\n\n📱 {phone}",
        "code_again_ok": "🔄 New SMS requested.",
        "code_again_fail": "❌ Cannot request another SMS.",
        "cancel_ok": "✅ Cancelled & refunded.\n💰 {price}",
        "quality_alert": "This number is standard quality (non-report).",
        "change_fail": "❌ Could not change number.",
        "filter_applied": "✅ {n} countries",
        "main_menu": "Main menu:",
    },
    "ru": {
        "choose_service": "📱 Выберите сервис:",
        "choose_country": "🌍 Выберите страну:",
        "loading_countries": "🔄 Загрузка стран...",
        "loading_number": "🔄 Получение номера...",
        "back": "🔙 Назад",
        "no_balance": "❌ Недостаточно средств.\nБаланс: {balance}",
        "order_success": (
            "✅ <b>Номер готов</b>\n"
            "━━━━━━━━━━━━━━━━━━\n"
            "📱 Номер: <code>{phone}</code>\n"
            "🆔 Активация: <code>{activation_id}</code>\n"
            "🌍 Страна: {country}\n"
            "🔧 Сервис: {service}\n"
            "💰 Цена: <b>{price}</b>\n"
            "📦 Заказ: <code>#{order_id}</code>\n"
            "━━━━━━━━━━━━━━━━━━\n"
            "⏱ До 20 минут."
        ),
        "order_error": "❌ {error}",
        "banned": "🚫 Заблокирован",
        "join_required": "🔒 Сначала подписка.",
        "deduct_error": "❌ Ошибка баланса",
        "no_countries": "❌ Нет стран с наличием.",
        "page": "Стр. {page}",
        "price_asc": "💰 Цена ↑",
        "price_desc": "💰 Цена ↓",
        "all_report": "📋 Все",
        "non_report": "✅ Без репорта",
        "search": "🔍 Поиск",
        "search_prompt": "🔍 Введите название страны:",
        "search_none": "❌ Ничего не найдено.",
        "search_results": "🔍 Результаты ({n}):",
        "btn_get_code": "📩 Получить код",
        "btn_get_code_again": "🔄 Запросить SMS снова",
        "btn_cancel_order": "❌ Отмена и возврат",
        "btn_quality": "⭐ Качество номера",
        "btn_change": "🔀 Сменить номер",
        "code_wait": "⏳ Кода ещё нет.",
        "code_ok": "✅ Код:\n\n<code>{code}</code>\n\n📱 {phone}",
        "code_again_ok": "🔄 Новый SMS запрошен.",
        "code_again_fail": "❌ Нельзя запросить снова.",
        "cancel_ok": "✅ Отменено, средства возвращены.\n💰 {price}",
        "quality_alert": "Стандартное качество (без репорта).",
        "change_fail": "❌ Не удалось сменить номер.",
        "filter_applied": "✅ {n} стран",
        "main_menu": "Главное меню:",
    },
}


def _short(text, n=20):
    text = (text or "").strip()
    return text if len(text) <= n else text[: n - 1] + "…"


def services_reply_keyboard(lang="fa"):
    msg = MESSAGES.get(lang, MESSAGES["fa"])
    rows, row = [], []
    for item in FIXED_SERVICES:
        label = service_label(item, lang)
        label = label if len(label) <= 20 else label[:18] + "…"
        row.append(KeyboardButton(text=label))
        if len(row) == 3:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append([KeyboardButton(text=msg["back"])])
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)


def service_code_from_label(text, lang="fa"):
    t = (text or "").strip()
    for item in FIXED_SERVICES:
        for l in ("fa", "en"):
            label = service_label(item, l)
            short = label if len(label) <= 20 else label[:18] + "…"
            if t == label or t == short:
                return item[2]
    return None


def apply_sort(rows, sort_by="price_asc"):
    rows = list(rows)
    if sort_by == "price_desc":
        rows.sort(key=lambda x: (-x.get("price_toman", 0), -x.get("count", 0)))
    else:
        rows.sort(key=lambda x: (x.get("price_toman", 0), -x.get("count", 0)))
    return rows


def countries_keyboard(rows, service, page=0, per_page=6, lang="fa",
                       sort_by="price_asc", only_non_report=False):
    msg = MESSAGES.get(lang, MESSAGES["fa"])
    filtered = apply_sort([r for r in rows if not r.get("error")], sort_by)
    start = page * per_page
    chunk = filtered[start:start + per_page]
    buttons = []

    for r in chunk:
        flag = r.get("flag") or "🏳️"
        name = _short(str(r.get("name") or ""), 12)
        price = format_price_short(r["price_toman"], r.get("cost_usd") or 0, lang)
        cid = str(r["country_id"])
        cb = f"numc_{service}_{cid}_{int(r['price_toman'])}"
        buttons.append([
            InlineKeyboardButton(text=f"{flag} {name}", callback_data=cb),
            InlineKeyboardButton(text=price, callback_data=cb),
        ])

    nr = "1" if only_non_report else "0"
    buttons.append([
        InlineKeyboardButton(text=msg["price_asc"], callback_data=f"numf_{service}_pa_{nr}"),
        InlineKeyboardButton(text=msg["price_desc"], callback_data=f"numf_{service}_pd_{nr}"),
    ])
    buttons.append([
        InlineKeyboardButton(
            text=msg["non_report"] if not only_non_report else msg["all_report"],
            callback_data=f"numf_{service}_pa_{'0' if only_non_report else '1'}",
        ),
        InlineKeyboardButton(text=msg["search"], callback_data=f"nums_{service}"),
    ])

    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton(text="⬅️", callback_data=f"nump_{service}_{page-1}_{nr}"))
    nav.append(InlineKeyboardButton(text=msg["page"].format(page=page + 1), callback_data="noop"))
    if start + per_page < len(filtered):
        nav.append(InlineKeyboardButton(text="➡️", callback_data=f"nump_{service}_{page+1}_{nr}"))
    if nav:
        buttons.append(nav)
    buttons.append([InlineKeyboardButton(text=msg["back"], callback_data="num_menu")])
    return InlineKeyboardMarkup(inline_keyboard=buttons), filtered


def order_panel_kb(order_id: int, lang="fa"):
    msg = MESSAGES.get(lang, MESSAGES["fa"])
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=msg["btn_get_code"], callback_data=f"ord_code_{order_id}")],
        [InlineKeyboardButton(text=msg["btn_get_code_again"], callback_data=f"ord_again_{order_id}")],
        [InlineKeyboardButton(text=msg["btn_quality"], callback_data=f"ord_qual_{order_id}")],
        [InlineKeyboardButton(text=msg["btn_change"], callback_data=f"ord_chg_{order_id}")],
        [InlineKeyboardButton(text=msg["btn_cancel_order"], callback_data=f"ord_cancel_{order_id}")],
    ])


def _svc_name(code, lang):
    for item in FIXED_SERVICES:
        if item[2] == code:
            return service_label(item, lang)
    return code


async def _safe_edit(message: Message, wait: Message, text: str, **kwargs):
    """edit؛ اگر نشد پیام جدید بفرست (جلوگیری از message can't be edited)"""
    try:
        await wait.edit_text(text, **kwargs)
        return wait
    except Exception:
        try:
            await wait.delete()
        except Exception:
            pass
        return await message.answer(text, **kwargs)


@router.message(F.text.contains("شماره مجازی"))
@router.message(F.text.contains("Virtual Number"))
@router.message(F.text.contains("Виртуальный"))
async def buy_number_menu(message: Message, state: FSMContext):
    data = await state.get_data()
    lang = data.get("language") or (await get_user(message.from_user.id) or {}).get("language") or "fa"
    msg = MESSAGES.get(lang, MESSAGES["fa"])
    user = await get_user(message.from_user.id)
    if user and user.get("is_banned"):
        return await message.answer(msg["banned"])
    if not await check_membership(message.bot, message.from_user.id):
        return await message.answer(msg["join_required"], reply_markup=force_join_keyboard(lang))
    await clean_bot_messages(message.bot, state)
    await message.answer("⏳", reply_markup=ReplyKeyboardRemove())
    m = await message.answer(msg["choose_service"], reply_markup=services_reply_keyboard(lang))
    await track_bot_message(state, m.message_id, message.chat.id)
    await state.set_state(UserState.waiting_for_action)
    await state.update_data(language=lang)


@router.message(UserState.waiting_for_action)
async def service_chosen_by_reply(message: Message, state: FSMContext):
    data = await state.get_data()
    lang = data.get("language", "fa")
    msg = MESSAGES.get(lang, MESSAGES["fa"])
    text = (message.text or "").strip()

    if data.get("awaiting_country_search"):
        service = data.get("selected_service")
        rows = data.get("country_rows") or []
        query = text.lower()
        found = [r for r in rows if query in str(r.get("name", "")).lower()]
        await state.update_data(awaiting_country_search=False)
        if not found:
            m = await message.answer(msg["search_none"])
            await track_bot_message(state, m.message_id, message.chat.id)
            return
        kb, _ = countries_keyboard(found, service, 0, lang=lang)
        m = await message.answer(msg["search_results"].format(n=len(found)), reply_markup=kb, parse_mode="HTML")
        await track_bot_message(state, m.message_id, message.chat.id)
        return

    if text in (msg["back"], "🔙 بازگشت", "🔙 Back", "🔙 Назад"):
        await clean_bot_messages(message.bot, state)
        await message.answer(msg["main_menu"], reply_markup=main_menu(lang))
        await state.set_state(UserState.main_menu)
        return

    service_code = service_code_from_label(text, lang)
    if not service_code:
        m = await message.answer(msg["choose_service"], reply_markup=services_reply_keyboard(lang))
        await track_bot_message(state, m.message_id, message.chat.id)
        return

    user = await get_user(message.from_user.id)
    if user and user.get("is_banned"):
        return await message.answer(msg["banned"])

    wait = await message.answer(msg["loading_countries"], reply_markup=ReplyKeyboardRemove())
    await track_bot_message(state, wait.message_id, message.chat.id)

    try:
        rows = await get_countries_for_service(service_code, lang=lang, quality=DEFAULT_QUALITY)
    except Exception as e:
        await _safe_edit(message, wait, msg["order_error"].format(error=str(e)[:80]))
        return

    if not rows or (len(rows) == 1 and rows[0].get("error")):
        err = (rows[0].get("error") if rows else None) or msg["no_countries"]
        text = msg["order_error"].format(error=err) if rows and rows[0].get("error") else msg["no_countries"]
        await _safe_edit(message, wait, text)
        return

    await state.update_data(selected_service=service_code, country_rows=rows, country_page=0,
                            sort_by="price_asc", only_non_report=False)
    kb, filtered = countries_keyboard(rows, service_code, 0, lang=lang)
    body = f"🌍 <b>{msg['choose_country']}</b>\n🔹 {_svc_name(service_code, lang)} — <b>{len(filtered)}</b>"
    m = await _safe_edit(message, wait, body, reply_markup=kb, parse_mode="HTML")
    await track_bot_message(state, m.message_id, message.chat.id)


@router.callback_query(F.data == "num_menu")
async def back_to_services(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    lang = data.get("language", "fa")
    msg = MESSAGES.get(lang, MESSAGES["fa"])
    try:
        await callback.message.delete()
    except Exception:
        pass
    m = await callback.message.answer(msg["choose_service"], reply_markup=services_reply_keyboard(lang))
    await track_bot_message(state, m.message_id, callback.message.chat.id)
    await state.set_state(UserState.waiting_for_action)
    await callback.answer()


@router.callback_query(F.data == "noop")
async def noop_cb(callback: CallbackQuery):
    await callback.answer()


@router.callback_query(F.data.startswith("nump_"))
async def countries_page(callback: CallbackQuery, state: FSMContext):
    parts = callback.data.split("_")
    service, page = parts[1], int(parts[2])
    only_nr = len(parts) > 3 and parts[3] == "1"
    data = await state.get_data()
    lang = data.get("language", "fa")
    msg = MESSAGES.get(lang, MESSAGES["fa"])
    rows = data.get("country_rows") or []
    sort_by = data.get("sort_by", "price_asc")
    if only_nr:
        rows = await get_countries_for_service(service, lang=lang, only_non_report=True)
        await state.update_data(country_rows=rows)
    await state.update_data(country_page=page, only_non_report=only_nr)
    kb, filtered = countries_keyboard(rows, service, page, lang=lang, sort_by=sort_by, only_non_report=only_nr)
    body = f"🌍 <b>{msg['choose_country']}</b>\n🔹 {_svc_name(service, lang)} — <b>{len(filtered)}</b>"
    try:
        await callback.message.edit_text(body, reply_markup=kb, parse_mode="HTML")
    except Exception:
        pass
    await callback.answer()


@router.callback_query(F.data.startswith("numf_"))
async def countries_filter(callback: CallbackQuery, state: FSMContext):
    parts = callback.data.split("_")
    # numf_{service}_{pa|pd}_{0|1}
    if len(parts) < 4:
        return await callback.answer("❌")
    service = parts[1]
    sort_code = parts[2]
    only_nr = parts[3] == "1"
    sort_by = "price_desc" if sort_code == "pd" else "price_asc"
    data = await state.get_data()
    lang = data.get("language") or "fa"
    msg = MESSAGES.get(lang, MESSAGES["fa"])

    await callback.answer(
        msg["non_report"] if only_nr else msg["all_report"]
    )

    rows = await get_countries_for_service(
        service, lang=lang, quality=DEFAULT_QUALITY, only_non_report=only_nr
    )
    await state.update_data(
        country_rows=rows, sort_by=sort_by, only_non_report=only_nr, country_page=0
    )
    kb, filtered = countries_keyboard(
        rows, service, 0, lang=lang, sort_by=sort_by, only_non_report=only_nr
    )

    mode = msg["non_report"] if only_nr else msg["all_report"]
    body = (
        f"🌍 <b>{msg['choose_country']}</b>\n"
        f"🔹 {_svc_name(service, lang)}\n"
        f"📌 {mode} — <b>{len(filtered)}</b> {msg['filter_applied'].format(n=len(filtered))}"
    )
    try:
        await callback.message.edit_text(body, reply_markup=kb, parse_mode="HTML")
    except Exception:
        try:
            await callback.message.answer(body, reply_markup=kb, parse_mode="HTML")
        except Exception:
            pass


@router.callback_query(F.data.startswith("nums_"))
async def countries_search_start(callback: CallbackQuery, state: FSMContext):
    service = callback.data.replace("nums_", "", 1)
    data = await state.get_data()
    lang = data.get("language", "fa")
    msg = MESSAGES.get(lang, MESSAGES["fa"])
    await state.update_data(awaiting_country_search=True, selected_service=service)
    await state.set_state(UserState.waiting_for_action)
    m = await callback.message.answer(msg["search_prompt"])
    await track_bot_message(state, m.message_id, callback.message.chat.id)
    await callback.answer()


@router.callback_query(F.data.startswith("numc_"))
async def country_selected(callback: CallbackQuery, state: FSMContext):
    parts = callback.data.split("_")
    if len(parts) < 4:
        return await callback.answer("❌", show_alert=True)
    service, cid = parts[1], parts[2]
    try:
        price = int(parts[3])
    except ValueError:
        return await callback.answer("❌", show_alert=True)

    lang = await _user_lang(state, callback.from_user.id)
    msg = MESSAGES.get(lang, MESSAGES["fa"])
    data = await state.get_data()
    rows = data.get("country_rows") or []
    country_row = next((r for r in rows if str(r.get("country_id")) == cid), None)
    country_name = (country_row or {}).get("name", cid)
    flag = (country_row or {}).get("flag", "🏳️")
    # cost_usd از قبل با ضریب سود است
    cost_usd = float((country_row or {}).get("cost_usd") or 0)
    cost_usd_raw = float((country_row or {}).get("cost_usd_raw") or cost_usd)

    user = await get_user(callback.from_user.id)
    if user and user.get("is_banned"):
        return await callback.answer(msg["banned"], show_alert=True)

    balance = await get_balance(callback.from_user.id)
    if balance < price or price <= 0 or price > MAX_NUMBER_PRICE:
        bal_show = f"{int(balance):,} تومان" if lang == "fa" else f"{int(balance):,}"
        return await callback.answer(msg["no_balance"].format(balance=bal_show), show_alert=True)

    await callback.answer()
    wait = await callback.message.answer(msg["loading_number"])
    await track_bot_message(state, wait.message_id, callback.message.chat.id)

    # maxPrice سمت API باید قیمت خام باشد (بدون ضریب)
    result = await get_number(service, cid, max_price_usd=cost_usd_raw if cost_usd_raw > 0 else None)
    if result.get("error"):
        await _safe_edit(callback.message, wait, msg["order_error"].format(error=str(result["error"])[:80]))
        return

    phone, activation_id = result["phone"], result["id"]
    ok = await update_balance(callback.from_user.id, -float(price), "order", f"order {phone}")
    if not ok:
        await cancel_number(activation_id)
        await _safe_edit(callback.message, wait, msg["deduct_error"])
        return

    order_id = await create_number_order(
        callback.from_user.id, service, "provider", phone, activation_id, float(price), cid
    )
    is_nr = bool(data.get("only_non_report"))
    await state.update_data(
        last_order_id=order_id, last_order_cost_usd=cost_usd, last_order_cost_raw=cost_usd_raw,
        last_order_service=service, last_order_country=cid, last_order_price=price,
        last_order_country_name=country_name, last_order_flag=flag,
        last_order_non_report=is_nr, language=lang,
    )

    text = msg["order_success"].format(
        phone=phone, activation_id=activation_id,
        country=f"{flag} {country_name}", service=_svc_name(service, lang),
        price=format_price(price, cost_usd, lang), order_id=order_id,
    )
    try:
        await wait.edit_text(text, reply_markup=order_panel_kb(order_id, lang), parse_mode="HTML")
        await state.update_data(order_msg_id=wait.message_id)
    except Exception:
        m = await callback.message.answer(text, reply_markup=order_panel_kb(order_id, lang), parse_mode="HTML")
        await track_bot_message(state, m.message_id, callback.message.chat.id)


@router.callback_query(F.data.startswith("ord_code_"))
async def ord_get_code(callback: CallbackQuery, state: FSMContext):
    order_id = int(callback.data.replace("ord_code_", ""))
    lang = await _user_lang(state, callback.from_user.id)
    msg = MESSAGES.get(lang, MESSAGES["fa"])
    order = await get_order_by_id(order_id)
    if not order or order["user_id"] != callback.from_user.id:
        return await callback.answer("❌", show_alert=True)
    if order.get("sms_code"):
        await callback.message.answer(
            msg["code_ok"].format(code=order["sms_code"], phone=order.get("phone") or ""), parse_mode="HTML"
        )
        return await callback.answer()
    result = await get_sms_code(order.get("provider") or "provider", order.get("activation_id") or "")
    if result.get("status") == "ok" and result.get("code"):
        await update_order_status(order_id, "completed", sms_code=result["code"])
        await callback.message.answer(
            msg["code_ok"].format(code=result["code"], phone=order.get("phone") or ""), parse_mode="HTML"
        )
        await callback.answer()
        # گزارش به کانال لاگ
        try:
            data = await state.get_data()
            log_text = format_buy_log(
                country_name=data.get("last_order_country_name") or order.get("country") or "—",
                flag=data.get("last_order_flag") or "",
                is_non_report=bool(data.get("last_order_non_report")),
                user_id=callback.from_user.id,
                phone=order.get("phone") or "",
                code=result["code"],
                price=int(float(order.get("price") or 0)),
            )
            await send_buy_log(callback.bot, log_text)
        except Exception as e:
            print(f"buy log error: {e}")
    else:
        await callback.answer(msg["code_wait"], show_alert=True)


@router.callback_query(F.data.startswith("ord_again_"))
async def ord_code_again(callback: CallbackQuery, state: FSMContext):
    order_id = int(callback.data.replace("ord_again_", ""))
    lang = await _user_lang(state, callback.from_user.id)
    msg = MESSAGES.get(lang, MESSAGES["fa"])
    order = await get_order_by_id(order_id)
    if not order or order["user_id"] != callback.from_user.id:
        return await callback.answer("❌", show_alert=True)
    ok = await request_another_sms(order.get("activation_id") or "")
    await callback.answer(msg["code_again_ok"] if ok else msg["code_again_fail"], show_alert=True)


@router.callback_query(F.data.startswith("ord_qual_"))
async def ord_quality(callback: CallbackQuery, state: FSMContext):
    lang = await _user_lang(state, callback.from_user.id)
    msg = MESSAGES.get(lang, MESSAGES["fa"])
    await callback.answer(msg["quality_alert"], show_alert=True)


@router.callback_query(F.data.startswith("ord_cancel_"))
async def ord_cancel(callback: CallbackQuery, state: FSMContext):
    order_id = int(callback.data.replace("ord_cancel_", ""))
    lang = await _user_lang(state, callback.from_user.id)
    msg = MESSAGES.get(lang, MESSAGES["fa"])
    data = await state.get_data()
    order = await get_order_by_id(order_id)
    if not order or order["user_id"] != callback.from_user.id:
        return await callback.answer("❌", show_alert=True)
    if order.get("status") in ("refunded", "canceled", "completed"):
        return await callback.answer("❌", show_alert=True)

    price = float(order.get("price") or 0)
    cost_usd = float(data.get("last_order_cost_usd") or 0)
    await cancel_number(order.get("activation_id") or "")
    await update_order_status(order_id, "canceled")
    if price > 0:
        await update_balance(callback.from_user.id, price, "refund", f"refund #{order_id}", order_id)
        await update_order_status(order_id, "refunded")

    await callback.answer()
    try:
        await callback.message.delete()
    except Exception:
        pass
    await callback.message.answer(
        msg["cancel_ok"].format(price=format_price(int(price), cost_usd, lang)),
        reply_markup=main_menu(lang),
    )
    await state.set_state(UserState.main_menu)


@router.callback_query(F.data.startswith("ord_chg_"))
async def ord_change_number(callback: CallbackQuery, state: FSMContext):
    """تعویض شماره بدون شارژ مجدد (cancel + شماره جدید)"""
    order_id = int(callback.data.replace("ord_chg_", ""))
    lang = await _user_lang(state, callback.from_user.id)
    msg = MESSAGES.get(lang, MESSAGES["fa"])
    data = await state.get_data()
    order = await get_order_by_id(order_id)
    if not order or order["user_id"] != callback.from_user.id:
        return await callback.answer("❌", show_alert=True)
    if order.get("status") not in ("waiting_sms",):
        return await callback.answer("❌", show_alert=True)

    service = order.get("service_type") or data.get("last_order_service")
    cid = order.get("country") or data.get("last_order_country")
    cost_usd = data.get("last_order_cost_usd")
    price = float(order.get("price") or 0)
    old_act = order.get("activation_id") or ""

    await callback.answer()
    try:
        await callback.message.delete()
    except Exception:
        pass

    wait = await callback.message.answer(msg["loading_number"])
    cost_raw = data.get("last_order_cost_raw") or None
    result = await change_number(
        service, cid, old_act,
        max_price_usd=float(cost_raw) if cost_raw else None,
    )

    if result.get("error"):
        await update_order_status(order_id, "canceled")
        if price > 0:
            await update_balance(callback.from_user.id, price, "refund", f"refund change #{order_id}", order_id)
            await update_order_status(order_id, "refunded")
        try:
            await wait.edit_text(msg["change_fail"])
        except Exception:
            await callback.message.answer(msg["change_fail"])
        await callback.message.answer(msg["main_menu"], reply_markup=main_menu(lang))
        await state.set_state(UserState.main_menu)
        return

    phone, activation_id = result["phone"], result["id"]
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE orders SET phone=?, activation_id=?, status='waiting_sms', sms_code=NULL, updated_at=? WHERE id=?",
            (phone, activation_id, time.time(), order_id),
        )
        await db.commit()

    rows = data.get("country_rows") or []
    country_row = next((r for r in rows if str(r.get("country_id")) == str(cid)), None)
    flag = (country_row or {}).get("flag", "🏳️")
    country_name = (country_row or {}).get("name", cid)

    text = msg["order_success"].format(
        phone=phone, activation_id=activation_id,
        country=f"{flag} {country_name}", service=_svc_name(service, lang),
        price=format_price(int(price), float(cost_usd or 0), lang), order_id=order_id,
    )
    try:
        await wait.edit_text(text, reply_markup=order_panel_kb(order_id, lang), parse_mode="HTML")
    except Exception:
        await callback.message.answer(text, reply_markup=order_panel_kb(order_id, lang), parse_mode="HTML")

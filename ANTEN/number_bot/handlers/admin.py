from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from config import ADMIN_IDS
from database import (
    DB_PATH, get_user, update_balance, set_ban_status, get_order_by_id,
    refund_order, get_waiting_sms_orders, get_orders_by_status, get_global_stats,
    get_top_users, get_recent_transactions, search_user, set_order_sms_code,
    get_user_orders, get_user_transactions, update_order_status,
)
import aiosqlite
import time
from datetime import datetime

router = Router()


class AdminState(StatesGroup):
    waiting_search = State()
    waiting_balance_user = State()
    waiting_balance_amount = State()
    waiting_ban_user = State()
    waiting_msg_user = State()
    waiting_msg_text = State()
    waiting_broadcast = State()
    waiting_order_id = State()
    waiting_sms_code = State()
    waiting_refund_id = State()


def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS


def main_admin_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="📊 داشبورد", callback_data="adm_dashboard"),
            InlineKeyboardButton(text="📈 آمار امروز", callback_data="adm_today"),
        ],
        [
            InlineKeyboardButton(text="👥 کاربران", callback_data="adm_users"),
            InlineKeyboardButton(text="🔍 جستجوی کاربر", callback_data="adm_search"),
        ],
        [
            InlineKeyboardButton(text="📦 همه سفارشات", callback_data="adm_orders"),
            InlineKeyboardButton(text="📩 در انتظار SMS", callback_data="adm_waiting"),
        ],
        [
            InlineKeyboardButton(text="✅ تکمیل‌شده‌ها", callback_data="adm_orders_completed"),
            InlineKeyboardButton(text="💸 برگشتی‌ها", callback_data="adm_orders_refunded"),
        ],
        [
            InlineKeyboardButton(text="💰 تغییر موجودی", callback_data="adm_balance"),
            InlineKeyboardButton(text="🚫 بن / آنبن", callback_data="adm_ban"),
        ],
        [
            InlineKeyboardButton(text="💬 پیام به کاربر", callback_data="adm_msg"),
            InlineKeyboardButton(text="📢 پیام همگانی", callback_data="adm_broadcast"),
        ],
        [
            InlineKeyboardButton(text="🏆 برترین‌ها", callback_data="adm_top"),
            InlineKeyboardButton(text="📋 تراکنش‌های اخیر", callback_data="adm_tx"),
        ],
        [
            InlineKeyboardButton(text="🔎 مدیریت سفارش", callback_data="adm_manage_order"),
            InlineKeyboardButton(text="💸 بازگشت وجه", callback_data="adm_refund"),
        ],
    ])


def back_admin_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔙 بازگشت به پنل", callback_data="adm_home")]
    ])


def user_actions_kb(user_id: int, is_banned: bool):
    ban_text = "✅ آنبن کردن" if is_banned else "🚫 بن کردن"
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="💰 موجودی", callback_data=f"adm_ubal_{user_id}"),
            InlineKeyboardButton(text=ban_text, callback_data=f"adm_uban_{user_id}"),
        ],
        [
            InlineKeyboardButton(text="💬 پیام", callback_data=f"adm_umsg_{user_id}"),
            InlineKeyboardButton(text="📦 سفارشاتش", callback_data=f"adm_uord_{user_id}"),
        ],
        [
            InlineKeyboardButton(text="📋 تراکنش‌هاش", callback_data=f"adm_utx_{user_id}"),
            InlineKeyboardButton(text="🔙 پنل", callback_data="adm_home"),
        ],
    ])


def order_actions_kb(order_id: int, status: str):
    buttons = []
    if status == "waiting_sms":
        buttons.append([
            InlineKeyboardButton(text="📩 ثبت کد SMS", callback_data=f"adm_setsms_{order_id}"),
            InlineKeyboardButton(text="❌ لغو سفارش", callback_data=f"adm_cancelord_{order_id}"),
        ])
    if status not in ("refunded", "canceled", "cancelled"):
        buttons.append([
            InlineKeyboardButton(text="💸 بازگشت وجه", callback_data=f"adm_reford_{order_id}")
        ])
    buttons.append([InlineKeyboardButton(text="🔙 پنل", callback_data="adm_home")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def fmt_time(ts):
    if not ts:
        return "—"
    return datetime.fromtimestamp(ts).strftime("%Y/%m/%d %H:%M")


# ==================== ورود به پنل ====================

@router.message(Command("admin"))
async def admin_panel(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return await message.answer("⛔️ دسترسی ندارید.")
    await state.clear()
    await message.answer(
        "🛡 <b>پنل مدیریت پیشرفته — آنتن نامبر</b>\n\n"
        "یکی از گزینه‌های زیر را انتخاب کنید:",
        reply_markup=main_admin_kb(),
        parse_mode="HTML"
    )


@router.callback_query(F.data == "adm_home")
async def admin_home(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        return await callback.answer("⛔️", show_alert=True)
    await state.clear()
    await callback.message.edit_text(
        "🛡 <b>پنل مدیریت پیشرفته — آنتن نامبر</b>\n\n"
        "یکی از گزینه‌های زیر را انتخاب کنید:",
        reply_markup=main_admin_kb(),
        parse_mode="HTML"
    )
    await callback.answer()


# ==================== داشبورد و آمار ====================

@router.callback_query(F.data == "adm_dashboard")
async def admin_dashboard(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("⛔️", show_alert=True)

    s = await get_global_stats()
    text = (
        "📊 <b>داشبورد کلی ربات</b>\n"
        "━━━━━━━━━━━━━━━━━━\n"
        f"👥 کل کاربران: <b>{s['users']:,}</b>\n"
        f"🚫 مسدود شده: <b>{s['banned']:,}</b>\n"
        f"📦 کل سفارشات: <b>{s['orders']:,}</b>\n"
        f"📩 در انتظار SMS: <b>{s['waiting']:,}</b>\n"
        f"✅ تکمیل شده: <b>{s['completed']:,}</b>\n"
        f"💸 برگشتی: <b>{s['refunded']:,}</b>\n"
        "━━━━━━━━━━━━━━━━━━\n"
        f"💰 مجموع موجودی کاربران: <b>{int(s['total_balance']):,}</b> تومان\n"
        f"⬆️ مجموع شارژها: <b>{int(s['total_deposit']):,}</b> تومان\n"
        f"⬇️ مجموع خریدها: <b>{int(s['total_spent']):,}</b> تومان\n"
        "━━━━━━━━━━━━━━━━━━\n"
        f"📅 سفارشات امروز: <b>{s['orders_today']:,}</b>\n"
        f"💵 درآمد امروز: <b>{int(s['revenue_today']):,}</b> تومان"
    )
    await callback.message.edit_text(text, reply_markup=back_admin_kb(), parse_mode="HTML")
    await callback.answer()


@router.callback_query(F.data == "adm_today")
async def admin_today(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("⛔️", show_alert=True)

    s = await get_global_stats()
    text = (
        "📈 <b>آمار امروز</b>\n"
        "━━━━━━━━━━━━━━━━━━\n"
        f"📦 سفارشات ثبت‌شده: <b>{s['orders_today']:,}</b>\n"
        f"💵 درآمد (بدون برگشتی): <b>{int(s['revenue_today']):,}</b> تومان\n"
        f"📩 سفارشات در انتظار SMS: <b>{s['waiting']:,}</b>"
    )
    await callback.message.edit_text(text, reply_markup=back_admin_kb(), parse_mode="HTML")
    await callback.answer()


# ==================== کاربران ====================

@router.callback_query(F.data == "adm_users")
async def admin_users(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("⛔️", show_alert=True)

    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT id, username, full_name, balance, orders_count, is_banned, created_at "
            "FROM users ORDER BY created_at DESC LIMIT 12"
        )
        rows = await cursor.fetchall()

    if not rows:
        await callback.message.edit_text("👥 هیچ کاربری وجود ندارد.", reply_markup=back_admin_kb())
        return await callback.answer()

    text = "👥 <b>آخرین ۱۲ کاربر</b>\n━━━━━━━━━━━━━━━━━━\n"
    buttons = []
    for u in rows:
        ban = "🚫" if u["is_banned"] else "✅"
        uname = f"@{u['username']}" if u["username"] else "—"
        text += (
            f"{ban} <code>{u['id']}</code> | {uname}\n"
            f"   💰 {int(u['balance']):,} | 📦 {u['orders_count']}\n"
        )
        buttons.append([
            InlineKeyboardButton(
                text=f"{u['id']} — {uname}",
                callback_data=f"adm_uview_{u['id']}"
            )
        ])
    buttons.append([InlineKeyboardButton(text="🔙 پنل", callback_data="adm_home")])
    await callback.message.edit_text(text, reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons), parse_mode="HTML")
    await callback.answer()


@router.callback_query(F.data.startswith("adm_uview_"))
async def admin_view_user(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("⛔️", show_alert=True)

    user_id = int(callback.data.replace("adm_uview_", ""))
    user = await get_user(user_id)
    if not user:
        return await callback.answer("کاربر یافت نشد", show_alert=True)

    text = (
        f"👤 <b>پروفایل کاربر</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"🆔 <code>{user['id']}</code>\n"
        f"👤 {user.get('full_name') or '—'}\n"
        f"🔗 @{user.get('username') or '—'}\n"
        f"🌐 زبان: {user.get('language', 'fa')}\n"
        f"💰 موجودی: <b>{int(user['balance']):,}</b> تومان\n"
        f"⬆️ شارژ کل: <b>{int(user.get('total_deposit') or 0):,}</b>\n"
        f"⬇️ خرید کل: <b>{int(user.get('total_spent') or 0):,}</b>\n"
        f"📦 تعداد سفارش: <b>{user.get('orders_count', 0)}</b>\n"
        f"🎁 دعوت‌ها: <b>{user.get('referral_count', 0)}</b>\n"
        f"💵 درآمد رفرال: <b>{int(user.get('referral_balance') or 0):,}</b>\n"
        f"🚫 مسدود: <b>{'بله' if user.get('is_banned') else 'خیر'}</b>\n"
        f"📅 عضویت: {fmt_time(user.get('created_at'))}\n"
        f"🕐 آخرین فعالیت: {fmt_time(user.get('last_active'))}"
    )
    await callback.message.edit_text(
        text,
        reply_markup=user_actions_kb(user_id, bool(user.get("is_banned"))),
        parse_mode="HTML"
    )
    await callback.answer()


# ==================== جستجو ====================

@router.callback_query(F.data == "adm_search")
async def admin_search_start(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        return await callback.answer("⛔️", show_alert=True)
    await state.set_state(AdminState.waiting_search)
    await callback.message.edit_text(
        "🔍 <b>جستجوی کاربر</b>\n\nآیدی عددی یا یوزرنیم را ارسال کنید:\n"
        "مثال: <code>123456789</code> یا <code>@username</code>\n\n"
        "(برای لغو /cancel)",
        reply_markup=back_admin_kb(),
        parse_mode="HTML"
    )
    await callback.answer()


@router.message(AdminState.waiting_search)
async def admin_search_process(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    if message.text and message.text.startswith("/cancel"):
        await state.clear()
        return await message.answer("❌ لغو شد.", reply_markup=main_admin_kb())

    user = await search_user(message.text.strip())
    await state.clear()
    if not user:
        return await message.answer("❌ کاربر یافت نشد.", reply_markup=back_admin_kb())

    text = (
        f"👤 <b>نتیجه جستجو</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"🆔 <code>{user['id']}</code>\n"
        f"👤 {user.get('full_name') or '—'}\n"
        f"🔗 @{user.get('username') or '—'}\n"
        f"💰 موجودی: <b>{int(user['balance']):,}</b>\n"
        f"📦 سفارشات: {user.get('orders_count', 0)}\n"
        f"🚫 مسدود: {'بله' if user.get('is_banned') else 'خیر'}"
    )
    await message.answer(
        text,
        reply_markup=user_actions_kb(user["id"], bool(user.get("is_banned"))),
        parse_mode="HTML"
    )


# ==================== تغییر موجودی (اصلاح‌شده + پشتیبانی username) ====================

@router.callback_query(F.data == "adm_balance")
async def admin_balance_start(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        return await callback.answer("⛔️", show_alert=True)
    await state.set_state(AdminState.waiting_balance_user)
    await callback.message.edit_text(
        "💰 <b>تغییر موجودی</b>\n\n"
        "آیدی عددی <b>یا</b> یوزرنیم کاربر را ارسال کنید:\n"
        "مثال: <code>123456789</code> یا <code>@username</code>\n\n"
        "(برای لغو /cancel)",
        reply_markup=back_admin_kb(),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("adm_ubal_"))
async def admin_balance_quick(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        return await callback.answer("⛔️", show_alert=True)
    user_id = int(callback.data.replace("adm_ubal_", ""))
    user = await get_user(user_id)
    if not user:
        return await callback.answer("یافت نشد", show_alert=True)
    await state.update_data(target_user_id=user_id)
    await state.set_state(AdminState.waiting_balance_amount)
    await callback.message.edit_text(
        f"💰 کاربر <code>{user_id}</code>\n"
        f"👤 @{user.get('username') or '—'}\n"
        f"موجودی فعلی: <b>{int(user['balance']):,}</b> تومان\n\n"
        f"مبلغ را بفرست:\n• مثبت = افزایش\n• منفی = کاهش\n\n"
        f"(برای لغو /cancel)",
        reply_markup=back_admin_kb(),
        parse_mode="HTML"
    )
    await callback.answer()


@router.message(AdminState.waiting_balance_user)
async def admin_balance_user(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    if message.text and message.text.strip().startswith("/cancel"):
        await state.clear()
        return await message.answer("❌ لغو شد.", reply_markup=main_admin_kb())

    user = await search_user(message.text.strip())
    if not user:
        return await message.answer(
            "❌ کاربر یافت نشد.\nآیدی عددی یا @username را دوباره بفرستید:"
        )
    await state.update_data(target_user_id=user["id"])
    await state.set_state(AdminState.waiting_balance_amount)
    await message.answer(
        f"💰 کاربر: <code>{user['id']}</code>\n"
        f"👤 @{user.get('username') or '—'} — {user.get('full_name') or ''}\n"
        f"موجودی فعلی: <b>{int(user['balance']):,}</b> تومان\n\n"
        f"مبلغ را بفرست (مثبت=افزایش / منفی=کاهش):",
        parse_mode="HTML"
    )


@router.message(AdminState.waiting_balance_amount)
async def admin_balance_amount(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    if message.text and message.text.strip().startswith("/cancel"):
        await state.clear()
        return await message.answer("❌ لغو شد.", reply_markup=main_admin_kb())

    try:
        amount = float(message.text.strip().replace(",", "").replace("،", ""))
    except ValueError:
        return await message.answer("❌ مبلغ نامعتبر. فقط عدد بفرستید:")

    if abs(amount) > 50_000_000:
        return await message.answer("❌ سقف هر عملیات ۵۰ میلیون تومان است.")

    if amount == 0:
        return await message.answer("❌ مبلغ صفر مجاز نیست.")

    data = await state.get_data()
    user_id = data.get("target_user_id")
    if not user_id:
        await state.clear()
        return await message.answer(
            "❌ کاربر هدف مشخص نیست. از اول شروع کنید.",
            reply_markup=main_admin_kb(),
        )

    user = await get_user(user_id)
    if not user:
        await state.clear()
        return await message.answer("❌ کاربر یافت نشد.", reply_markup=main_admin_kb())

    success = await update_balance(
        user_id=user_id,
        amount=amount,
        tx_type="admin_adjust",
        description=f"تغییر توسط ادمین {message.from_user.id}",
    )
    await state.clear()

    if not success:
        return await message.answer(
            "❌ عملیات ناموفق (موجودی کافی نیست یا خطای دیتابیس).",
            reply_markup=main_admin_kb(),
        )

    new_user = await get_user(user_id)
    sign = "+" if amount > 0 else ""
    text = (
        f"✅ موجودی به‌روز شد\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"👤 <code>{user_id}</code> @{user.get('username') or '—'}\n"
        f"💵 تغییر: <b>{sign}{int(amount):,}</b> تومان\n"
        f"💰 موجودی جدید: <b>{int(new_user['balance']):,}</b> تومان"
    )
    await message.answer(text, reply_markup=main_admin_kb(), parse_mode="HTML")

    try:
        await message.bot.send_message(
            user_id,
            f"💰 موجودی حساب شما توسط پشتیبانی تغییر کرد.\n"
            f"مبلغ: <b>{sign}{int(amount):,}</b> تومان\n"
            f"موجودی فعلی: <b>{int(new_user['balance']):,}</b> تومان",
            parse_mode="HTML",
        )
    except Exception:
        pass


# ==================== بن / آنبن ====================

@router.callback_query(F.data == "adm_ban")
async def admin_ban_start(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        return await callback.answer("⛔️", show_alert=True)
    await state.set_state(AdminState.waiting_ban_user)
    await callback.message.edit_text(
        "🚫 آیدی عددی یا @username کاربر برای بن/آنبن را ارسال کنید:\n(برای لغو /cancel)",
        reply_markup=back_admin_kb()
    )
    await callback.answer()


@router.callback_query(F.data.startswith("adm_uban_"))
async def admin_ban_quick(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("⛔️", show_alert=True)
    user_id = int(callback.data.replace("adm_uban_", ""))
    user = await get_user(user_id)
    if not user:
        return await callback.answer("یافت نشد", show_alert=True)
    new_ban = not bool(user.get("is_banned"))
    await set_ban_status(user_id, new_ban)
    status = "مسدود شد 🚫" if new_ban else "آزاد شد ✅"
    await callback.message.edit_text(
        f"کاربر <code>{user_id}</code> {status}",
        reply_markup=user_actions_kb(user_id, new_ban),
        parse_mode="HTML"
    )
    try:
        if new_ban:
            await callback.bot.send_message(user_id, "🚫 حساب شما مسدود شده است.")
        else:
            await callback.bot.send_message(user_id, "✅ حساب شما آزاد شد.")
    except Exception:
        pass
    await callback.answer()


@router.message(AdminState.waiting_ban_user)
async def admin_ban_process(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    if message.text and message.text.strip().startswith("/cancel"):
        await state.clear()
        return await message.answer("❌ لغو شد.", reply_markup=main_admin_kb())

    user = await search_user(message.text.strip())
    await state.clear()
    if not user:
        return await message.answer("❌ یافت نشد.", reply_markup=main_admin_kb())
    user_id = user["id"]
    new_ban = not bool(user.get("is_banned"))
    await set_ban_status(user_id, new_ban)
    status = "مسدود شد 🚫" if new_ban else "آزاد شد ✅"
    await message.answer(
        f"کاربر <code>{user_id}</code> @{user.get('username') or '—'} {status}",
        reply_markup=main_admin_kb(),
        parse_mode="HTML",
    )
    try:
        if new_ban:
            await message.bot.send_message(user_id, "🚫 حساب شما مسدود شده است.")
        else:
            await message.bot.send_message(user_id, "✅ حساب شما آزاد شد.")
    except Exception:
        pass


# ==================== پیام به کاربر ====================

@router.callback_query(F.data == "adm_msg")
async def admin_msg_start(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        return await callback.answer("⛔️", show_alert=True)
    await state.set_state(AdminState.waiting_msg_user)
    await callback.message.edit_text(
        "💬 آیدی عددی یا @username کاربر را ارسال کنید:\n(برای لغو /cancel)",
        reply_markup=back_admin_kb(),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("adm_umsg_"))
async def admin_msg_quick(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        return await callback.answer("⛔️", show_alert=True)
    user_id = int(callback.data.replace("adm_umsg_", ""))
    await state.update_data(target_user_id=user_id)
    await state.set_state(AdminState.waiting_msg_text)
    await callback.message.edit_text(
        f"💬 پیام برای کاربر <code>{user_id}</code> را بنویسید:\n(متن یا عکس با کپشن)",
        reply_markup=back_admin_kb(),
        parse_mode="HTML"
    )
    await callback.answer()


@router.message(AdminState.waiting_msg_user)
async def admin_msg_user(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    if message.text and message.text.strip().startswith("/cancel"):
        await state.clear()
        return await message.answer("❌ لغو شد.", reply_markup=main_admin_kb())

    user = await search_user(message.text.strip())
    if not user:
        return await message.answer("❌ یافت نشد. آیدی یا @username را دوباره بفرستید:")
    await state.update_data(target_user_id=user["id"])
    await state.set_state(AdminState.waiting_msg_text)
    await message.answer(
        f"💬 پیام برای <code>{user['id']}</code> @{user.get('username') or '—'} را بنویسید:"
    )


@router.message(AdminState.waiting_msg_text)
async def admin_msg_send(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    data = await state.get_data()
    user_id = data.get("target_user_id")
    await state.clear()
    try:
        await message.copy_to(user_id)
        await message.answer("✅ پیام ارسال شد.", reply_markup=main_admin_kb())
    except Exception as e:
        await message.answer(f"❌ ارسال ناموفق: {e}", reply_markup=main_admin_kb())


# ==================== سفارشات کاربر ====================

@router.callback_query(F.data.startswith("adm_uord_"))
async def admin_user_orders(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("⛔️", show_alert=True)
    user_id = int(callback.data.replace("adm_uord_", ""))
    orders = await get_user_orders(user_id, limit=10)
    if not orders:
        return await callback.answer("سفارشی ندارد", show_alert=True)
    text = f"📦 <b>سفارشات کاربر {user_id}</b>\n━━━━━━━━━━━━━━━━━━\n"
    for o in orders:
        text += (
            f"#{o['id']} | {o.get('service_type')} | {o.get('phone') or '—'}\n"
            f"   💰 {int(o.get('price') or 0):,} | <code>{o.get('status')}</code>\n"
        )
    await callback.message.edit_text(text, reply_markup=back_admin_kb(), parse_mode="HTML")
    await callback.answer()


@router.callback_query(F.data.startswith("adm_utx_"))
async def admin_user_tx(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("⛔️", show_alert=True)
    user_id = int(callback.data.replace("adm_utx_", ""))
    txs = await get_user_transactions(user_id, limit=10)
    if not txs:
        return await callback.answer("تراکنشی ندارد", show_alert=True)
    text = f"📋 <b>تراکنش‌های کاربر {user_id}</b>\n━━━━━━━━━━━━━━━━━━\n"
    for t in txs:
        sign = "+" if t["amount"] > 0 else ""
        emoji = "🟢" if t["amount"] > 0 else "🔴"
        text += f"{emoji} {sign}{int(t['amount']):,} | {t.get('description') or t.get('type')}\n"
    await callback.message.edit_text(text, reply_markup=back_admin_kb(), parse_mode="HTML")
    await callback.answer()


# ==================== سفارشات ====================

@router.callback_query(F.data == "adm_orders")
async def admin_all_orders(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("⛔️", show_alert=True)
    orders = await get_orders_by_status(None, limit=12)
    await _show_orders_list(callback, orders, "📦 آخرین سفارشات")


@router.callback_query(F.data == "adm_waiting")
async def admin_waiting(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("⛔️", show_alert=True)
    orders = await get_waiting_sms_orders(15)
    await _show_orders_list(callback, orders, "📩 سفارشات در انتظار SMS")


@router.callback_query(F.data == "adm_orders_completed")
async def admin_completed(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("⛔️", show_alert=True)
    orders = await get_orders_by_status("completed", 12)
    await _show_orders_list(callback, orders, "✅ سفارشات تکمیل‌شده")


@router.callback_query(F.data == "adm_orders_refunded")
async def admin_refunded_list(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("⛔️", show_alert=True)
    orders = await get_orders_by_status("refunded", 12)
    await _show_orders_list(callback, orders, "💸 سفارشات برگشتی")


async def _show_orders_list(callback: CallbackQuery, orders, title: str):
    if not orders:
        await callback.message.edit_text(f"{title}\n\nموردی یافت نشد.", reply_markup=back_admin_kb())
        return await callback.answer()

    text = f"<b>{title}</b>\n━━━━━━━━━━━━━━━━━━\n"
    buttons = []
    for o in orders:
        text += (
            f"#{o['id']} | کاربر <code>{o['user_id']}</code>\n"
            f"   {o.get('service_type')} | {o.get('phone') or '—'}\n"
            f"   💰 {int(o.get('price') or 0):,} | <code>{o.get('status')}</code>\n\n"
        )
        buttons.append([
            InlineKeyboardButton(text=f"مدیریت #{o['id']}", callback_data=f"adm_oview_{o['id']}")
        ])
    buttons.append([InlineKeyboardButton(text="🔙 پنل", callback_data="adm_home")])
    await callback.message.edit_text(text, reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons), parse_mode="HTML")
    await callback.answer()


@router.callback_query(F.data.startswith("adm_oview_"))
async def admin_order_view(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("⛔️", show_alert=True)
    order_id = int(callback.data.replace("adm_oview_", ""))
    o = await get_order_by_id(order_id)
    if not o:
        return await callback.answer("یافت نشد", show_alert=True)

    text = (
        f"📦 <b>سفارش #{o['id']}</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"👤 کاربر: <code>{o['user_id']}</code>\n"
        f"📱 شماره: <code>{o.get('phone') or '—'}</code>\n"
        f"🆔 Activation: <code>{o.get('activation_id') or '—'}</code>\n"
        f"📡 سرویس: {o.get('service_type')}\n"
        f"🏢 منبع: {o.get('provider')}\n"
        f"💰 قیمت: <b>{int(o.get('price') or 0):,}</b>\n"
        f"📊 وضعیت: <code>{o.get('status')}</code>\n"
        f"📩 کد SMS: <code>{o.get('sms_code') or '—'}</code>\n"
        f"📅 ایجاد: {fmt_time(o.get('created_at'))}\n"
        f"🕐 آپدیت: {fmt_time(o.get('updated_at'))}"
    )
    await callback.message.edit_text(
        text,
        reply_markup=order_actions_kb(order_id, o.get("status", "")),
        parse_mode="HTML"
    )
    await callback.answer()


# ==================== ثبت کد SMS ====================

@router.callback_query(F.data.startswith("adm_setsms_"))
async def admin_set_sms_start(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        return await callback.answer("⛔️", show_alert=True)
    order_id = int(callback.data.replace("adm_setsms_", ""))
    await state.update_data(target_order_id=order_id)
    await state.set_state(AdminState.waiting_sms_code)
    await callback.message.edit_text(
        f"📩 کد SMS برای سفارش <b>#{order_id}</b> را ارسال کنید:",
        reply_markup=back_admin_kb(),
        parse_mode="HTML"
    )
    await callback.answer()


@router.message(AdminState.waiting_sms_code)
async def admin_set_sms_process(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    code = message.text.strip()
    data = await state.get_data()
    order_id = data.get("target_order_id")
    await state.clear()
    o = await get_order_by_id(order_id)
    if not o:
        return await message.answer("❌ سفارش یافت نشد.")
    await set_order_sms_code(order_id, code)
    await message.answer(
        f"✅ کد <code>{code}</code> برای سفارش #{order_id} ثبت شد.",
        reply_markup=main_admin_kb(),
        parse_mode="HTML"
    )
    try:
        await message.bot.send_message(
            o["user_id"],
            f"✅ کد تأیید سفارش #{order_id} دریافت شد:\n\n<code>{code}</code>\n\nشماره: <code>{o.get('phone')}</code>",
            parse_mode="HTML"
        )
    except Exception:
        pass


# ==================== لغو سفارش ====================

@router.callback_query(F.data.startswith("adm_cancelord_"))
async def admin_cancel_order(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("⛔️", show_alert=True)
    order_id = int(callback.data.replace("adm_cancelord_", ""))
    o = await get_order_by_id(order_id)
    if not o:
        return await callback.answer("یافت نشد", show_alert=True)
    await update_order_status(order_id, "canceled")
    await callback.message.edit_text(
        f"❌ سفارش #{order_id} لغو شد.",
        reply_markup=back_admin_kb()
    )
    try:
        await callback.bot.send_message(o["user_id"], f"❌ سفارش #{order_id} توسط پشتیبانی لغو شد.")
    except Exception:
        pass
    await callback.answer()


# ==================== بازگشت وجه ====================

@router.callback_query(F.data == "adm_refund")
async def admin_refund_start(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        return await callback.answer("⛔️", show_alert=True)
    await state.set_state(AdminState.waiting_refund_id)
    await callback.message.edit_text(
        "💸 شماره سفارش (Order ID) را برای بازگشت وجه ارسال کنید:",
        reply_markup=back_admin_kb()
    )
    await callback.answer()


@router.callback_query(F.data.startswith("adm_reford_"))
async def admin_refund_quick(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("⛔️", show_alert=True)
    order_id = int(callback.data.replace("adm_reford_", ""))
    ok = await refund_order(order_id, callback.from_user.id)
    if ok:
        o = await get_order_by_id(order_id)
        await callback.message.edit_text(
            f"✅ وجه سفارش #{order_id} به کاربر برگردانده شد.",
            reply_markup=back_admin_kb()
        )
        try:
            await callback.bot.send_message(
                o["user_id"],
                f"💸 مبلغ سفارش #{order_id} به موجودی شما بازگردانده شد."
            )
        except Exception:
            pass
    else:
        await callback.answer("امکان بازگشت وجود ندارد (قبلاً برگشت خورده یا لغو شده)", show_alert=True)
    await callback.answer()


@router.message(AdminState.waiting_refund_id)
async def admin_refund_process(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    try:
        order_id = int(message.text.strip())
    except ValueError:
        return await message.answer("❌ عدد نامعتبر.")
    await state.clear()
    ok = await refund_order(order_id, message.from_user.id)
    if ok:
        o = await get_order_by_id(order_id)
        await message.answer(f"✅ وجه سفارش #{order_id} برگشت داده شد.", reply_markup=main_admin_kb())
        try:
            await message.bot.send_message(o["user_id"], f"💸 مبلغ سفارش #{order_id} بازگردانده شد.")
        except Exception:
            pass
    else:
        await message.answer("❌ امکان بازگشت وجود ندارد.", reply_markup=main_admin_kb())


# ==================== مدیریت سفارش با ID ====================

@router.callback_query(F.data == "adm_manage_order")
async def admin_manage_order_start(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        return await callback.answer("⛔️", show_alert=True)
    await state.set_state(AdminState.waiting_order_id)
    await callback.message.edit_text(
        "🔎 شماره سفارش را ارسال کنید:",
        reply_markup=back_admin_kb()
    )
    await callback.answer()


@router.message(AdminState.waiting_order_id)
async def admin_manage_order_process(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    try:
        order_id = int(message.text.strip())
    except ValueError:
        return await message.answer("❌ عدد نامعتبر.")
    await state.clear()
    o = await get_order_by_id(order_id)
    if not o:
        return await message.answer("❌ سفارش یافت نشد.", reply_markup=main_admin_kb())

    text = (
        f"📦 <b>سفارش #{o['id']}</b>\n"
        f"👤 <code>{o['user_id']}</code> | 📱 <code>{o.get('phone') or '—'}</code>\n"
        f"💰 {int(o.get('price') or 0):,} | وضعیت: <code>{o.get('status')}</code>\n"
        f"📩 کد: <code>{o.get('sms_code') or '—'}</code>"
    )
    await message.answer(
        text,
        reply_markup=order_actions_kb(order_id, o.get("status", "")),
        parse_mode="HTML"
    )


# ==================== برترین‌ها ====================

@router.callback_query(F.data == "adm_top")
async def admin_top_menu(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("⛔️", show_alert=True)
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⬇️ بیشترین خرید", callback_data="adm_top_spent")],
        [InlineKeyboardButton(text="⬆️ بیشترین شارژ", callback_data="adm_top_deposit")],
        [InlineKeyboardButton(text="🎁 بیشترین دعوت", callback_data="adm_top_referral")],
        [InlineKeyboardButton(text="💰 بیشترین موجودی", callback_data="adm_top_balance")],
        [InlineKeyboardButton(text="🔙 پنل", callback_data="adm_home")],
    ])
    await callback.message.edit_text("🏆 <b>برترین کاربران</b>\nمعیار را انتخاب کنید:", reply_markup=kb, parse_mode="HTML")
    await callback.answer()


@router.callback_query(F.data.startswith("adm_top_"))
async def admin_top_list(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("⛔️", show_alert=True)
    by = callback.data.replace("adm_top_", "")
    if by not in ("spent", "deposit", "referral", "balance"):
        return await callback.answer()
    users = await get_top_users(by=by, limit=10)
    titles = {
        "spent": "⬇️ بیشترین خرید",
        "deposit": "⬆️ بیشترین شارژ",
        "referral": "🎁 بیشترین دعوت",
        "balance": "💰 بیشترین موجودی",
    }
    text = f"🏆 <b>{titles[by]}</b>\n━━━━━━━━━━━━━━━━━━\n"
    for i, u in enumerate(users, 1):
        uname = f"@{u['username']}" if u.get("username") else "—"
        if by == "spent":
            val = int(u.get("total_spent") or 0)
        elif by == "deposit":
            val = int(u.get("total_deposit") or 0)
        elif by == "referral":
            val = u.get("referral_count") or 0
        else:
            val = int(u.get("balance") or 0)
        text += f"{i}. <code>{u['id']}</code> {uname} — <b>{val:,}</b>\n"
    await callback.message.edit_text(text, reply_markup=back_admin_kb(), parse_mode="HTML")
    await callback.answer()


# ==================== تراکنش‌های اخیر ====================

@router.callback_query(F.data == "adm_tx")
async def admin_recent_tx(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("⛔️", show_alert=True)
    txs = await get_recent_transactions(15)
    if not txs:
        await callback.message.edit_text("تراکنشی وجود ندارد.", reply_markup=back_admin_kb())
        return await callback.answer()
    text = "📋 <b>آخرین تراکنش‌های سیستم</b>\n━━━━━━━━━━━━━━━━━━\n"
    for t in txs:
        sign = "+" if t["amount"] > 0 else ""
        emoji = "🟢" if t["amount"] > 0 else "🔴"
        text += (
            f"{emoji} <code>{t['user_id']}</code> | {sign}{int(t['amount']):,}\n"
            f"   {t.get('description') or t.get('type')}\n"
        )
    await callback.message.edit_text(text, reply_markup=back_admin_kb(), parse_mode="HTML")
    await callback.answer()


# ==================== پیام همگانی ====================

@router.callback_query(F.data == "adm_broadcast")
async def admin_broadcast_start(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        return await callback.answer("⛔️", show_alert=True)
    await state.set_state(AdminState.waiting_broadcast)
    await callback.message.edit_text(
        "📢 <b>پیام همگانی</b>\n\n"
        "پیام خود را ارسال کنید (متن یا عکس با کپشن).\n"
        "برای لغو /cancel بزنید.",
        reply_markup=back_admin_kb(),
        parse_mode="HTML"
    )
    await callback.answer()


@router.message(AdminState.waiting_broadcast)
async def admin_broadcast_send(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    if message.text and message.text.startswith("/cancel"):
        await state.clear()
        return await message.answer("❌ پیام همگانی لغو شد.", reply_markup=main_admin_kb())

    await state.clear()
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("SELECT id FROM users WHERE is_banned = 0")
        user_ids = [r[0] for r in await cursor.fetchall()]

    total = len(user_ids)
    status_msg = await message.answer(f"⏳ شروع ارسال به <b>{total:,}</b> کاربر...", parse_mode="HTML")

    success = failed = 0
    for i, uid in enumerate(user_ids, 1):
        try:
            await message.copy_to(uid)
            success += 1
        except Exception:
            failed += 1
        if i % 25 == 0:
            try:
                await status_msg.edit_text(
                    f"⏳ پیشرفت: {i}/{total}\n✅ {success} | ❌ {failed}",
                    parse_mode="HTML"
                )
            except Exception:
                pass

    await status_msg.edit_text(
        f"✅ <b>ارسال تمام شد</b>\n\nکل: {total:,}\nموفق: <b>{success:,}</b>\nناموفق: <b>{failed:,}</b>",
        parse_mode="HTML"
    )
    await message.answer("پنل ادمین:", reply_markup=main_admin_kb())

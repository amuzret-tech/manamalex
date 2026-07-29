"""ارسال گزارش خرید موفق به کانال لاگ"""
from __future__ import annotations

from datetime import datetime, timezone, timedelta
from typing import Optional

from aiogram import Bot

try:
    from config import BUY_LOG_CHANNEL
except ImportError:
    BUY_LOG_CHANNEL = None


def _mask_id(user_id: int) -> str:
    s = str(user_id)
    if len(s) <= 4:
        return s[0] + "***"
    return s[:4] + "****"


def _mask_phone(phone: str) -> str:
    p = str(phone or "").replace(" ", "")
    if len(p) <= 6:
        return p[:2] + "****"
    return p[:4] + "****" + p[-2:]


def _jalali_now() -> str:
    """تبدیل تقریبی میلادی → شمسی بدون کتابخانه خارجی"""
    # الگوریتم ساده (معتبر برای سال‌های نزدیک)
    try:
        tehran = timezone(timedelta(hours=3, minutes=30))
        g = datetime.now(tehran)
    except Exception:
        g = datetime.now()
    gy, gm, gd = g.year, g.month, g.day
    gh, gmin, gs = g.hour, g.minute, g.second

    g_d_m = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    if gy > 1600:
        gy2 = gy - 1600
        days = 365 * gy2 + (gy2 + 3) // 4 - (gy2 + 99) // 100 + (gy2 + 399) // 400
    else:
        gy2 = gy - 1029
        days = 365 * gy2 + (gy2 + 3) // 4
    days += g_d_m[gm - 1] + gd - 1
    if gm > 2 and ((gy % 4 == 0 and gy % 100 != 0) or (gy % 400 == 0)):
        days += 1
    # تقریبی جلالی
    jy = 979 + (33 * (days // 12053))
    days %= 12053
    jy += 4 * (days // 1461)
    days %= 1461
    if days > 365:
        jy += (days - 1) // 365
        days = (days - 1) % 365
    if days < 186:
        jm = 1 + days // 31
        jd = 1 + days % 31
    else:
        jm = 7 + (days - 186) // 30
        jd = 1 + (days - 186) % 30
    return f"{jy:04d}/{jm:02d}/{jd:02d} - {gh:02d}:{gmin:02d}:{gs:02d}"


def format_buy_log(
    *,
    country_name: str,
    flag: str,
    is_non_report: bool,
    user_id: int,
    phone: str,
    code: str,
    price: int,
    panel_tag: str = "#پنل_شماره_2",
) -> str:
    kind = "غیرریپورت" if is_non_report else "عادی"
    return (
        f"✅ #خرید جدید\n"
        f"کشور {country_name} {flag} {kind} ☑️ انجام شد.\n\n"
        f"🔢 {panel_tag}\n\n"
        f"👤 ID : {_mask_id(user_id)}\n"
        f"🔢 Number : {_mask_phone(phone)}\n"
        f"🔑 Code : {code}\n"
        f"⏳ Time : {_jalali_now()}\n"
        f"💰 Price : {int(price):,}"
    )


async def send_buy_log(bot: Bot, text: str, channel: Optional[str] = None) -> bool:
    """
    channel می‌تواند:
      - آیدی عددی: -100xxxxxxxxxx
      - یوزرنیم: @channelname
    """
    target = channel or BUY_LOG_CHANNEL
    if not target:
        return False
    try:
        # اگر رشته عددی بود به int
        if isinstance(target, str) and target.lstrip("-").isdigit():
            target = int(target)
        await bot.send_message(target, text)
        return True
    except Exception as e:
        print(f"buy_log send error: {e}")
        return False

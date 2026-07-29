import aiohttp
import time
from config import DEFAULT_DOLLAR_RATE

_cache = {
    "rate": None,
    "timestamp": 0
}

CACHE_DURATION = 6 * 60 * 60  # ۶ ساعت
FREE_MARKET_MULTIPLIER = 1.40


async def get_usd_to_toman() -> int:
    now = time.time()

    if _cache["rate"] and (now - _cache["timestamp"]) < CACHE_DURATION:
        remaining = int((CACHE_DURATION - (now - _cache["timestamp"])) / 60)
        print(f"♻️ استفاده از کش نرخ دلار: {_cache['rate']:,} تومان (معتبر تا {remaining} دقیقه دیگر)")
        return _cache["rate"]

    print("🔄 در حال دریافت نرخ جدید دلار از API جهانی...")

    try:
        async with aiohttp.ClientSession() as session:
            async with session.get("https://open.er-api.com/v6/latest/USD", timeout=10) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    irr = data.get("rates", {}).get("IRR")
                    if irr:
                        official = int(irr / 10)
                        free_rate = int(official * FREE_MARKET_MULTIPLIER)
                        print(f"✅ نرخ رسمی: {official:,} | نرخ تقریبی آزاد: {free_rate:,} تومان")

                        _cache["rate"] = free_rate
                        _cache["timestamp"] = now
                        print(f"💾 نرخ جدید ذخیره شد: {free_rate:,} تومان (معتبر تا ۶ ساعت)")
                        return free_rate
    except Exception as e:
        print(f"❌ Error Currency API: {e}")

    print(f"⚠️ استفاده از نرخ پیش‌فرض: {DEFAULT_DOLLAR_RATE:,}")
    return DEFAULT_DOLLAR_RATE


def format_price(amount: float, is_toman: bool = True) -> str:
    if is_toman:
        if amount < 1000:
            return f"{int(round(amount))}"
        rounded = round(amount / 1000) * 1000
        if rounded >= 1_000_000:
            return f"{rounded / 1_000_000:.1f} میلیون".replace(".0", "")
        if rounded >= 1000:
            return f"{int(rounded / 1000)} هزار"
        return f"{int(rounded)}"
    else:
        if amount < 0.01:
            return f"{amount:.4f}"
        elif amount < 1:
            return f"{amount:.3f}"
        else:
            return f"{amount:.2f}"
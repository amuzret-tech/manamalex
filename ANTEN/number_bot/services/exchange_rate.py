"""
نرخ دلار آزاد → تومان

منبع اصلی: GitHub rate-json (بازار آزاد، از خارج در دسترس)
  https://raw.githubusercontent.com/rate-json/default/main/data.json

پشتیبان: فایل محلی data/dollar_rate.json (دستور ادمین)
آخرین راه: DOLLAR_TO_TOMAN در config.py
"""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Optional

import aiohttp

from config import DOLLAR_TO_TOMAN

_CACHE_TTL = 600  # ۱۰ دقیقه
_RATE_FILE = Path(__file__).resolve().parent.parent / "data" / "dollar_rate.json"
_cache: dict = {"rate": None, "ts": 0.0, "source": ""}

# JSON عمومی روی GitHub — نرخ آزاد تومان
_GITHUB_URLS = (
    "https://raw.githubusercontent.com/rate-json/default/main/data.json",
    "https://cdn.jsdelivr.net/gh/rate-json/default@main/data.json",
)


def _ensure_dir():
    _RATE_FILE.parent.mkdir(parents=True, exist_ok=True)


def _normalize(value) -> Optional[float]:
    try:
        v = float(value)
    except (TypeError, ValueError):
        return None
    if v > 1_000_000:
        v = v / 10.0
    if 30_000 < v < 800_000:
        return v
    return None


def _load_saved_rate() -> Optional[float]:
    try:
        if _RATE_FILE.exists():
            data = json.loads(_RATE_FILE.read_text(encoding="utf-8"))
            return _normalize(data.get("rate"))
    except Exception:
        pass
    return None


def save_dollar_rate(rate: float, source: str = "admin") -> float:
    rate = float(rate)
    if rate < 1000:
        raise ValueError("نرخ نامعتبر")
    _ensure_dir()
    payload = {"rate": rate, "source": source, "updated_at": time.time()}
    _RATE_FILE.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    _cache["rate"] = rate
    _cache["ts"] = time.time()
    _cache["source"] = source
    print(f"💱 نرخ ذخیره شد: {rate:,.0f} تومان ({source})")
    return rate


async def _fetch_github(session: aiohttp.ClientSession) -> Optional[float]:
    """نرخ آزاد از GitHub / jsDelivr"""
    for url in _GITHUB_URLS:
        try:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=12)) as resp:
                if resp.status != 200:
                    continue
                text = await resp.text()
                data = json.loads(text)
                # {"values":{"USD":190200,...}}
                values = data.get("values") or data
                if isinstance(values, dict):
                    r = _normalize(values.get("USD") or values.get("usd"))
                    if r:
                        return r
                r = _normalize(data.get("USD") or data.get("usd") or data.get("rate"))
                if r:
                    return r
        except Exception as e:
            print(f"exchange_rate github [{url}]: {type(e).__name__}: {e}")
    return None


async def get_dollar_to_toman(force: bool = False) -> float:
    """
    اولویت:
      1) کش حافظه
      2) GitHub rate-json (دلار آزاد)
      3) فایل محلی (تنظیم ادمین)
      4) config DOLLAR_TO_TOMAN
    """
    now = time.time()
    if not force and _cache["rate"] and (now - _cache["ts"]) < _CACHE_TTL:
        return float(_cache["rate"])

    rate: Optional[float] = None
    source = "config"

    try:
        async with aiohttp.ClientSession(
            headers={"User-Agent": "Mozilla/5.0"},
        ) as session:
            rate = await _fetch_github(session)
            if rate:
                source = "github"
    except Exception as e:
        print(f"exchange_rate session: {type(e).__name__}: {e}")

    if not rate:
        saved = _load_saved_rate()
        if saved:
            rate, source = saved, "file"

    if not rate:
        rate = float(DOLLAR_TO_TOMAN)
        source = "config"

    _cache["rate"] = rate
    _cache["ts"] = now
    _cache["source"] = source
    print(f"💱 دلار آزاد: {rate:,.0f} تومان  (منبع: {source})")
    return rate


def get_cached_rate_info() -> dict:
    return {
        "rate": _cache.get("rate") or _load_saved_rate() or float(DOLLAR_TO_TOMAN),
        "source": _cache.get("source") or "config",
        "age_sec": int(time.time() - _cache["ts"]) if _cache.get("ts") else None,
    }


async def test_exchange_rate():
    print("=" * 44)
    print("تست نرخ دلار آزاد (GitHub)")
    print("=" * 44)
    rate = await get_dollar_to_toman(force=True)
    info = get_cached_rate_info()
    print(f"نرخ نهایی : {rate:,.0f} تومان")
    print(f"منبع      : {info['source']}")
    print(f"پیش‌فرض   : {float(DOLLAR_TO_TOMAN):,.0f}")
    if info["source"] == "github":
        print("✅ نرخ آزاد از GitHub گرفته شد")
    elif info["source"] == "file":
        print("✅ از فایل محلی ادمین")
    else:
        print("⚠️  از پیش‌فرض config استفاده شد")
    for usd in (0.2, 0.5, 1.0, 2.0):
        print(f"  ${usd:.1f} → {int(round(usd * rate)):,} تومان (بدون سود)")
    print("=" * 44)
    return rate

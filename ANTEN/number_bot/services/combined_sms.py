"""
Grizzly SMS API client — full version with:
- multi-language country/service names
- complete flag map
- zero-stock countries filtered out
- price tiers as quality levels (1=best/expensive … 4=cheapest)
- default quality = 3
- report / non-report via price-tier heuristic
"""
import asyncio
import json
import time
from typing import Optional

import aiohttp

from config import GRIZZLY_API_KEY, PROFIT_MARGIN, DOLLAR_TO_TOMAN
from services.exchange_rate import get_dollar_to_toman, get_cached_rate_info

BASE_URL = "https://api.grizzlysms.com/stubs/handler_api.php"

# ---------- کش ۶ ساعته قیمت/کشور ----------
CACHE_TTL = 6 * 60 * 60  # ۶ ساعت
_prices_cache: dict = {}       # service -> {"ts": float, "data": dict}
_countries_cache: dict = {}    # lang -> {"ts": float, "data": dict}
_cache_lock = asyncio.Lock()


def _cache_valid(entry: dict) -> bool:
    return bool(entry) and (time.time() - entry.get("ts", 0)) < CACHE_TTL

# پرچم بر اساس id (sms-activate / grizzly)
FLAG_BY_ID = {
    "0": "🇷🇺", "1": "🇺🇦", "2": "🇰🇿", "3": "🇨🇳", "4": "🇵🇭", "5": "🇲🇲",
    "6": "🇮🇩", "7": "🇲🇾", "8": "🇰🇪", "9": "🇹🇿", "10": "🇻🇳", "11": "🇰🇬",
    "12": "🇺🇸", "13": "🇮🇱", "14": "🇭🇰", "15": "🇵🇱", "16": "🇬🇧", "17": "🇲🇬",
    "18": "🇨🇩", "19": "🇳🇬", "20": "🇲🇴", "21": "🇪🇬", "22": "🇮🇳", "23": "🇮🇪",
    "24": "🇰🇭", "25": "🇱🇦", "26": "🇭🇹", "27": "🇨🇮", "28": "🇬🇲", "29": "🇷🇸",
    "30": "🇾🇪", "31": "🇿🇦", "32": "🇷🇴", "33": "🇨🇴", "34": "🇪🇪", "35": "🇦🇿",
    "36": "🇨🇦", "37": "🇲🇦", "38": "🇬🇭", "39": "🇦🇷", "40": "🇺🇿", "41": "🇨🇲",
    "42": "🇹🇩", "43": "🇩🇪", "44": "🇱🇹", "45": "🇭🇷", "46": "🇸🇪", "47": "🇮🇶",
    "48": "🇳🇱", "49": "🇱🇻", "50": "🇦🇹", "51": "🇧🇾", "52": "🇹🇭", "53": "🇸🇦",
    "54": "🇲🇽", "55": "🇹🇼", "56": "🇪🇸", "57": "🇮🇷", "58": "🇩🇿", "59": "🇸🇮",
    "60": "🇧🇩", "61": "🇸🇳", "62": "🇹🇷", "63": "🇨🇿", "64": "🇱🇰", "65": "🇵🇪",
    "66": "🇵🇰", "67": "🇳🇿", "68": "🇬🇳", "69": "🇲🇱", "70": "🇻🇪", "71": "🇪🇹",
    "72": "🇲🇳", "73": "🇧🇷", "74": "🇦🇫", "75": "🇺🇬", "76": "🇦🇴", "77": "🇨🇾",
    "78": "🇫🇷", "79": "🇵🇬", "80": "🇲🇿", "81": "🇳🇵", "82": "🇧🇪", "83": "🇧🇬",
    "84": "🇭🇺", "85": "🇲🇩", "86": "🇮🇹", "87": "🇵🇾", "88": "🇭🇳", "89": "🇹🇳",
    "90": "🇳🇮", "91": "🇹🇱", "92": "🇧🇴", "93": "🇨🇷", "94": "🇬🇹", "95": "🇦🇪",
    "96": "🇿🇼", "97": "🇵🇷", "98": "🇸🇩", "99": "🇹🇬", "100": "🇰🇼", "101": "🇸🇻",
    "102": "🇱🇾", "103": "🇯🇲", "104": "🇹🇹", "105": "🇪🇨", "106": "🇸🇿",
    "107": "🇴🇲", "108": "🇧🇦", "109": "🇩🇴", "110": "🇸🇾", "111": "🇶🇦",
    "112": "🇵🇦", "113": "🇨🇺", "114": "🇵🇹", "115": "🇵🇸", "116": "🇬🇦",
    "117": "🇦🇺", "118": "🇲🇺", "119": "🇧🇹", "120": "🇲🇻", "121": "🇳🇨",
    "122": "🇨🇻", "123": "🇺🇸", "124": "🇧🇸", "125": "🇧🇧", "126": "🇦🇬",
    "127": "🇱🇨", "128": "🇬🇪", "129": "🇬🇷", "130": "🇸🇷", "131": "🇱🇧",
    "132": "🇬🇾", "133": "🇭🇷", "134": "🇧🇯", "135": "🇸🇴", "136": "🇿🇼",
    "137": "🇦🇲", "138": "🇲🇳", "139": "🇦🇸", "140": "🇦🇼", "141": "🇫🇮",
    "142": "🇱🇺", "143": "🇸🇨", "144": "🇲🇨", "145": "🇧🇭", "146": "🇲🇰",
    "147": "🇲🇪", "148": "🇽🇰", "149": "🇮🇸", "150": "🇲🇹", "151": "🇦🇩",
    "152": "🇱🇮", "153": "🇸🇲", "154": "🇻🇦", "155": "🇦🇱", "156": "🇧🇳",
    "157": "🇫🇯", "158": "🇨🇬", "159": "🇩🇯", "160": "🇪🇷", "161": "🇲🇼",
    "162": "🇳🇦", "163": "🇳🇴", "164": "🇳🇪", "165": "🇷🇼", "166": "🇸🇰",
    "167": "🇸🇮", "168": "🇸🇸", "169": "🇹🇯", "170": "🇹🇲", "171": "🇺🇬",
    "172": "🇿🇲", "173": "🇿🇼", "174": "🇻🇪", "175": "🇦🇺", "176": "🇳🇿",
    "177": "🇫🇯", "178": "🇵🇬", "179": "🇸🇧", "180": "🇻🇺", "181": "🇼🇸",
    "182": "🇹🇴", "183": "🇫🇲", "184": "🇵🇼", "185": "🇲🇭", "186": "🇰🇮",
    "187": "🇺🇸", "188": "🇨🇦", "189": "🇲🇽", "190": "🇬🇹", "191": "🇧🇿",
    "192": "🇸🇻", "193": "🇭🇳", "194": "🇳🇮", "195": "🇨🇷", "196": "🇵🇦",
    "197": "🇭🇹", "198": "🇩🇴", "199": "🇨🇺", "200": "🇯🇲",
    # مناطق خاص که گاهی id بالاتر دارند
    "201": "🇬🇱", "202": "🇬🇮", "203": "🇯🇪", "204": "🇬🇬", "205": "🇮🇲",
    "206": "🇫🇴", "207": "🇦🇽", "208": "🇧🇷", "209": "🇨🇭", "210": "🇩🇰",
}

# تشخیص پرچم از روی نام انگلیسی/فارسی (برای idهای ناشناخته)
FLAG_BY_NAME = {
    "iran": "🇮🇷", "ایران": "🇮🇷",
    "greenland": "🇬🇱", "گرینلند": "🇬🇱",
    "gibraltar": "🇬🇮", "جبل الطارق": "🇬🇮", "جبل‌الطارق": "🇬🇮",
    "switzerland": "🇨🇭", "سوئیس": "🇨🇭",
    "denmark": "🇩🇰", "دانمارک": "🇩🇰",
    "jersey": "🇯🇪", "guernsey": "🇬🇬", "isle of man": "🇮🇲",
    "faroe": "🇫🇴", "آندور": "🇦🇩", "andorra": "🇦🇩",
    "usa": "🇺🇸", "united states": "🇺🇸", "america": "🇺🇸", "آمریکا": "🇺🇸",
    "uk": "🇬🇧", "united kingdom": "🇬🇧", "england": "🇬🇧", "انگلستان": "🇬🇧",
    "russia": "🇷🇺", "روسیه": "🇷🇺", "ukraine": "🇺🇦", "اوکراین": "🇺🇦",
    "germany": "🇩🇪", "آلمان": "🇩🇪", "france": "🇫🇷", "فرانسه": "🇫🇷",
    "turkey": "🇹🇷", "turkiye": "🇹🇷", "ترکیه": "🇹🇷",
    "china": "🇨🇳", "چین": "🇨🇳", "india": "🇮🇳", "هند": "🇮🇳",
    "japan": "🇯🇵", "ژاپن": "🇯🇵", "korea": "🇰🇷", "کره": "🇰🇷",
    "brazil": "🇧🇷", "برزیل": "🇧🇷", "mexico": "🇲🇽", "مکزیک": "🇲🇽",
    "canada": "🇨🇦", "کانادا": "🇨🇦", "australia": "🇦🇺", "استرالیا": "🇦🇺",
    "spain": "🇪🇸", "اسپانیا": "🇪🇸", "italy": "🇮🇹", "ایتالیا": "🇮🇹",
    "netherlands": "🇳🇱", "هلند": "🇳🇱", "belgium": "🇧🇪", "بلژیک": "🇧🇪",
    "poland": "🇵🇱", "لهستان": "🇵🇱", "sweden": "🇸🇪", "سوئد": "🇸🇪",
    "norway": "🇳🇴", "نروژ": "🇳🇴", "finland": "🇫🇮", "فنلاند": "🇫🇮",
    "greece": "🇬🇷", "یونان": "🇬🇷", "portugal": "🇵🇹", "پرتغال": "🇵🇹",
    "romania": "🇷🇴", "رومانی": "🇷🇴", "hungary": "🇭🇺", "مجارستان": "🇭🇺",
    "czech": "🇨🇿", "جمهوری چک": "🇨🇿", "slovakia": "🇸🇰", "اسلواکی": "🇸🇰",
    "bulgaria": "🇧🇬", "بلغارستان": "🇧🇬", "serbia": "🇷🇸", "صربستان": "🇷🇸",
    "croatia": "🇭🇷", "کرواسی": "🇭🇷", "slovenia": "🇸🇮", "اسلوونی": "🇸🇮",
    "bosnia": "🇧🇦", "بوسنی": "🇧🇦", "albania": "🇦🇱", "آلبانی": "🇦🇱",
    "georgia": "🇬🇪", "گرجستان": "🇬🇪", "armenia": "🇦🇲", "ارمنستان": "🇦🇲",
    "azerbaijan": "🇦🇿", "آذربایجان": "🇦🇿", "kazakhstan": "🇰🇿", "قزاقستان": "🇰🇿",
    "uzbekistan": "🇺🇿", "ازبکستان": "🇺🇿", "tajikistan": "🇹🇯", "تاجیکستان": "🇹🇯",
    "turkmenistan": "🇹🇲", "ترکمنستان": "🇹🇲", "kyrgyzstan": "🇰🇬", "قرقیزستان": "🇰🇬",
    "pakistan": "🇵🇰", "پاکستان": "🇵🇰", "afghanistan": "🇦🇫", "افغانستان": "🇦🇫",
    "bangladesh": "🇧🇩", "بنگلادش": "🇧🇩", "nepal": "🇳🇵", "نپال": "🇳🇵",
    "sri lanka": "🇱🇰", "سری‌لانکا": "🇱🇰", "myanmar": "🇲🇲", "میانمار": "🇲🇲",
    "thailand": "🇹🇭", "تایلند": "🇹🇭", "vietnam": "🇻🇳", "ویتنام": "🇻🇳",
    "cambodia": "🇰🇭", "کامبوج": "🇰🇭", "laos": "🇱🇦", "لائوس": "🇱🇦",
    "malaysia": "🇲🇾", "مالزی": "🇲🇾", "indonesia": "🇮🇩", "اندونزی": "🇮🇩",
    "philippines": "🇵🇭", "فیلیپین": "🇵🇭", "singapore": "🇸🇬", "سنگاپور": "🇸🇬",
    "taiwan": "🇹🇼", "تایوان": "🇹🇼", "hong kong": "🇭🇰", "هنگ‌کنگ": "🇭🇰",
    "macao": "🇲🇴", "macau": "🇲🇴", "ماکائو": "🇲🇴",
    "saudi": "🇸🇦", "عربستان": "🇸🇦", "uae": "🇦🇪", "emirates": "🇦🇪", "امارات": "🇦🇪",
    "qatar": "🇶🇦", "قطر": "🇶🇦", "kuwait": "🇰🇼", "کویت": "🇰🇼",
    "bahrain": "🇧🇭", "بحرین": "🇧🇭", "oman": "🇴🇲", "عمان": "🇴🇲",
    "iraq": "🇮🇶", "عراق": "🇮🇶", "syria": "🇸🇾", "سوریه": "🇸🇾",
    "lebanon": "🇱🇧", "لبنان": "🇱🇧", "jordan": "🇯🇴", "اردن": "🇯🇴",
    "palestine": "🇵🇸", "فلسطین": "🇵🇸", "israel": "🇮🇱", "اسرائیل": "🇮🇱",
    "yemen": "🇾🇪", "یمن": "🇾🇪", "egypt": "🇪🇬", "مصر": "🇪🇬",
    "morocco": "🇲🇦", "مراکش": "🇲🇦", "algeria": "🇩🇿", "الجزایر": "🇩🇿",
    "tunisia": "🇹🇳", "تونس": "🇹🇳", "libya": "🇱🇾", "لیبی": "🇱🇾",
    "sudan": "🇸🇩", "سودان": "🇸🇩", "ethiopia": "🇪🇹", "اتیوپی": "🇪🇹",
    "kenya": "🇰🇪", "کنیا": "🇰🇪", "nigeria": "🇳🇬", "نیجریه": "🇳🇬",
    "ghana": "🇬🇭", "غنا": "🇬🇭", "south africa": "🇿🇦", "آفریقای جنوبی": "🇿🇦",
    "cameroon": "🇨🇲", "کامرون": "🇨🇲", "senegal": "🇸🇳", "سنگال": "🇸🇳",
    "ivory coast": "🇨🇮", "cote d'ivoire": "🇨🇮", "ساحل عاج": "🇨🇮",
    "madagascar": "🇲🇬", "ماداگاسکار": "🇲🇬", "mozambique": "🇲🇿",
    "angola": "🇦🇴", "آنگولا": "🇦🇴", "uganda": "🇺🇬", "اوگاندا": "🇺🇬",
    "tanzania": "🇹🇿", "تانزانیا": "🇹🇿", "rwanda": "🇷🇼", "رواندا": "🇷🇼",
    "congo": "🇨🇩", "کنگو": "🇨🇩", "zambia": "🇿🇲", "زامبیا": "🇿🇲",
    "zimbabwe": "🇿🇼", "زیمبابوه": "🇿🇼", "somalia": "🇸🇴", "سومالی": "🇸🇴",
    "colombia": "🇨🇴", "کلمبیا": "🇨🇴", "argentina": "🇦🇷", "آرژانتین": "🇦🇷",
    "chile": "🇨🇱", "شیلی": "🇨🇱", "peru": "🇵🇪", "پرو": "🇵🇪",
    "venezuela": "🇻🇪", "ونزوئلا": "🇻🇪", "ecuador": "🇪🇨", "اکوادور": "🇪🇨",
    "bolivia": "🇧🇴", "بولیوی": "🇧🇴", "paraguay": "🇵🇾", "پاراگوئه": "🇵🇾",
    "uruguay": "🇺🇾", "اروگوئه": "🇺🇾", "cuba": "🇨🇺", "کوبا": "🇨🇺",
    "jamaica": "🇯🇲", "جامائیکا": "🇯🇲", "haiti": "🇭🇹", "هائیتی": "🇭🇹",
    "dominican": "🇩🇴", "دومینیکن": "🇩🇴", "panama": "🇵🇦", "پاناما": "🇵🇦",
    "costa rica": "🇨🇷", "کاستاریکا": "🇨🇷", "guatemala": "🇬🇹", "گواتمالا": "🇬🇹",
    "honduras": "🇭🇳", "هندوراس": "🇭🇳", "nicaragua": "🇳🇮", "نیکاراگوئه": "🇳🇮",
    "el salvador": "🇸🇻", "السالوادور": "🇸🇻", "puerto rico": "🇵🇷", "پورتوریکو": "🇵🇷",
    "new zealand": "🇳🇿", "نیوزیلند": "🇳🇿", "fiji": "🇫🇯",
    "cyprus": "🇨🇾", "قبرس": "🇨🇾", "malta": "🇲🇹", "مالت": "🇲🇹",
    "iceland": "🇮🇸", "ایسلند": "🇮🇸", "ireland": "🇮🇪", "ایرلند": "🇮🇪",
    "estonia": "🇪🇪", "استونی": "🇪🇪", "latvia": "🇱🇻", "لتونی": "🇱🇻",
    "lithuania": "🇱🇹", "لیتوانی": "🇱🇹", "belarus": "🇧🇾", "بلاروس": "🇧🇾",
    "moldova": "🇲🇩", "مولداوی": "🇲🇩", "austria": "🇦🇹", "اتریش": "🇦🇹",
    "luxembourg": "🇱🇺", "لوکزامبورگ": "🇱🇺", "monaco": "🇲🇨", "موناکو": "🇲🇨",
    "montenegro": "🇲🇪", "مونته‌نگرو": "🇲🇪", "macedonia": "🇲🇰", "مقدونیه": "🇲🇰",
    "kosovo": "🇽🇰", "کوزوو": "🇽🇰", "mongolia": "🇲🇳", "مغولستان": "🇲🇳",
    "bhutan": "🇧🇹", "بوتان": "🇧🇹", "maldives": "🇲🇻", "مالدیو": "🇲🇻",
    "mauritius": "🇲🇺", "موریس": "🇲🇺", "seychelles": "🇸🇨", "سیشل": "🇸🇨",
    "brunei": "🇧🇳", "برونئی": "🇧🇳", "timor": "🇹🇱",
    "jordan": "🇯🇴", "kuwait": "🇰🇼", "oman": "🇴🇲",
}

# نام فارسی کامل کشورها
FA_NAMES = {
    "0": "روسیه", "1": "اوکراین", "2": "قزاقستان", "3": "چین", "4": "فیلیپین",
    "5": "میانمار", "6": "اندونزی", "7": "مالزی", "8": "کنیا", "9": "تانزانیا",
    "10": "ویتنام", "11": "قرقیزستان", "12": "آمریکا", "13": "اسرائیل", "14": "هنگ‌کنگ",
    "15": "لهستان", "16": "انگلستان", "17": "ماداگاسکار", "18": "کنگو (دموکراتیک)", "19": "نیجریه",
    "20": "ماکائو", "21": "مصر", "22": "هند", "23": "ایرلند", "24": "کامبوج",
    "25": "لائوس", "26": "هائیتی", "27": "ساحل عاج", "28": "گامبیا", "29": "صربستان",
    "30": "یمن", "31": "آفریقای جنوبی", "32": "رومانی", "33": "کلمبیا", "34": "استونی",
    "35": "آذربایجان", "36": "کانادا", "37": "مراکش", "38": "غنا", "39": "آرژانتین",
    "40": "ازبکستان", "41": "کامرون", "42": "چاد", "43": "آلمان", "44": "لیتوانی",
    "45": "کرواسی", "46": "سوئد", "47": "عراق", "48": "هلند", "49": "لتونی",
    "50": "اتریش", "51": "بلاروس", "52": "تایلند", "53": "عربستان سعودی", "54": "مکزیک",
    "55": "تایوان", "56": "اسپانیا", "57": "ایران", "58": "الجزایر", "59": "اسلوونی",
    "60": "بنگلادش", "61": "سنگال", "62": "ترکیه", "63": "جمهوری چک", "64": "سری‌لانکا",
    "65": "پرو", "66": "پاکستان", "67": "نیوزیلند", "68": "گینه", "69": "مالی",
    "70": "ونزوئلا", "71": "اتیوپی", "72": "مغولستان", "73": "برزیل", "74": "افغانستان",
    "75": "اوگاندا", "76": "آنگولا", "77": "قبرس", "78": "فرانسه", "79": "پاپوآ گینه نو",
    "80": "موزامبیک", "81": "نپال", "82": "بلژیک", "83": "بلغارستان", "84": "مجارستان",
    "85": "مولداوی", "86": "ایتالیا", "87": "پاراگوئه", "88": "هندوراس", "89": "تونس",
    "90": "نیکاراگوئه", "91": "تیمور شرقی", "92": "بولیوی", "93": "کاستاریکا", "94": "گواتمالا",
    "95": "امارات متحده عربی", "96": "زیمبابوه", "97": "پورتوریکو", "98": "سودان", "99": "توگو",
    "100": "کویت", "101": "السالوادور", "102": "لیبی", "103": "جامائیکا", "104": "ترینیداد و توباگو",
    "105": "اکوادور", "106": "اسواتینی", "107": "عمان", "108": "بوسنی و هرزگوین",
    "109": "جمهوری دومینیکن", "110": "سوریه", "111": "قطر", "112": "پاناما", "113": "کوبا",
    "114": "پرتغال", "115": "فلسطین", "116": "گابن", "117": "استرالیا", "118": "موریس",
    "119": "بوتان", "120": "مالدیو", "121": "کالدونیای جدید", "122": "کیپ ورد",
    "123": "آمریکا", "124": "باهاما", "125": "باربادوس", "126": "آنتیگوا و باربودا",
    "127": "سنت لوسیا", "128": "گرجستان", "129": "یونان", "130": "سورینام",
    "131": "لبنان", "132": "گویان", "133": "کرواسی", "134": "بنین", "135": "سومالی",
    "136": "زیمبابوه", "137": "ارمنستان", "138": "مغولستان", "139": "ساموآی آمریکا",
    "140": "آروبا", "141": "فنلاند", "142": "لوکزامبورگ", "143": "سیشل", "144": "موناکو",
    "145": "بحرین", "146": "مقدونیه شمالی", "147": "مونته‌نگرو", "148": "کوزوو",
    "149": "ایسلند", "150": "مالت", "151": "آندورا", "152": "لیختن‌اشتاین",
    "153": "سان مارینو", "154": "واتیکان", "155": "آلبانی", "156": "برونئی",
    "157": "فیجی", "158": "کنگو", "159": "جیبوتی", "160": "اریتره", "161": "مالاوی",
    "162": "نامیبیا", "163": "نروژ", "164": "نیجر", "165": "رواندا", "166": "اسلواکی",
    "167": "اسلوونی", "168": "سودان جنوبی", "169": "تاجیکستان", "170": "ترکمنستان",
    "171": "اوگاندا", "172": "زامبیا", "173": "زیمبابوه", "174": "ونزوئلا",
    "175": "استرالیا", "176": "نیوزیلند", "177": "فیجی", "178": "پاپوآ گینه نو",
    "179": "جزایر سلیمان", "180": "وانواتو", "181": "ساموآ", "182": "تونگا",
    "183": "میکرونزی", "184": "پالائو", "185": "جزایر مارشال", "186": "کیریباتی",
    "187": "آمریکا", "188": "کانادا", "189": "مکزیک", "190": "گواتمالا",
    "191": "بلیز", "192": "السالوادور", "193": "هندوراس", "194": "نیکاراگوئه",
    "195": "کاستاریکا", "196": "پاناما", "197": "هائیتی", "198": "جمهوری دومینیکن",
    "199": "کوبا", "200": "جامائیکا",
    "201": "گرینلند", "202": "جبل‌الطارق", "203": "جرزی", "204": "گرنزی",
    "205": "جزیره من", "206": "جزایر فارو", "207": "جزایر آلاند",
    "208": "برزیل", "209": "سوئیس", "210": "دانمارک",
}


def resolve_flag(cid: str, name: str = "") -> str:
    """پرچم از id، وگرنه از نام کشور"""
    cid = str(cid)
    f = FLAG_BY_ID.get(cid)
    if f and f != "🏳️":
        return f
    n = (name or "").strip().lower()
    if n:
        for key, flag in FLAG_BY_NAME.items():
            if key in n or n in key:
                return flag
    return "🏳️"


def resolve_fa_name(cid: str, api_name: str = "") -> str:
    """نام فارسی اولویت با FA_NAMES"""
    cid = str(cid)
    if cid in FA_NAMES:
        return FA_NAMES[cid]
    return api_name or f"#{cid}"

# کیفیت داخلی: 1=گران‌ترین/بهترین … 4=ارزان‌ترین
# حالت عادی = کیفیت 3 | غیرریپورت = کیفیت 2
DEFAULT_QUALITY = 3
MAX_QUALITY = 4
NON_REPORT_QUALITY = 2
# اگر فقط یک لایه قیمت بود، غیرریپورت با این ضریب گران‌تر حساب می‌شود
NON_REPORT_MARKUP = 1.25

# فقط جزایر خیلی کوچک حذف؛ جبل‌الطارق و کشورهای معروف می‌مانند
OBSCURE_COUNTRY_IDS = frozenset({
    "139",  # American Samoa
    "181",  # Samoa
    "182",  # Tonga
    "183",  # Micronesia
    "184",  # Palau
    "185",  # Marshall Islands
    "186",  # Kiribati
    "179",  # Solomon Islands
    "180",  # Vanuatu
    "152",  # Liechtenstein
    "153",  # San Marino
    "154",  # Vatican
    "203",  # Jersey
    "204",  # Guernsey
    "205",  # Isle of Man
    "206",  # Faroe
    "207",  # Aland
})
OBSCURE_NAME_KEYWORDS = (
    "samoa", "tonga", "kiribati", "palau", "vanuatu", "solomon",
    "micronesia", "marshall", "tuvalu", "nauru",
    "liechtenstein", "san marino", "vatican",
    "guernsey", "jersey", "isle of man", "faroe", "aland",
    "american samoa", "sint maarten", "saint martin",
    "ساموآ", "تونگا", "لیختن‌اشتاین", "لیختن اشتاین",
    "واتیکان", "پالائو", "کیریباتی", "وانواتو",
)


async def _get(params: dict):
    if not GRIZZLY_API_KEY:
        raise RuntimeError("GRIZZLY_API_KEY تنظیم نشده")
    params = {"api_key": GRIZZLY_API_KEY, **params}
    async with aiohttp.ClientSession() as session:
        async with session.get(
            BASE_URL,
            params=params,
            timeout=aiohttp.ClientTimeout(total=45),
        ) as resp:
            text = await resp.text()
            t = text.strip()
            if t.startswith("{") or t.startswith("["):
                return json.loads(t)
            return t


def _pick_name(info: dict, lang: str, cid: str = "") -> str:
    if not isinstance(info, dict):
        return str(info)
    lang = (lang or "fa").lower()
    if lang == "ru":
        name = (
            info.get("rus") or info.get("ru") or info.get("eng")
            or info.get("en") or info.get("name")
        )
    elif lang == "fa":
        name = FA_NAMES.get(str(cid)) or (
            info.get("eng") or info.get("en") or info.get("name")
            or info.get("rus") or info.get("ru")
        )
    else:
        name = (
            info.get("eng") or info.get("en") or info.get("name")
            or info.get("rus") or info.get("ru")
        )
    return str(name) if name else f"#{cid}"


def _usd_to_toman(cost_usd: float, rate: float = None) -> int:
    """دلار × سود × نرخ تومان (نرخ از API خارجی یا پیش‌فرض)"""
    try:
        if rate is None:
            info = get_cached_rate_info()
            rate = float(info["rate"] or DOLLAR_TO_TOMAN)
        return int(round(float(cost_usd) * float(PROFIT_MARGIN) * float(rate)))
    except Exception:
        return 0


def _extract_tiers(info) -> list:
    """
    استخراج لایه‌های قیمت از پاسخ getPrices گریزلی (سازگار با sms-activate).

    ساختار رایج:
      {"cost": 0.5, "count": 100, "freePriceMap": {"0.5": 40, "1.0": 20, "2.0": 5}}

    freePriceMap = قیمت → تعداد موجود
    هر کلید یک «سطح کیفیت/قیمت» است (در پنل وب گاهی ۱..۴ نشان داده می‌شود).
    """
    tiers = []
    if not isinstance(info, dict):
        try:
            c = float(info)
            if c > 0:
                return [{"cost": c, "count": 1}]
        except (TypeError, ValueError):
            return []

    fpm = info.get("freePriceMap") or info.get("free_price_map") or info.get("prices")
    if isinstance(fpm, dict) and fpm:
        for k, v in fpm.items():
            try:
                cost = float(k)
                count = int(float(v))
                if cost > 0 and count > 0:
                    tiers.append({"cost": cost, "count": count})
            except (TypeError, ValueError):
                continue

    # cost/count استاندارد
    try:
        cost = float(info.get("cost") or 0)
        count = int(float(info.get("count") or 0))
        if cost > 0 and count > 0:
            if not any(abs(t["cost"] - cost) < 1e-9 for t in tiers):
                tiers.append({"cost": cost, "count": count})
    except (TypeError, ValueError):
        pass

    # کلید=قیمت مقدار=تعداد
    if not tiers:
        for k, v in info.items():
            if str(k).lower() in ("cost", "count", "freepricemap", "free_price_map",
                                   "prices", "rate", "physical", "provider"):
                continue
            try:
                cost = float(k)
                count = int(float(v)) if not isinstance(v, dict) else int(float(v.get("count") or v.get("qty") or 0))
                if cost > 0 and count > 0:
                    tiers.append({"cost": cost, "count": count})
            except (TypeError, ValueError):
                continue

    # یکتا بر اساس قیمت
    seen = {}
    for t in tiers:
        key = round(t["cost"], 4)
        if key not in seen or t["count"] > seen[key]["count"]:
            seen[key] = t
    return sorted(seen.values(), key=lambda x: x["cost"])  # ارزان → گران


def _pick_tier_by_quality(tiers_asc: list, quality: int) -> dict:
    """
    انتخاب لایه بر اساس کیفیت ۱..۴

    طبق عرف پنل (ارزان=ضعیف، گران=قوی):
      کیفیت 4 = ارزان‌ترین
      کیفیت 3 = عادی (پیش‌فرض)
      کیفیت 2 = غیرریپورت / بهتر
      کیفیت 1 = بهترین / گران‌ترین

    فرمول: index = round((4 - q) / 3 * (n - 1))
    """
    if not tiers_asc:
        return None
    n = len(tiers_asc)
    q = max(1, min(4, int(quality)))
    if n == 1:
        return tiers_asc[0]
    idx = int(round((4 - q) / 3 * (n - 1)))
    idx = max(0, min(n - 1, idx))
    return tiers_asc[idx]


def _assign_quality(tiers: list, rate: float = None) -> list:
    """برچسب quality برای هر لایه (برای نمایش/دیباگ)."""
    if not tiers:
        return []
    n = len(tiers)
    out = []
    for i, t in enumerate(tiers):
        if n == 1:
            q = 3
        else:
            # i=0 ارزان → q=4 ؛ i=n-1 گران → q=1
            q = max(1, min(4, 4 - int(round(i / (n - 1) * 3))))
        out.append({
            "cost": t["cost"],
            "count": t["count"],
            "quality": q,
            "price_toman": _usd_to_toman(t["cost"], rate=rate),
            "is_report": q >= 3,
        })
    return out



async def get_countries_map(lang: str = "fa") -> dict:
    lang = (lang or "fa").lower()
    async with _cache_lock:
        entry = _countries_cache.get(lang)
        if _cache_valid(entry):
            return entry["data"]

    data = await _get({"action": "getCountries"})
    result = {}

    def add(cid, info):
        cid = str(cid)
        info = info if isinstance(info, dict) else {}
        name = _pick_name(info, lang, cid)
        if lang == "fa":
            name = resolve_fa_name(cid, name)
        flag = resolve_flag(cid, name or info.get("eng") or info.get("name") or "")
        result[cid] = {"name": name, "flag": flag}

    if isinstance(data, dict):
        if "countries" in data and isinstance(data["countries"], list):
            for item in data["countries"]:
                if isinstance(item, dict):
                    cid = item.get("id", item.get("country", item.get("code")))
                    if cid is not None:
                        add(cid, item)
        else:
            for cid, info in data.items():
                if str(cid).lower() in ("status", "error"):
                    continue
                add(cid, info)
    elif isinstance(data, list):
        for item in data:
            if isinstance(item, dict):
                cid = item.get("id", item.get("country", item.get("code")))
                if cid is not None:
                    add(cid, item)

    async with _cache_lock:
        _countries_cache[lang] = {"ts": time.time(), "data": result}
    return result


async def _get_prices_cached(service: str):
    """پاسخ خام getPrices برای یک سرویس — کش ۶ ساعته"""
    service = (service or "tg").strip()
    async with _cache_lock:
        entry = _prices_cache.get(service)
        if _cache_valid(entry):
            return entry["data"]

    prices = await _get({"action": "getPrices", "service": service})
    if isinstance(prices, dict):
        async with _cache_lock:
            _prices_cache[service] = {"ts": time.time(), "data": prices}
    return prices


async def get_services_list(lang: str = "fa") -> list:
    try:
        data = await _get({"action": "getServices"})
        services = []
        if isinstance(data, dict):
            for code, info in data.items():
                if str(code).lower() in ("status", "error"):
                    continue
                if isinstance(info, dict):
                    name = (
                        info.get("name") or info.get("eng") or info.get("en")
                        or info.get("rus") or str(code)
                    )
                else:
                    name = str(info)
                services.append({"code": str(code), "name": str(name)})
            if services:
                services.sort(key=lambda x: x["name"].lower())
                return services
        elif isinstance(data, list):
            for item in data:
                if isinstance(item, dict):
                    code = item.get("code", item.get("id", item.get("service")))
                    name = item.get("name", item.get("eng", code))
                    if code:
                        services.append({"code": str(code), "name": str(name)})
            if services:
                services.sort(key=lambda x: x["name"].lower())
                return services
    except Exception as e:
        print(f"getServices error: {e}")
    return []


async def get_countries_for_service(
    service: str,
    lang: str = "fa",
    quality: int = DEFAULT_QUALITY,
    only_non_report: bool = False,
) -> list:
    """
    کشورها با موجودی > 0.
    only_non_report=True → فقط لایه کیفیت 2 (غیرریپورت).
    برای کاربر فارسی نام از FA_NAMES؛ برای بقیه انگلیسی API.
    """
    service = (service or "tg").strip()
    # غیرریپورت = کیفیت 2
    if only_non_report:
        quality = NON_REPORT_QUALITY
    else:
        quality = max(1, min(MAX_QUALITY, int(quality or DEFAULT_QUALITY)))

    # نام کشور: fa → فارسی؛ en/ru → انگلیسی API (نه روسی)
    name_lang = "fa" if (lang or "fa") == "fa" else "en"

    # نرخ دلار از API خارجی (کش ۱ ساعته)
    try:
        dollar_rate = await get_dollar_to_toman()
    except Exception:
        dollar_rate = float(DOLLAR_TO_TOMAN)

    names = {}
    try:
        names = await asyncio.wait_for(get_countries_map(name_lang), timeout=12)
    except Exception as e:
        print("getCountries skip:", e)

    try:
        # از کش ۶ ساعته استفاده می‌شود (فقط بار اول یا بعد از انقضا API زده می‌شود)
        prices = await asyncio.wait_for(_get_prices_cached(service), timeout=20)
    except asyncio.TimeoutError:
        return [{"error": "timeout"}]
    except Exception as e:
        return [{"error": str(e)[:80]}]

    if isinstance(prices, str):
        return [{"error": prices[:80]}]
    if not isinstance(prices, dict):
        return [{"error": "bad_format"}]

    rows = []
    for country_id, services in prices.items():
        cid = str(country_id)
        # فقط ناشناخته‌ها حذف؛ ایران و بقیه می‌مانند
        if cid in OBSCURE_COUNTRY_IDS:
            continue
        if not isinstance(services, dict):
            continue
        info = services.get(service)
        if info is None:
            if "cost" in services or "count" in services or "freePriceMap" in services:
                info = services
            else:
                continue

        tiers = _assign_quality(_extract_tiers(info), rate=dollar_rate)
        if not tiers:
            continue

        available = [t for t in tiers if t["count"] > 0 and t["price_toman"] > 0]
        if not available:
            continue

        # کیفیت هدف: غیرریپورت=۲ ، عادی=۳
        target_q = NON_REPORT_QUALITY if only_non_report else quality
        raw_tiers = [{"cost": t["cost"], "count": t["count"]} for t in available]
        raw_tiers.sort(key=lambda x: x["cost"])
        picked = _pick_tier_by_quality(raw_tiers, target_q)
        if not picked:
            continue
        chosen = min(available, key=lambda t: abs(t["cost"] - picked["cost"]))
        chosen = dict(chosen)  # کپی تا mutate نشود

        # دور زدن محدودیت تک‌لایه: غیرریپورت گران‌تر + maxPrice بالاتر سمت API
        if only_non_report and len(raw_tiers) == 1:
            bumped = round(float(chosen["cost"]) * float(NON_REPORT_MARKUP), 4)
            chosen["cost"] = bumped
            chosen["price_toman"] = _usd_to_toman(bumped, rate=dollar_rate)
            chosen["quality"] = NON_REPORT_QUALITY
            chosen["single_tier_boost"] = True

        meta = names.get(cid) or {}
        name = meta.get("name") if isinstance(meta, dict) else None
        if name_lang == "fa":
            name = resolve_fa_name(cid, name or "")
        else:
            name = name or FA_NAMES.get(cid) or f"#{cid}"
        eng_hint = (meta.get("name") if isinstance(meta, dict) else "") or ""
        # فیلتر نام‌محور کشورهای ناشناخته
        check = f"{name} {eng_hint}".lower()
        if any(k in check for k in OBSCURE_NAME_KEYWORDS):
            continue
        flag = resolve_flag(cid, f"{name} {eng_hint}")

        # cost_usd با ضریب سود (برای نمایش دلار)
        cost_with_margin = round(float(chosen["cost"]) * float(PROFIT_MARGIN), 4)

        total_count = sum(t["count"] for t in tiers)
        rows.append({
            "country_id": cid,
            "name": name,
            "flag": flag,
            "cost_usd": cost_with_margin,          # با ضریب ۱.۳
            "cost_usd_raw": chosen["cost"],        # قیمت خام تأمین‌کننده
            "count": chosen["count"],
            "total_count": total_count,
            "price_toman": chosen["price_toman"],
            "quality": chosen["quality"],
            "is_report": chosen.get("quality", 4) >= 3,
            "all_tiers": tiers,
        })

    rows.sort(key=lambda x: (x["price_toman"], -x["count"]))
    return rows


async def get_number(
    service: str,
    country_id: str,
    max_price_usd: Optional[float] = None,
    provider_ids: Optional[str] = None,
) -> dict:
    service = (service or "tg").strip()
    country_id = str(country_id).strip()
    params = {
        "action": "getNumber",
        "service": service,
        "country": country_id,
    }
    if max_price_usd is not None:
        params["maxPrice"] = str(max_price_usd)
    if provider_ids:
        params["providerIds"] = str(provider_ids)

    try:
        text = await _get(params)
    except Exception as e:
        return {"error": str(e)}

    if not isinstance(text, str):
        text = str(text)
    text = text.strip()

    if text.startswith("ACCESS_NUMBER"):
        parts = text.split(":")
        if len(parts) >= 3:
            return {
                "id": parts[1].strip(),
                "phone": parts[2].strip(),
                "source": "grizzly",
                "country_id": country_id,
                "service": service,
            }
        return {"error": f"BAD_RESPONSE:{text}"}
    return {"error": text or "NO_NUMBER"}


async def cancel_number(activation_id: str) -> bool:
    """setStatus 8 = cancel (و معمولاً برگشت وجه سمت تأمین‌کننده)"""
    try:
        text = await _get({
            "action": "setStatus",
            "id": str(activation_id),
            "status": "8",
        })
        t = str(text).upper()
        return "ACCESS" in t or "OK" in t or "CANCEL" in t
    except Exception:
        return False


async def request_another_sms(activation_id: str) -> bool:
    """setStatus 3 = درخواست SMS مجدد"""
    try:
        text = await _get({
            "action": "setStatus",
            "id": str(activation_id),
            "status": "3",
        })
        t = str(text).upper()
        return "ACCESS" in t or "OK" in t or "RETRY" in t
    except Exception:
        return False


async def change_number(
    service: str,
    country_id: str,
    old_activation_id: str,
    max_price_usd: Optional[float] = None,
) -> dict:
    """
    تعویض شماره (معادل دکمه Change در پنل تأمین‌کننده):
    ۱) کنسل فعال‌سازی قبلی (برگشت خودکار سمت تأمین‌کننده)
    ۲) دریافت شماره جدید — بدون شارژ مجدد کاربر در ربات
    """
    try:
        await cancel_number(old_activation_id)
    except Exception:
        pass
    return await get_number(service, country_id, max_price_usd=max_price_usd)

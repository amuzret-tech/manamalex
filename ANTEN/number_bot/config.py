from dotenv import load_dotenv
import os

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
GRIZZLY_API_KEY = os.getenv("GRIZZLY_API_KEY")

ADMIN_IDS = [6219630320]  # آیدی عددی خودت را بگذار

# نرخ تبدیل دلار به تومان برای قیمت‌گذاری شماره
DOLLAR_TO_TOMAN = 100000  # هر وقت خواستی عوض کن

PROFIT_MARGIN = 2  # اگر از قبل نداری
# پاداش دعوت
REFERRAL_BONUS_TOMAN = 5000
REFERRAL_BONUS_USD = 0.05

# جوین اجباری
FORCE_JOIN_CHANNEL = "testbothayeman"  # بدون @
FORCE_JOIN_ENABLED = True

# لینک/آیدی کانال لاگ خرید (بعداً پر کن)
# مثال: "@MyBuyLogs"  یا  -1001234567890
BUY_LOG_CHANNEL = None  # فعلاً خالی — وقتی لینک دادی بگذار
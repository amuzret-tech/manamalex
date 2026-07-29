import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from config import BOT_TOKEN
from database import init_db

from handlers.start import router as start_router
from handlers.buy_number import router as buy_number_router
from handlers.deposit import router as deposit_router
from handlers.account import router as account_router
from handlers.support import router as support_router
from handlers.other_bots import router as other_bots_router

# اگر admin داری:
try:
    from handlers.admin import router as admin_router
    HAS_ADMIN = True
except ImportError:
    HAS_ADMIN = False

from services.sms_checker import start_sms_checker

logging.basicConfig(level=logging.INFO)

bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()

dp.include_router(start_router)
dp.include_router(buy_number_router)
dp.include_router(deposit_router)
dp.include_router(account_router)
dp.include_router(support_router)
dp.include_router(other_bots_router)
if HAS_ADMIN:
    dp.include_router(admin_router)


async def main():
    await init_db()
    print("✅ دیتابیس آنتن نامبر آماده شد.")

    # Worker SMS هر ۳۰ ثانیه
    asyncio.create_task(start_sms_checker(bot, interval=30))
    from middlewares.force_join_middleware import ForceJoinMiddleware

# بعد از ساخت dp:
    dp.message.middleware(ForceJoinMiddleware())
    dp.callback_query.middleware(ForceJoinMiddleware())
    print("🚀 ربات شماره مجازی آنلاین شد...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
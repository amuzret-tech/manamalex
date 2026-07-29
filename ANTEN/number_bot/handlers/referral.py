from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.utils.deep_linking import create_start_link

router = Router()

@router.callback_query(F.data == "referral")
async def referral_handler(callback: CallbackQuery):
    user_id = callback.from_user.id
    # لینک دعوت
    link = await create_start_link(callback.bot, str(user_id), encode=True)
    
    text = (
        "🎁 **سیستم دعوت دوستان**\n\n"
        f"لینک دعوت اختصاصی شما:\n"
        f"`{link}`\n\n"
        "هر دوست جدیدی که با این لینک ربات را شروع کند:\n"
        "• به شما **۵۰۰ تومان** پاداش می‌دهیم\n"
        "• به دوستتان هم **۳۰۰ تومان** اعتبار هدیه می‌دهیم\n\n"
        "لینک را برای دوستانتان ارسال کنید و کسب درآمد کنید!"
    )
    
    await callback.message.answer(text, parse_mode="Markdown")
    await callback.answer()
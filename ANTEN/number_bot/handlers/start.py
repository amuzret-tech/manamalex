from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, ReplyKeyboardRemove
from aiogram.filters import Command, CommandObject
from aiogram.fsm.context import FSMContext

from keyboards.inline import language_keyboard
from keyboards.reply import main_menu
from utils.captcha import generate_captcha
from states.user_states import UserState
from database import (
    get_or_create_user,
    get_user,
    set_referred_by,
    give_referral_bonus,
    update_user_language,
)
from config import REFERRAL_BONUS_TOMAN, REFERRAL_BONUS_USD
from utils.force_join import check_membership, force_join_keyboard

try:
    from utils.force_join import JOIN_MESSAGES
except ImportError:
    try:
        from utils.force_join import FJ_MESSAGES as JOIN_MESSAGES
    except ImportError:
        from utils.force_join import MESSAGES as JOIN_MESSAGES

router = Router()

MESSAGES = {
    "fa": {
        "choose_lang": "🌍 لطفاً زبان خود را انتخاب کنید:",
        "captcha": "🔒 برای ادامه، کد زیر را وارد کنید:",
        "captcha_caption": "👆 کد داخل تصویر را دقیقاً تایپ کنید:",
        "success": "✅ تأیید شد!\n\nبه ربات شماره مجازی خوش آمدید!",
        "wrong_captcha": "❌ کد اشتباه بود. دوباره تلاش کنید یا /start بزنید.",
        "referral_success": "🎁 یک نفر با لینک دعوت شما عضو شد و پاداش به حسابتان اضافه گردید!",
        "welcome_back": "✅ خوش آمدید!",
        "banned": "🚫 حساب شما مسدود شده است.",
        "join_ok": "✅ عضویت تأیید شد!",
    },
    "en": {
        "choose_lang": "🌍 Please choose your language:",
        "captcha": "🔒 Please enter the code below to continue:",
        "captcha_caption": "👆 Type the code in the image exactly:",
        "success": "✅ Verified!\n\nWelcome to Virtual Number Bot!",
        "wrong_captcha": "❌ Wrong code. Try again or send /start.",
        "referral_success": "🎁 Someone joined with your invite link and the bonus was added!",
        "welcome_back": "✅ Welcome back!",
        "banned": "🚫 Your account is banned.",
        "join_ok": "✅ Membership verified!",
    },
    "ru": {
        "choose_lang": "🌍 Пожалуйста, выберите язык:",
        "captcha": "🔒 Пожалуйста, введите код ниже:",
        "captcha_caption": "👆 Введите код с изображения:",
        "success": "✅ Подтверждено!\n\nДобро пожаловать в бота виртуальных номеров!",
        "wrong_captcha": "❌ Неправильный код. Попробуйте снова или /start.",
        "referral_success": "🎁 Кто-то присоединился по вашей ссылке и бонус зачислен!",
        "welcome_back": "✅ С возвращением!",
        "banned": "🚫 Аккаунт заблокирован.",
        "join_ok": "✅ Подписка подтверждена!",
    },
}


async def save_referral_from_args(user_id: int, command: CommandObject, state: FSMContext):
    """ذخیره دعوت‌کننده از /start refXXXX — حتی قبل از جوین و کپچا"""
    if not command or not command.args:
        return
    args = command.args.strip()
    if not args.startswith("ref"):
        return
    try:
        referrer_id = int(args.replace("ref", "").strip())
    except ValueError:
        return
    if referrer_id == user_id:
        return

    await state.update_data(pending_referrer=referrer_id)
    try:
        await set_referred_by(user_id, referrer_id)
    except Exception as e:
        print(f"set_referred_by error: {e}")


@router.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext, command: CommandObject):
    user = message.from_user

    existing = await get_user(user.id)
    if existing and existing.get("is_banned"):
        return await message.answer(MESSAGES["fa"]["banned"])

    await get_or_create_user(
        user_id=user.id,
        username=user.username,
        full_name=user.full_name or user.first_name,
    )

    await save_referral_from_args(user.id, command, state)

    is_member = await check_membership(message.bot, user.id)
    if not is_member:
        lang = existing.get("language", "fa") if existing else "fa"
        await message.answer("🔒", reply_markup=ReplyKeyboardRemove())
        await message.answer(
            JOIN_MESSAGES.get(lang, JOIN_MESSAGES["fa"]),
            reply_markup=force_join_keyboard(lang),
            parse_mode="HTML",
        )
        return

    if existing and existing.get("language"):
        lang = existing["language"]
        await state.update_data(language=lang)
        await state.set_state(UserState.main_menu)
        await message.answer(
            MESSAGES.get(lang, MESSAGES["fa"])["welcome_back"],
            reply_markup=main_menu(lang),
        )
    else:
        await state.set_state(UserState.language)
        await message.answer(MESSAGES["fa"]["choose_lang"], reply_markup=language_keyboard())


@router.callback_query(F.data == "check_force_join")
async def check_force_join_callback(callback: CallbackQuery, state: FSMContext):
    user = callback.from_user
    existing = await get_user(user.id)
    lang = existing.get("language", "fa") if existing else "fa"
    msg = MESSAGES.get(lang, MESSAGES["fa"])

    is_member = await check_membership(callback.bot, user.id)

    if not is_member:
        await callback.answer("❌ هنوز عضو کانال نشده‌اید. ابتدا عضو شوید.", show_alert=True)
        try:
            await callback.message.edit_text(
                JOIN_MESSAGES.get(lang, JOIN_MESSAGES["fa"]),
                reply_markup=force_join_keyboard(lang),
                parse_mode="HTML",
            )
        except Exception:
            pass
        return

    await callback.answer(msg["join_ok"], show_alert=True)
    try:
        await callback.message.delete()
    except Exception:
        pass

    await get_or_create_user(
        user_id=user.id,
        username=user.username,
        full_name=user.full_name or user.first_name,
    )

    data = await state.get_data()
    pending = data.get("pending_referrer")
    if pending and pending != user.id:
        await set_referred_by(user.id, pending)

    if existing and existing.get("language"):
        lang = existing["language"]
        await state.set_state(UserState.main_menu)
        await callback.message.answer(
            f"{msg['join_ok']}\nمنوی اصلی فعال شد.",
            reply_markup=main_menu(lang),
        )
    else:
        await state.set_state(UserState.language)
        await callback.message.answer(
            MESSAGES["fa"]["choose_lang"],
            reply_markup=language_keyboard(),
        )


@router.callback_query(F.data.startswith("lang_"))
async def set_language(callback: CallbackQuery, state: FSMContext):
    lang = callback.data.split("_")[1]
    await state.update_data(language=lang)
    await update_user_language(callback.from_user.id, lang)
    await state.set_state(UserState.captcha)

    captcha_text, captcha_photo = generate_captcha()
    await state.update_data(captcha_text=captcha_text.upper())

    msg = MESSAGES.get(lang, MESSAGES["fa"])
    await callback.message.edit_text(msg["captcha"])
    await callback.message.answer_photo(photo=captcha_photo, caption=msg["captcha_caption"])
    await callback.answer()


@router.message(UserState.captcha)
async def check_captcha(message: Message, state: FSMContext):
    user_input = (message.text or "").strip().upper()
    data = await state.get_data()
    lang = data.get("language", "fa")
    correct = data.get("captcha_text")
    msg = MESSAGES.get(lang, MESSAGES["fa"])

    if user_input != correct:
        await message.answer(msg["wrong_captcha"])
        return

    await state.set_state(UserState.main_menu)
    await message.answer(msg["success"], reply_markup=main_menu(lang))

    pending_referrer = data.get("pending_referrer")
    if not pending_referrer:
        me = await get_user(message.from_user.id)
        if me and me.get("referred_by"):
            pending_referrer = me["referred_by"]

    if pending_referrer and pending_referrer != message.from_user.id:
        await set_referred_by(message.from_user.id, pending_referrer)

        if lang == "fa":
            bonus = float(REFERRAL_BONUS_TOMAN)
        else:
            try:
                from utils.currency import get_usd_to_toman
                dollar_rate = await get_usd_to_toman()
                bonus = float(REFERRAL_BONUS_USD) * float(dollar_rate)
            except Exception:
                bonus = float(REFERRAL_BONUS_TOMAN)

        success = await give_referral_bonus(
            pending_referrer,
            bonus,
            message.from_user.id,
        )
        print(
            f"Referral bonus: referrer={pending_referrer} "
            f"referred={message.from_user.id} ok={success} amount={bonus}"
        )

        if success:
            try:
                await message.bot.send_message(pending_referrer, msg["referral_success"])
            except Exception as e:
                print(f"Notify referrer failed: {e}")

    await state.update_data(pending_referrer=None)
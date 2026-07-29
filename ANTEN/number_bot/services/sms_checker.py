import asyncio
import logging
import time

from aiogram import Bot

from database import (
    get_waiting_sms_orders,
    update_order_status,
    update_balance,
)
from services.sms_status import get_sms_code

logger = logging.getLogger(__name__)

ORDER_TTL = 20 * 60  # ۲۰ دقیقه


async def _process_one(bot: Bot, order: dict) -> None:
    order_id = order["id"]
    user_id = order["user_id"]
    provider = order.get("provider") or ""
    activation_id = str(order.get("activation_id") or "")
    created = float(order.get("created_at") or 0)
    price = float(order.get("price") or 0)

    if created and (time.time() - created) > ORDER_TTL:
        await update_order_status(order_id, "expired")
        if price > 0:
            await update_balance(
                user_id=user_id,
                amount=price,
                tx_type="refund",
                description=f"برگشت وجه — انقضای شماره سفارش #{order_id}",
                order_id=order_id,
            )
            await update_order_status(order_id, "refunded")
        try:
            await bot.send_message(
                user_id,
                f"⏰ سفارش شماره <b>#{order_id}</b> منقضی شد و مبلغ به حساب برگشت.",
                parse_mode="HTML",
            )
        except Exception:
            pass
        return

    result = await get_sms_code(provider, activation_id)
    st = result.get("status")

    if st == "ok":
        code = result.get("code") or ""
        await update_order_status(order_id, "completed", sms_code=code)
        try:
            await bot.send_message(
                user_id,
                f"✅ کد پیامک سفارش <b>#{order_id}</b>:\n\n"
                f"<code>{code}</code>\n\n"
                f"📱 {order.get('phone') or ''}",
                parse_mode="HTML",
            )
        except Exception:
            pass
        return

    if st == "cancel":
        await update_order_status(order_id, "canceled")
        if price > 0:
            await update_balance(
                user_id=user_id,
                amount=price,
                tx_type="refund",
                description=f"برگشت وجه — لغو شماره سفارش #{order_id}",
                order_id=order_id,
            )
            await update_order_status(order_id, "refunded")
        try:
            await bot.send_message(
                user_id,
                f"❌ سفارش شماره <b>#{order_id}</b> لغو شد و مبلغ برگشت داده شد.",
                parse_mode="HTML",
            )
        except Exception:
            pass
        return


async def check_waiting_sms(bot: Bot) -> None:
    try:
        orders = await get_waiting_sms_orders(limit=40)
    except Exception as e:
        logger.error("get_waiting_sms_orders: %s", e)
        return

    logger.info("SMS checker: %s waiting orders", len(orders or []))
    for order in orders or []:
        try:
            await _process_one(bot, order)
        except Exception as e:
            logger.exception("sms order %s: %s", order.get("id"), e)
        await asyncio.sleep(0.5)


async def start_sms_checker(bot: Bot, interval: int = 30):
    await asyncio.sleep(10)
    while True:
        try:
            await check_waiting_sms(bot)
        except Exception as e:
            logger.exception("sms_checker loop: %s", e)
        await asyncio.sleep(interval)
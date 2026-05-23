import os
import json
import logging

from aiogram import Router, F, Bot
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

import database as db
from catalog import t
from keyboards import payment_keyboard, confirm_order_keyboard, paid_keyboard, admin_order_keyboard, main_menu

router = Router()
logger = logging.getLogger(__name__)

ADMIN_ID = int(os.getenv("ADMIN_TELEGRAM_ID", "0"))
SBP_PHONE = os.getenv("SBP_PHONE", "+7XXXXXXXXXX")
SBP_BANK  = os.getenv("SBP_BANK",  "Сбербанк")
CRYPTO_WALLET = os.getenv("CRYPTO_WALLET", "Txxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx")
UKASSA_TOKEN  = os.getenv("UKASSA_TOKEN", "")
USDT_RATE     = float(os.getenv("USDT_RATE", "90"))  # ₽ per 1 USDT fallback


class OrderForm(StatesGroup):
    full_name = State()
    phone     = State()
    address   = State()
    payment   = State()
    confirm   = State()


# ── Start checkout ─────────────────────────────────────
@router.callback_query(F.data == "checkout")
async def checkout_start(callback: CallbackQuery, state: FSMContext):
    lang = await db.get_user_language(callback.from_user.id)
    items = await db.get_cart(callback.from_user.id)
    if not items:
        await callback.answer(t(lang, "cart_empty"), show_alert=True)
        return

    await state.update_data(lang=lang)
    await callback.message.answer(t(lang, "order_name"))
    await state.set_state(OrderForm.full_name)
    await callback.answer()


@router.message(OrderForm.full_name)
async def get_name(message: Message, state: FSMContext):
    data = await state.get_data()
    lang = data.get("lang", "ru")
    await state.update_data(full_name=message.text.strip())
    await message.answer(t(lang, "order_phone"))
    await state.set_state(OrderForm.phone)


@router.message(OrderForm.phone)
async def get_phone(message: Message, state: FSMContext):
    data = await state.get_data()
    lang = data.get("lang", "ru")
    await state.update_data(phone=message.text.strip())
    await message.answer(t(lang, "order_address"))
    await state.set_state(OrderForm.address)


@router.message(OrderForm.address)
async def get_address(message: Message, state: FSMContext):
    data = await state.get_data()
    lang = data.get("lang", "ru")
    await state.update_data(address=message.text.strip())
    await message.answer(t(lang, "order_payment"), reply_markup=payment_keyboard(lang))
    await state.set_state(OrderForm.payment)


@router.callback_query(F.data.startswith("pay:"), OrderForm.payment)
async def get_payment(callback: CallbackQuery, state: FSMContext):
    method = callback.data.split(":")[1]
    data   = await state.get_data()
    lang   = data.get("lang", "ru")

    if method == "cancel":
        await state.clear()
        await callback.message.answer(t(lang, "cancelled"), reply_markup=main_menu(lang))
        await callback.answer()
        return

    await state.update_data(payment=method)

    # Build confirmation summary
    items = await db.get_cart(callback.from_user.id)
    total = sum(qty * price for _, _, _, qty, price in items)
    lines = [f"• {name} ({size}) ×{qty} — {qty*price} ₽" for _, name, size, qty, price in items]

    payment_labels = {
        "sbp":     t(lang, "pay_sbp"),
        "crypto":  t(lang, "pay_crypto"),
        "ukassa":  t(lang, "pay_ukassa"),
    }

    text = t(lang, "order_summary",
             items="\n".join(lines),
             total=total,
             address=data.get("address", "—"),
             payment=payment_labels.get(method, method))

    await state.update_data(total=total, items=lines)
    await callback.message.answer(text, parse_mode="HTML", reply_markup=confirm_order_keyboard(lang))
    await state.set_state(OrderForm.confirm)
    await callback.answer()


@router.callback_query(F.data == "cancel_order", OrderForm.confirm)
async def cancel_order(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    lang = data.get("lang", "ru")
    await state.clear()
    await callback.message.answer(t(lang, "cancelled"), reply_markup=main_menu(lang))
    await callback.answer()


@router.callback_query(F.data == "confirm_order", OrderForm.confirm)
async def confirm_order(callback: CallbackQuery, state: FSMContext, bot: Bot):
    data    = await state.get_data()
    lang    = data.get("lang", "ru")
    user_id = callback.from_user.id

    items   = await db.get_cart(user_id)
    total   = data.get("total", 0)
    method  = data.get("payment", "sbp")

    items_list = [
        {"name": name, "size": size, "qty": qty, "price": price}
        for _, name, size, qty, price in items
    ]

    order_id = await db.create_order(
        telegram_id    = user_id,
        items          = items_list,
        total          = total,
        payment_method = method,
        address        = data.get("address", ""),
        phone          = data.get("phone", ""),
        full_name      = data.get("full_name", ""),
    )

    await db.clear_cart(user_id)
    await state.clear()

    # Notify customer
    await callback.message.answer(
        t(lang, "order_placed", order_id=order_id),
        parse_mode="HTML",
        reply_markup=main_menu(lang)
    )

    # Send payment instructions
    if method == "sbp":
        await callback.message.answer(
            t(lang, "sbp_instructions", phone=SBP_PHONE, bank=SBP_BANK, total=total),
            parse_mode="HTML",
            reply_markup=paid_keyboard(order_id, lang)
        )
    elif method == "crypto":
        usdt_amount = round(total / USDT_RATE, 2)
        await callback.message.answer(
            t(lang, "crypto_instructions", wallet=CRYPTO_WALLET, usdt=usdt_amount),
            parse_mode="HTML",
            reply_markup=paid_keyboard(order_id, lang)
        )
    elif method == "ukassa":
        # YooKassa invoice creation — requires live token
        await callback.message.answer(
            "🏦 Ссылка на оплату будет отправлена менеджером в течение нескольких минут."
            if lang == "ru" else
            "🏦 Payment link will be sent by the manager in a few minutes."
        )

    # Notify admin
    await _notify_admin(bot, order_id, user_id, callback.from_user.username,
                        data, items_list, total, method)
    await callback.answer()


async def _notify_admin(bot: Bot, order_id, user_id, username,
                        data, items_list, total, method):
    if not ADMIN_ID:
        return
    lines = "\n".join(f"• {i['name']} ({i['size']}) ×{i['qty']} — {i['qty']*i['price']} ₽"
                      for i in items_list)
    text = (
        f"🛍 <b>Новый заказ #{order_id}</b>\n\n"
        f"👤 {data.get('full_name')} | @{username or '—'} | <code>{user_id}</code>\n"
        f"📞 {data.get('phone')}\n"
        f"📍 {data.get('address')}\n"
        f"💳 Оплата: {method.upper()}\n\n"
        f"{lines}\n\n"
        f"💰 Итого: <b>{total} ₽</b>"
    )
    try:
        await bot.send_message(ADMIN_ID, text, parse_mode="HTML",
                               reply_markup=admin_order_keyboard(order_id))
    except Exception as e:
        logger.warning(f"Cannot notify admin: {e}")


# ── Customer paid confirmation ─────────────────────────
@router.callback_query(F.data.startswith("paid:"))
async def customer_paid(callback: CallbackQuery, bot: Bot):
    order_id = int(callback.data.split(":")[1])
    lang = await db.get_user_language(callback.from_user.id)
    await db.update_order_status(order_id, "paid")
    await callback.message.answer(t(lang, "awaiting_payment"), parse_mode="HTML")
    await callback.answer()

    if ADMIN_ID:
        try:
            await bot.send_message(
                ADMIN_ID,
                f"💰 <b>Клиент сообщил об оплате</b>\nЗаказ #{order_id}\n"
                f"@{callback.from_user.username or '—'} ({callback.from_user.id})\n\n"
                "Проверьте поступление средств.",
                parse_mode="HTML"
            )
        except Exception as e:
            logger.warning(f"Admin notify error: {e}")


# ── Admin: update order status ─────────────────────────
@router.callback_query(F.data.startswith("admin:"))
async def admin_update_status(callback: CallbackQuery, bot: Bot):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("Нет доступа", show_alert=True)
        return

    _, status, order_id_str = callback.data.split(":")
    order_id = int(order_id_str)
    await db.update_order_status(order_id, status)

    order = await db.get_order(order_id)
    if order:
        customer_id = order[1]
        cust_lang = await db.get_user_language(customer_id)
        from catalog import STATUS_MAP
        key = STATUS_MAP.get(status, {}).get(cust_lang, "order_status_pending")
        status_text = t(cust_lang, key)
        try:
            await bot.send_message(
                customer_id,
                f"🔔 <b>Обновление заказа #{order_id}</b>\n\nСтатус: {status_text}"
                if cust_lang == "ru" else
                f"🔔 <b>Order #{order_id} update</b>\n\nStatus: {status_text}",
                parse_mode="HTML"
            )
        except Exception as e:
            logger.warning(f"Cannot notify customer: {e}")

    await callback.message.edit_text(
        callback.message.text + f"\n\n✅ Статус обновлён: <b>{status}</b>",
        parse_mode="HTML"
    )
    await callback.answer(f"Статус → {status}")

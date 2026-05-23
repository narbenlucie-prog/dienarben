from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton
from catalog import t, PRODUCTS


def main_menu(lang="ru"):
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=t(lang, "catalog")), KeyboardButton(text=t(lang, "cart"))],
            [KeyboardButton(text=t(lang, "orders")), KeyboardButton(text=t(lang, "support"))],
            [KeyboardButton(text=t(lang, "language"))],
        ],
        resize_keyboard=True
    )


def catalog_keyboard(lang="ru"):
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text=t(lang, "for_him"), callback_data="product:narben_him"),
            InlineKeyboardButton(text=t(lang, "for_her"), callback_data="product:narben_her"),
        ]
    ])


def product_keyboard(product_id, lang="ru"):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=t(lang, "add_to_cart"), callback_data=f"addcart:{product_id}")],
        [InlineKeyboardButton(text=t(lang, "cart"), callback_data="showcart")],
        [InlineKeyboardButton(text=t(lang, "back"), callback_data="back_catalog")],
    ])


def cart_keyboard(items, lang="ru"):
    rows = []
    for item in items:
        item_id, name, size, qty, price = item
        rows.append([
            InlineKeyboardButton(
                text=f"✕  {name} ({size}) ×{qty}",
                callback_data=f"removeitem:{item_id}"
            )
        ])
    rows.append([InlineKeyboardButton(text=t(lang, "checkout"), callback_data="checkout")])
    rows.append([InlineKeyboardButton(text=t(lang, "clear_cart"), callback_data="clearcart")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def payment_keyboard(lang="ru"):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=t(lang, "pay_sbp"),    callback_data="pay:sbp")],
        [InlineKeyboardButton(text=t(lang, "pay_crypto"), callback_data="pay:crypto")],
        [InlineKeyboardButton(text=t(lang, "pay_ukassa"), callback_data="pay:ukassa")],
        [InlineKeyboardButton(text=t(lang, "order_cancel"), callback_data="pay:cancel")],
    ])


def confirm_order_keyboard(lang="ru"):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=t(lang, "order_confirm"), callback_data="confirm_order")],
        [InlineKeyboardButton(text=t(lang, "order_cancel"),  callback_data="cancel_order")],
    ])


def paid_keyboard(order_id, lang="ru"):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=t(lang, "paid_confirm"), callback_data=f"paid:{order_id}")],
    ])


# ── Admin keyboard for order management ───────────────
def admin_order_keyboard(order_id):
    statuses = [
        ("✅ Подтвердить",     f"admin:confirmed:{order_id}"),
        ("💰 Оплачен",         f"admin:paid:{order_id}"),
        ("🧶 В производстве",  f"admin:production:{order_id}"),
        ("🚚 Отправлен",       f"admin:shipped:{order_id}"),
        ("📦 Доставлен",       f"admin:delivered:{order_id}"),
        ("❌ Отменить",        f"admin:cancelled:{order_id}"),
    ]
    rows = [[InlineKeyboardButton(text=label, callback_data=cb)] for label, cb in statuses]
    return InlineKeyboardMarkup(inline_keyboard=rows)

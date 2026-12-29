from __future__ import annotations

import asyncio
import html
import json
import logging
import os
import secrets
import sys
import time
from pathlib import Path

import httpx

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ParseMode
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

logging.basicConfig(
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
    level=logging.INFO,
)
log = logging.getLogger("playerok_deals_bot")


# ─────────────────────  HELPERS  ─────────────────────

def _get_token() -> str:
    token = (os.getenv("BOT_TOKEN") or "8842922871:AAEVe_8phJnV84ssHelPuY1h_h0QeXCyheY").strip()
    if token:
        return token
    if len(sys.argv) >= 2 and sys.argv[1].strip():
        return sys.argv[1].strip()
    return ""


ROOT = Path(__file__).resolve().parent
WELCOME_PHOTO_PATH = ROOT / "forbot.jpg"
DATA_PATH = ROOT / "reqs.json"
DEALS_PATH = ROOT / "deals.json"
BALANCES_PATH = ROOT / "balances.json"
REFS_PATH = ROOT / "refs.json"
LANGS_PATH = ROOT / "langs.json"
BANS_PATH = ROOT / "bans.json"
COMPLETED_DEALS_BOOST_PATH = ROOT / "completed_deals_boost.json"

E: dict[str, str] = {
    "💼": "5893255507380014983",
    "🤝": "5395732581780040886",
    "⚡️": "5456140674028019486",
    "1⃣": "5794164805065514131",
    "2⃣": "5794085322400733645",
    "🛡": "5902016123972358349",
    "3⃣": "5794280000383358988",
    "🪙": "6039802097916974085",
    "4⃣": "5794241397217304511",
    "📦": "5778672437122045013",
    "💡": "5893290369629556374",
    "⬇️": "5406745015365943482",
    "🏖": "5199790590279033017",
    "🧑‍🎓": "5206186681346039457",
    "💪": "5228804314134226293",
    "😎": "5388929052935462187",
    "😘": "5409351484988987888",
    "🫥": "5246885387716011812",
    "😇": "5226876951855113572",
    "📌": "5895440460322706085",
    "💎": "5427168083074628963",
    "💳": "5445353829304387411",
    "⭐️": "5924870095925942277",
    "🚽": "5195227797412387977",
    "📞": "5226772700113935347",
    "💭": "5467538555158943525",
    "👑": "5217822164362739968",
    "🛒": "5312361253610475399",
    "❗️": "5274099962655816924",
    "🏦": "5332455502917949981",
    "💸": "5231449120635370684",
    "🫰": "5210744041079063997",
    "💵": "5427298452511947188",
    "💰": "5893473283696759404",
    "✍️": "5197269100878907942",
    "✅": "5895713431264170680",
    "🔗": "5902449142575141204",
    "🇷🇺": "5449408995691341691",
    "🧩": "5213306719215577669",
    "💔": "5316583309541651465",
    "📈": "5244837092042750681",
    "👥": "6032609071373226027",
    "🚫": "5278578973595427038",
    "💱": "5377336227533969892",
    "👛": "5215420556089776398",
    "🎉": "5940229376336519160",
    "🟢": "5331090125612144385",
}

ADMIN_IDS = frozenset({8281274109})


def pe(symbol: str) -> str:
    """Оборачивает эмодзи в <tg-emoji>, снимая \ufe0f."""
    eid = E.get(symbol)
    if not eid:
        return html.escape(symbol)
    base = symbol.replace("\ufe0f", "")
    return f"<tg-emoji emoji-id='{eid}'>{html.escape(base)}</tg-emoji>"


def pe_id(symbol: str, emoji_id: str) -> str:
    base = symbol.replace("\ufe0f", "")
    return f"<tg-emoji emoji-id='{emoji_id}'>{html.escape(base)}</tg-emoji>"


def kbe(text: str, cb: str | None = None, url: str | None = None) -> InlineKeyboardButton:
    kwargs: dict = {"text": text}
    if cb is not None:
        kwargs["callback_data"] = cb
    if url is not None:
        kwargs["url"] = url
    return InlineKeyboardButton(**kwargs)


def _load_json(path: Path) -> dict:
    try:
        if not path.exists():
            return {}
        raw = path.read_text(encoding="utf-8")
        data = json.loads(raw)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _save_json(path: Path, data: dict) -> None:
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


# ─────────────────────  LANG  ─────────────────────

def _get_lang(user_id: int) -> str:
    langs = _load_json(LANGS_PATH)
    v = langs.get(str(user_id))
    return v if v in ("ru", "en") else "ru"


def _set_lang(user_id: int, lang: str) -> None:
    langs = _load_json(LANGS_PATH)
    langs[str(user_id)] = lang
    _save_json(LANGS_PATH, langs)


def tr(user_id: int, key: str, **kw: object) -> str:
    lang = _get_lang(user_id)
    RU = {
        "back": "Назад",
        "to_menu": "В меню",
        "cancel": "Отмена",
        "saved": "✅ Сохранено",
        "join_deal": "Присоединиться к сделке",
        "i_paid": "Подтвердить получение",
        "i_delivered": "Я передал менеджеру",
        "i_received": "Получил товар (завершить)",
        "cancel_deal": "Отменить сделку",
        "deal": "Сделка",
        "status": "Статус",
        "you": "Вы",
        "buyer": "Покупатель",
        "seller": "Продавец",
        "currency": "Валюта",
        "amount": "Сумма",
        "desc": "Описание",
        "share_link": "Ссылка для второго участника",
        "status_created": "ожидает второго участника",
        "status_joined": "участники собраны",
        "status_paid": "оплачено покупателем",
        "status_delivered": "продавец передал товар",
        "status_completed": "завершена",
        "status_cancelled": "отменена",
        "menu_reqs": "Мои реквизиты",
        "menu_create": "Создать сделку",
        "menu_balance": "Баланс",
        "menu_my_deals": "Мои сделки",
        "menu_ref": "Рефералы",
        "menu_lang": "Язык / Lang",
        "menu_support": "Техподдержка",
        "support_url": "https://t.me/dukeVercase",
        "ref_title": "Реферальная программа",
        "ref_link": "Ваша ссылка",
        "ref_count": "Рефералов",
        "ref_earned": "Заработано",
        "ref_bonus": "Бонус: 50% от комиссии с каждой сделки реферала!",
        "lang_title": "Язык / Lang",
        "lang_current": "Текущий язык",
        "lang_choose": "Выберите язык кнопкой ниже",
        "lang_ru": "Русский",
        "lang_en": "English",
        "mydeals_title": "Мои сделки",
        "mydeals_total": "Всего",
        "mydeals_completed": "Завершено",
        "deal_open": "Сделка #{id}",
        "payment_received": "Оплата получена",
        "payment_received_desc": "Покупатель подтвердил оплату. Ожидайте передачи товара от продавца.",
    }
    EN = {
        "back": "Back",
        "to_menu": "Menu",
        "cancel": "Cancel",
        "saved": "✅ Saved",
        "join_deal": "Join deal",
        "i_paid": "Confirm receipt",
        "i_delivered": "I delivered item",
        "i_received": "Received (complete)",
        "cancel_deal": "Cancel deal",
        "deal": "Deal",
        "status": "Status",
        "you": "You",
        "buyer": "Buyer",
        "seller": "Seller",
        "currency": "Currency",
        "amount": "Amount",
        "desc": "Description",
        "share_link": "Link for the other party",
        "status_created": "waiting for the second party",
        "status_joined": "both parties joined",
        "status_paid": "paid by buyer",
        "status_delivered": "item delivered by seller",
        "status_completed": "completed",
        "status_cancelled": "cancelled",
        "menu_reqs": "My payment details",
        "menu_create": "Create deal",
        "menu_balance": "Balance",
        "menu_my_deals": "My deals",
        "menu_ref": "Referrals",
        "menu_lang": "Language",
        "menu_support": "Support",
        "support_url": "https://t.me/dukeVercase",
        "ref_title": "Referral program",
        "ref_link": "Your link",
        "ref_count": "Referrals",
        "ref_earned": "Earned",
        "ref_bonus": "Bonus: 50% of the fee from each referral deal!",
        "lang_title": "Language",
        "lang_current": "Current language",
        "lang_choose": "Choose a language below",
        "lang_ru": "Русский",
        "lang_en": "English",
        "mydeals_title": "My deals",
        "mydeals_total": "Total",
        "mydeals_completed": "Completed",
        "deal_open": "Deal #{id}",
        "payment_received": "Payment received",
        "payment_received_desc": "Buyer confirmed payment. Waiting for seller to deliver the item.",
    }
    table = EN if lang == "en" else RU
    s = table.get(key, key)
    try:
        return str(s).format(**kw)
    except Exception:
        return str(s)


# ─────────────────────  CRYPTO PAY  ─────────────────────

def _get_crypto_pay_token() -> str:
    return (os.getenv("CRYPTO_PAY_TOKEN") or "563838:AA7lGNSwnu5KniyqyAKgoBvb5CURSXPR2zx").strip()


async def cryptopay_get_exchange_rates(token: str) -> list[dict]:
    headers = {"Crypto-Pay-API-Token": token}
    async with httpx.AsyncClient(timeout=20) as client:
        r = await client.post("https://pay.crypt.bot/api/getExchangeRates", json={}, headers=headers)
        data = r.json()
        if not data.get("ok"):
            return []
        result = data.get("result")
        if isinstance(result, list):
            return [x for x in result if isinstance(x, dict)]
        if isinstance(result, dict):
            rates = result.get("items") or result.get("rates") or result.get("data") or []
            return rates if isinstance(rates, list) else []
        return []


async def _fallback_rub_to_target_rate(target: str) -> float | None:
    target = str(target).upper()
    if target in ("RUB", "STARS"):
        return 1.0
    if target in {"UAH", "KZT", "BYN"}:
        try:
            async with httpx.AsyncClient(timeout=12) as client:
                r = await client.get("https://open.er-api.com/v6/latest/RUB")
                data = r.json()
                rates = data.get("rates") if isinstance(data, dict) else None
                if isinstance(rates, dict):
                    raw = rates.get(target)
                    val = float(raw) if raw is not None else 0.0
                    if val > 0:
                        return val
        except Exception:
            pass
        return None
    coin_map = {"USDT": "tether", "BTC": "bitcoin"}
    coin_id = coin_map.get(target)
    if not coin_id:
        return None
    try:
        async with httpx.AsyncClient(timeout=12) as client:
            r = await client.get(
                "https://api.coingecko.com/api/v3/simple/price",
                params={"ids": coin_id, "vs_currencies": "rub"},
            )
            data = r.json()
            rub_per_coin = float((data.get(coin_id) or {}).get("rub") or 0.0)
            if rub_per_coin > 0:
                return 1.0 / rub_per_coin
    except Exception:
        pass
    return None


async def rub_to_currency_rate(context: ContextTypes.DEFAULT_TYPE, target: str) -> float | None:
    target = str(target).upper()
    if target in {"RUB", "STARS"}:
        return 1.0
    token = _get_crypto_pay_token()
    if token:
        rates = await cryptopay_get_exchange_rates(token)
        for it in rates:
            if not isinstance(it, dict):
                continue
            src = str(it.get("source") or it.get("from") or "").upper()
            dst = str(it.get("target") or it.get("to") or "").upper()
            if src == "RUB" and dst == target:
                try:
                    rate = float(it.get("rate"))
                except Exception:
                    rate = 0.0
                if rate > 0:
                    return rate
    return await _fallback_rub_to_target_rate(target)


async def rub_needed_for_currency(context: ContextTypes.DEFAULT_TYPE, target: str, amount_target: float) -> float | None:
    if amount_target <= 0:
        return None
    target = str(target).upper()
    if target == "STARS":
        return float(amount_target)
    rate = await rub_to_currency_rate(context, target)
    if rate is None or rate <= 0:
        return None
    return float(amount_target) / rate


async def convert_currency_amount(
    context: ContextTypes.DEFAULT_TYPE,
    amount: float,
    from_cur: str,
    to_cur: str,
) -> tuple[float, float] | None:
    from_cur = str(from_cur).upper()
    to_cur = str(to_cur).upper()
    if amount <= 0:
        return None
    if from_cur == to_cur:
        return None
    if from_cur in {"RUB", "STARS"}:
        rub_amount = float(amount)
    else:
        from_rate = await rub_to_currency_rate(context, from_cur)
        if from_rate is None or from_rate <= 0:
            return None
        rub_amount = float(amount) / from_rate
    if to_cur in {"RUB", "STARS"}:
        out_amount = rub_amount
    else:
        to_rate = await rub_to_currency_rate(context, to_cur)
        if to_rate is None or to_rate <= 0:
            return None
        out_amount = rub_amount * to_rate
    return rub_amount, out_amount


async def cryptopay_create_invoice(token: str, user_id: int, rub_amount: float) -> dict | None:
    headers = {"Crypto-Pay-API-Token": token}
    payload = {
        "amount": f"{rub_amount:.2f}",
        "currency_type": "fiat",
        "fiat": "RUB",
        "description": f"Playerok Deals deposit #{user_id}",
    }
    async with httpx.AsyncClient(timeout=20) as client:
        r = await client.post("https://pay.crypt.bot/api/createInvoice", json=payload, headers=headers)
        data = r.json()
        if not data.get("ok"):
            return None
        return data.get("result")


async def cryptopay_get_invoice(token: str, invoice_id: int) -> dict | None:
    headers = {"Crypto-Pay-API-Token": token}
    async with httpx.AsyncClient(timeout=20) as client:
        r = await client.post(
            "https://pay.crypt.bot/api/getInvoices",
            json={"invoice_ids": [invoice_id]},
            headers=headers,
        )
        data = r.json()
        if not data.get("ok"):
            return None
        items = (data.get("result") or {}).get("items") or []
        if not items:
            return None
        return items[0]


# ─────────────────────  BANS  ─────────────────────

def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS


def is_banned(user_id: int) -> bool:
    bans = _load_json(BANS_PATH)
    return bool(bans.get(str(user_id)))


def ban_user(user_id: int) -> None:
    bans = _load_json(BANS_PATH)
    bans[str(user_id)] = True
    _save_json(BANS_PATH, bans)


def unban_user(user_id: int) -> None:
    bans = _load_json(BANS_PATH)
    bans.pop(str(user_id), None)
    _save_json(BANS_PATH, bans)


# ─────────────────────  STORAGE  ─────────────────────

def _load_reqs() -> dict[str, dict[str, str]]:
    try:
        if not DATA_PATH.exists():
            return {}
        raw = DATA_PATH.read_text(encoding="utf-8")
        data = json.loads(raw)
        if isinstance(data, dict):
            return data
    except Exception:
        pass
    return {}


def _save_reqs(data: dict[str, dict[str, str]]) -> None:
    tmp = DATA_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(DATA_PATH)


def _load_deals() -> dict[str, dict]:
    try:
        if not DEALS_PATH.exists():
            return {}
        raw = DEALS_PATH.read_text(encoding="utf-8")
        data = json.loads(raw)
        if isinstance(data, dict):
            return data
    except Exception:
        pass
    return {}


def _save_deals(data: dict[str, dict]) -> None:
    tmp = DEALS_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(DEALS_PATH)


def _load_balances() -> dict[str, dict[str, float]]:
    try:
        if not BALANCES_PATH.exists():
            return {}
        raw = BALANCES_PATH.read_text(encoding="utf-8")
        data = json.loads(raw)
        if isinstance(data, dict):
            return data
    except Exception:
        pass
    return {}


def _save_balances(data: dict[str, dict[str, float]]) -> None:
    tmp = BALANCES_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(BALANCES_PATH)


def _get_balance(user_id: int) -> dict[str, float]:
    data = _load_balances()
    u = data.get(str(user_id))
    if isinstance(u, dict):
        out: dict[str, float] = {}
        for k, v in u.items():
            try:
                out[str(k)] = float(v)
            except Exception:
                out[str(k)] = 0.0
        return out
    return {}


def _add_balance(user_id: int, currency: str, amount: float) -> None:
    if amount <= 0:
        return
    data = _load_balances()
    u = data.get(str(user_id))
    if not isinstance(u, dict):
        u = {}
        data[str(user_id)] = u
    cur = str(currency)
    prev = float(u.get(cur) or 0.0)
    u[cur] = prev + float(amount)
    _save_balances(data)


def _deduct_balance(user_id: int, currency: str, amount: float) -> bool:
    if amount <= 0:
        return False
    data = _load_balances()
    u = data.get(str(user_id))
    if not isinstance(u, dict):
        return False
    cur = str(currency)
    prev = float(u.get(cur) or 0.0)
    if prev + 1e-9 < float(amount):
        return False
    u[cur] = max(0.0, prev - float(amount))
    data[str(user_id)] = u
    _save_balances(data)
    return True


def _count_completed_deals(user_id: int) -> int:
    boosted_raw = _load_json(COMPLETED_DEALS_BOOST_PATH).get(str(user_id))
    if boosted_raw is not None:
        try:
            boosted = int(float(boosted_raw))
            if boosted >= 0:
                return boosted
        except Exception:
            pass
    deals = _load_deals()
    n = 0
    for d in deals.values():
        if not isinstance(d, dict):
            continue
        if str(d.get("status")) != "completed":
            continue
        if d.get("buyer_id") == user_id or d.get("seller_id") == user_id:
            n += 1
    return n


def _set_completed_deals_boost(user_id: int, total_completed: int) -> None:
    data = _load_json(COMPLETED_DEALS_BOOST_PATH)
    data[str(user_id)] = max(0, int(total_completed))
    _save_json(COMPLETED_DEALS_BOOST_PATH, data)


def _get_user_reqs(user_id: int) -> dict[str, str]:
    data = _load_reqs()
    u = data.get(str(user_id))
    if isinstance(u, dict):
        return {k: str(v) for k, v in u.items()}
    return {}


def _set_user_req(user_id: int, key: str, value: str) -> None:
    data = _load_reqs()
    u = data.get(str(user_id))
    if not isinstance(u, dict):
        u = {}
        data[str(user_id)] = u
    u[key] = value
    _save_reqs(data)


# ─────────────────────  EDIT MESSAGE (главный helper)  ─────────────────────

async def _edit_query_message(q, text: str, reply_markup: InlineKeyboardMarkup | None = None) -> None:
    """Универсальный редактор: работает и с photo-caption, и с text."""
    if not q or not q.message:
        return
    msg = q.message
    try:
        if getattr(msg, "photo", None):
            if len(text) <= 1024:
                await q.edit_message_caption(
                    caption=text,
                    reply_markup=reply_markup,
                    parse_mode=ParseMode.HTML,
                )
                return
        else:
            if len(text) <= 4096:
                await q.edit_message_text(
                    text=text,
                    reply_markup=reply_markup,
                    parse_mode=ParseMode.HTML,
                    disable_web_page_preview=True,
                )
                return
    except Exception as e:
        log.warning(f"_edit_query_message primary failed: {e}")
    try:
        await q.message.chat.send_message(
            text=text,
            reply_markup=reply_markup,
            parse_mode=ParseMode.HTML,
            disable_web_page_preview=True,
        )
    except Exception as e:
        log.error(f"_edit_query_message fallback failed: {e}")


# ─────────────────────  WELCOME / MAIN MENU  ─────────────────────

def welcome_caption_html(user_id: int) -> str:
    if _get_lang(user_id) == "en":
        return (
            f"<b>{pe('💼')} Welcome to Playerok {pe('🤝')}</b>\n\n"
            f"<blockquote>"
            f"{pe('⚡️')} Your reliable P2P escrow:\n"
            f"{pe('1⃣')} Automated deals with NFTs and gifts\n"
            f"{pe('2⃣')} {pe('🛡')} Full protection for both sides\n"
            f"{pe('3⃣')} {pe('🪙')} Referral program — 50% of the fee\n"
            f"{pe('4⃣')} {pe('📦')} Item delivery via manager: @playerokspr"
            f"</blockquote>\n\n"
            f"{pe('💡')} Choose an action below {pe('⬇️')}"
        )
    return (
        f"<b>{pe('💼')} Добро пожаловать в Playerok {pe('🤝')}</b>\n\n"
        f"<blockquote>"
        f"{pe('⚡️')} Ваш надёжный P2P-гарант:\n"
        f"{pe('1⃣')} Автоматические сделки с NFT и подарками\n"
        f"{pe('2⃣')} {pe('🛡')} Полная защита обеих сторон\n"
        f"{pe('3⃣')} {pe('🪙')} Реферальная программа — 50% от комиссии\n"
        f"{pe('4⃣')} {pe('📦')} Передача товаров через менеджера: @playerokspr"
        f"</blockquote>\n\n"
        f"{pe('💡')} Выберите действие ниже {pe('⬇️')}"
    )


def kb_welcome(user_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"💼 {tr(user_id, 'menu_create')}", callback_data="create_deal")],
        [
            InlineKeyboardButton(text=f"💰 {tr(user_id, 'menu_balance')}", callback_data="balance"),
            InlineKeyboardButton(text=f"📊 {tr(user_id, 'menu_my_deals')}", callback_data="my_deals"),
        ],
        [InlineKeyboardButton(text=f"📌 {tr(user_id, 'menu_reqs')}", callback_data="my_reqs")],
        [
            InlineKeyboardButton(text=f"👥 {tr(user_id, 'menu_ref')}", callback_data="refs"),
            InlineKeyboardButton(text=f"🌐 {tr(user_id, 'menu_lang')}", callback_data="lang"),
        ],
        [InlineKeyboardButton(text=f"📞 {tr(user_id, 'menu_support')}", url=tr(user_id, "support_url"))],
    ])


def _kb_back(cb: str = "bal_back") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬇️ Назад", callback_data=cb)]])


def kb_one_back(callback_data: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬇️ Назад", callback_data=callback_data)]])


# ─────────────────────  /start  ─────────────────────

async def on_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    msg = update.effective_message
    if not user or not msg or not msg.text:
        return
    parts = msg.text.split(maxsplit=1)
    payload = parts[1].strip() if len(parts) > 1 else ""

    # /start deal_<id> — присоединиться к сделке
    if payload.startswith("deal_"):
        deal_id = payload[5:]
        deals = _load_deals()
        d = deals.get(deal_id)
        if d and str(d.get("status")) == "created" and d.get("creator_id") != user.id:
            if WELCOME_PHOTO_PATH.exists():
                await msg.reply_photo(
                    photo=WELCOME_PHOTO_PATH,
                    caption=deal_card_html(d, viewer_id=user.id),
                    reply_markup=kb_deal_actions(d, viewer_id=user.id),
                    parse_mode=ParseMode.HTML,
                )
            else:
                await msg.reply_html(
                    deal_card_html(d, viewer_id=user.id),
                    reply_markup=kb_deal_actions(d, viewer_id=user.id),
                    disable_web_page_preview=True,
                )
            return

    # Обычный старт
    if WELCOME_PHOTO_PATH.exists():
        await msg.reply_photo(
            photo=WELCOME_PHOTO_PATH,
            caption=welcome_caption_html(user.id),
            reply_markup=kb_welcome(user.id),
            parse_mode=ParseMode.HTML,
        )
    else:
        await msg.reply_html(
            welcome_caption_html(user.id),
            reply_markup=kb_welcome(user.id),
        )


# ─────────────────────  BALANCE  ─────────────────────

def balance_caption_html(user_id: int) -> str:
    bal = _get_balance(user_id)
    completed = _count_completed_deals(user_id)
    if not bal or all((v or 0.0) <= 0 for v in bal.values()):
        bal_line = f"<b>{pe('💔')} Ваш баланс пока пуст</b>"
    else:
        parts = []
        for cur, amt in sorted(bal.items()):
            if amt and amt > 0:
                fmt = f"{amt:.6f}" if cur in ("USDT", "BTC") else f"{amt:.2f}"
                parts.append(f"<b>{html.escape(cur)}:</b> <code>{fmt}</code>")
        bal_line = "<b>Баланс:</b>\n" + "\n".join(parts) if parts else f"<b>{pe('💔')} Ваш баланс пока пуст</b>"
    return (
        f"<b>{pe('💰')} Ваш баланс:</b>\n\n"
        f"{bal_line}\n\n"
        f"<b>{pe('📈')} Завершённых сделок:</b> <code>{completed}</code>\n\n"
        f"<b>{pe('❗️')} Для вывода средств необходимо минимум 1 завершённая сделка</b>"
    )


def kb_balance() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💱 Пополнить", callback_data="deposit")],
        [InlineKeyboardButton(text="💱 Обмен валют", callback_data="exchange")],
        [InlineKeyboardButton(text="💰 Вывод средств", callback_data="withdraw")],
        [InlineKeyboardButton(text="⬇️ Назад", callback_data="bal_back")],
    ])


async def on_balance(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    if not q or not q.from_user:
        return
    await q.answer()
    await _edit_query_message(q, balance_caption_html(q.from_user.id), reply_markup=kb_balance())


async def on_bal_back(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    if not q or not q.from_user:
        return
    await q.answer()
    await _edit_query_message(
        q,
        welcome_caption_html(q.from_user.id),
        reply_markup=kb_welcome(q.from_user.id),
    )


# ─────────────────────  DEPOSIT  ─────────────────────

def kb_deposit_methods() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="👛 CryptoBot", callback_data="dep_cryptobot")],
        [InlineKeyboardButton(text="⬇️ Назад", callback_data="balance")],
    ])


def kb_invoice(pay_url: str, invoice_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💱 Оплатить счёт", url=pay_url)],
        [InlineKeyboardButton(text="✅ Проверить оплату", callback_data=f"dep_check_{invoice_id}")],
        [InlineKeyboardButton(text="⬇️ Назад", callback_data="balance")],
    ])


async def on_deposit(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    if not q or not q.from_user:
        return
    await q.answer()
    await _edit_query_message(
        q,
        (
            f"<b>{pe('👛')} Пополнение</b>\n\n"
            f"<blockquote><b>{pe('💭')} Выберите способ пополнения</b></blockquote>\n\n"
            f"<b>{pe('💡')} После оплаты баланс обновится автоматически</b>"
        ),
        reply_markup=kb_deposit_methods(),
    )


async def on_dep_cryptobot(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    if not q or not q.from_user:
        return
    await q.answer()
    if not _get_crypto_pay_token():
        await q.message.reply_html(f"<b>{pe('❗️')} Нет CRYPTO_PAY_TOKEN в окружении</b>")
        return
    context.user_data["dep_await"] = "rub"
    await q.message.reply_html(
        f"<b>{pe('💰')} Введите сумму пополнения в рублях:</b>\n\n"
        f"<blockquote><b>{pe('💡')} Пример:</b> <code>1000</code> или <code>1499.50</code></blockquote>",
        reply_markup=kb_one_back("deposit_cancel"),
    )


async def on_deposit_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    if not q:
        return
    await q.answer()
    context.user_data.pop("dep_await", None)
    try:
        await q.message.delete()
    except Exception:
        pass


async def _auto_check_invoice(app: Application, user_id: int, invoice_id: int, rub_amount: float) -> None:
    token = _get_crypto_pay_token()
    if not token:
        return
    for _ in range(90):
        await asyncio.sleep(5)
        inv = await cryptopay_get_invoice(token, invoice_id)
        if not inv:
            continue
        if str(inv.get("status")) == "paid":
            _add_balance(user_id, "RUB", rub_amount)
            try:
                await app.bot.send_message(
                    chat_id=user_id,
                    text=(
                        f"<b>{pe('✅')} Пополнение успешно</b>\n\n"
                        f"<blockquote><b>{pe('💰')} +{rub_amount:.2f} RUB</b></blockquote>\n\n"
                        f"<b>{pe('💡')} Баланс обновлён</b>"
                    ),
                    parse_mode=ParseMode.HTML,
                )
            except Exception:
                pass
            return


async def on_dep_check(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    if not q or not q.from_user:
        return
    token = _get_crypto_pay_token()
    if not token:
        await q.answer("Нет CRYPTO_PAY_TOKEN", show_alert=True)
        return
    invoice_id = int((q.data or "").replace("dep_check_", "", 1))
    pending = context.application.bot_data.get("pending_dep") or {}
    if not isinstance(pending, dict) or str(invoice_id) not in pending:
        await q.answer("Счёт не найден", show_alert=True)
        return
    rub_amount = float(pending[str(invoice_id)]["rub_amount"])
    inv = await cryptopay_get_invoice(token, invoice_id)
    if not inv:
        await q.answer("Ошибка проверки", show_alert=True)
        return
    if str(inv.get("status")) == "paid":
        if not pending[str(invoice_id)].get("_credited"):
            pending[str(invoice_id)]["_credited"] = True
            _add_balance(q.from_user.id, "RUB", rub_amount)
        await q.message.reply_html(
            f"<b>{pe('✅')} Оплачено</b>\n\n<blockquote><b>{pe('💰')} +{rub_amount:.2f} RUB</b></blockquote>",
        )
        return
    await q.answer("Оплата не найдена. Попробуйте ещё раз через пару секунд.", show_alert=True)


async def on_deposit_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    msg = update.effective_message
    user = update.effective_user
    if not msg or not user or not msg.text:
        return
    if context.user_data.get("dep_await") != "rub":
        return
    raw = msg.text.strip().replace(",", ".").replace(" ", "")
    try:
        rub_amount = float(raw)
    except Exception:
        await msg.reply_html(f"<b>{pe('❗️')} Введите число</b>")
        return
    if rub_amount <= 0:
        await msg.reply_html(f"<b>{pe('❗️')} Сумма должна быть больше 0</b>")
        return
    token = _get_crypto_pay_token()
    if not token:
        await msg.reply_html(f"<b>{pe('❗️')} Нет CRYPTO_PAY_TOKEN</b>")
        return
    inv = await cryptopay_create_invoice(token, user.id, rub_amount)
    if not inv:
        await msg.reply_html(f"<b>{pe('❗️')} Не удалось создать счёт</b>")
        return
    invoice_id = int(inv.get("invoice_id"))
    pay_url = inv.get("pay_url") or inv.get("bot_invoice_url") or inv.get("mini_app_invoice_url")
    if not pay_url:
        await msg.reply_html(f"<b>{pe('❗️')} Нет ссылки на оплату</b>")
        return
    context.user_data.pop("dep_await", None)
    pending = context.application.bot_data.get("pending_dep")
    if not isinstance(pending, dict):
        pending = {}
        context.application.bot_data["pending_dep"] = pending
    pending[str(invoice_id)] = {"user_id": user.id, "rub_amount": rub_amount, "_credited": False}
    try:
        asyncio.create_task(_auto_check_invoice(context.application, user.id, invoice_id, rub_amount))
    except Exception:
        pass
    await msg.reply_html(
        f"<b>{pe('👛')} Счёт на {rub_amount:.2f} RUB</b>\n\n"
        f"<blockquote><b>{pe('💡')} Оплатите любым способом (USDT/TON/…)</b></blockquote>\n\n"
        f"<b>{pe('📢')} После оплаты нажмите «Проверить оплату»</b>",
        reply_markup=kb_invoice(pay_url, invoice_id),
        disable_web_page_preview=True,
    )


# ─────────────────────  EXCHANGE  ─────────────────────

EXCHANGE_CURRENCIES = ("RUB", "UAH", "KZT", "BYN", "STARS", "USDT", "BTC")


def _ex_offer_store_app(context: ContextTypes.DEFAULT_TYPE) -> dict:
    st = context.application.bot_data.get("ex_offers")
    if not isinstance(st, dict):
        st = {}
        context.application.bot_data["ex_offers"] = st
    return st


def kb_exchange_offer(token: str, back_cb: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💱 Обмен валют", callback_data=f"ex_offer_{token}")],
        [InlineKeyboardButton(text="⬇️ Назад", callback_data=back_cb)],
    ])


def _ex_btn_label(cur: str, selected: bool) -> str:
    return f"✅ {cur}" if selected else cur


def _cur_emoji(cur: str) -> str:
    return {
        "RUB": "💸", "UAH": "💳", "KZT": "🫰", "BYN": "💵",
        "STARS": "⭐️", "USDT": "🪙", "BTC": "🪙",
    }.get(cur, "")


def kb_exchange_pick_from(selected: str | None = None) -> InlineKeyboardMarkup:
    selected = (selected or "").upper()
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            kbe(_ex_btn_label("RUB", selected == "RUB"), "ex_from_RUB"),
            kbe(_ex_btn_label("UAH", selected == "UAH"), "ex_from_UAH"),
        ],
        [
            kbe(_ex_btn_label("KZT", selected == "KZT"), "ex_from_KZT"),
            kbe(_ex_btn_label("BYN", selected == "BYN"), "ex_from_BYN"),
        ],
        [kbe(_ex_btn_label("STARS", selected == "STARS"), "ex_from_STARS")],
        [
            kbe(_ex_btn_label("USDT", selected == "USDT"), "ex_from_USDT"),
            kbe(_ex_btn_label("BTC", selected == "BTC"), "ex_from_BTC"),
        ],
        [kbe("⬇️ Назад", "exchange_cancel")],
    ])


def kb_exchange_pick_to(selected: str | None = None) -> InlineKeyboardMarkup:
    selected = (selected or "").upper()
    rows = [
        [
            kbe(_ex_btn_label("RUB", selected == "RUB"), "ex_to_RUB"),
            kbe(_ex_btn_label("UAH", selected == "UAH"), "ex_to_UAH"),
        ],
        [
            kbe(_ex_btn_label("KZT", selected == "KZT"), "ex_to_KZT"),
            kbe(_ex_btn_label("BYN", selected == "BYN"), "ex_to_BYN"),
        ],
        [kbe(_ex_btn_label("STARS", selected == "STARS"), "ex_to_STARS")],
        [
            kbe(_ex_btn_label("USDT", selected == "USDT"), "ex_to_USDT"),
            kbe(_ex_btn_label("BTC", selected == "BTC"), "ex_to_BTC"),
        ],
    ]
    if selected:
        rows.append([kbe("✅ Обменять", "ex_confirm")])
    rows.append([kbe("⬇️ Назад", "ex_back_amount")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


async def on_exchange(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    if not q or not q.from_user:
        return
    await q.answer()
    context.user_data["ex"] = {
        "step": "pick_from",
        "chat_id": q.message.chat_id if q.message else q.from_user.id,
        "message_id": q.message.message_id if q.message else 0,
    }
    context.user_data.pop("ex_await", None)
    await _edit_query_message(
        q,
        (
            f"<b>{pe('💱')} Обмен валют</b>\n\n"
            f"<blockquote><b>{pe('💭')} Выберите валюту, с которой будет обмен</b></blockquote>"
        ),
        reply_markup=kb_exchange_pick_from(),
    )


async def on_exchange_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    if not q:
        return
    await q.answer()
    context.user_data.pop("ex", None)
    context.user_data.pop("ex_await", None)
    if q.from_user:
        await _edit_query_message(q, balance_caption_html(q.from_user.id), reply_markup=kb_balance())


async def on_exchange_from_currency(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    if not q or not q.from_user:
        return
    await q.answer()
    cur = (q.data or "").replace("ex_from_", "", 1).upper()
    if cur not in EXCHANGE_CURRENCIES:
        return
    st = context.user_data.get("ex")
    if not isinstance(st, dict):
        st = {}
    st["from"] = cur
    st["step"] = "await_amount"
    st["chat_id"] = q.message.chat_id if q.message else q.from_user.id
    st["message_id"] = q.message.message_id if q.message else 0
    context.user_data["ex"] = st
    context.user_data["ex_await"] = "amount"
    await _edit_query_message(
        q,
        (
            f"<b>{pe('💱')} Обмен валют</b>\n\n"
            f"<blockquote>"
            f"<b>{pe('✅')} Валюта списания:</b> <code>{html.escape(cur)}</code>\n"
            f"<b>{pe('💰')} Теперь введите сумму для обмена</b>"
            f"</blockquote>"
        ),
        reply_markup=kb_exchange_pick_from(cur),
    )


async def on_exchange_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    msg = update.effective_message
    user = update.effective_user
    if not msg or not user or not msg.text:
        return
    if context.user_data.get("ex_await") != "amount":
        return
    st = context.user_data.get("ex")
    if not isinstance(st, dict):
        return
    from_cur = str(st.get("from") or "").upper()
    if from_cur not in EXCHANGE_CURRENCIES:
        return
    raw = msg.text.strip().replace(",", ".").replace(" ", "")
    try:
        amount = float(raw)
    except Exception:
        await msg.reply_html(f"<b>{pe('❗️')} Введите число</b>")
        return
    if amount <= 0:
        await msg.reply_html(f"<b>{pe('❗️')} Сумма должна быть больше 0</b>")
        return
    bal = _get_balance(user.id).get(from_cur, 0.0)
    if bal + 1e-9 < amount:
        await msg.reply_html(
            f"<b>{pe('❗️')} Недостаточно средств</b>\n\n"
            f"<blockquote><b>{pe('💰')} Доступно:</b> <code>{bal:.6f}</code> {html.escape(from_cur)}</blockquote>"
        )
        return
    try:
        await msg.delete()
    except Exception:
        pass
    st["amount"] = amount
    st["step"] = "pick_to"
    context.user_data["ex"] = st
    context.user_data.pop("ex_await", None)
    chat_id = st.get("chat_id")
    message_id = st.get("message_id")
    text = (
        f"<b>{pe('💱')} Обмен валют</b>\n\n"
        f"<blockquote>"
        f"<b>{pe('💸')} Списать:</b> <code>{amount:.6f}</code> {html.escape(from_cur)}\n"
        f"<b>{pe('💭')} Выберите валюту, в которую будет обмен</b>"
        f"</blockquote>"
    )
    if chat_id and message_id:
        try:
            await context.bot.edit_message_caption(
                chat_id=chat_id,
                message_id=message_id,
                caption=text,
                parse_mode=ParseMode.HTML,
                reply_markup=kb_exchange_pick_to(),
            )
            return
        except Exception:
            pass
    await msg.reply_html(text, reply_markup=kb_exchange_pick_to())


async def on_exchange_to_currency(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    if not q or not q.from_user:
        return
    await q.answer()
    st = context.user_data.get("ex")
    if not isinstance(st, dict):
        return
    to_cur = (q.data or "").replace("ex_to_", "", 1).upper()
    from_cur = str(st.get("from") or "").upper()
    amount = float(st.get("amount") or 0.0)
    if to_cur not in EXCHANGE_CURRENCIES or from_cur not in EXCHANGE_CURRENCIES or amount <= 0:
        return
    if to_cur == from_cur:
        await q.answer("Нельзя выбрать ту же валюту", show_alert=True)
        return
    st["to"] = to_cur
    st["step"] = "confirm"
    context.user_data["ex"] = st
    await _edit_query_message(
        q,
        (
            f"<b>{pe('💱')} Обмен валют</b>\n\n"
            f"<blockquote>"
            f"<b>{pe('💸')} Списать:</b> <code>{amount:.6f}</code> {html.escape(from_cur)}\n"
            f"<b>{pe('💰')} Получить:</b> <code>{html.escape(to_cur)}</code>\n"
            f"<b>{pe('💡')} Проверьте данные и нажмите «Обменять»</b>"
            f"</blockquote>"
        ),
        reply_markup=kb_exchange_pick_to(to_cur),
    )


async def on_exchange_back_amount(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    if not q or not q.from_user:
        return
    await q.answer()
    st = context.user_data.get("ex")
    if not isinstance(st, dict):
        return
    from_cur = str(st.get("from") or "").upper()
    if from_cur not in EXCHANGE_CURRENCIES:
        from_cur = None
    st.pop("to", None)
    st.pop("amount", None)
    st["step"] = "await_amount"
    context.user_data["ex"] = st
    context.user_data["ex_await"] = "amount"
    await _edit_query_message(
        q,
        (
            f"<b>{pe('💱')} Обмен валют</b>\n\n"
            f"<blockquote>"
            f"<b>{pe('✅')} Валюта списания:</b> <code>{html.escape(from_cur or 'RUB')}</code>\n"
            f"<b>{pe('💰')} Введите сумму для обмена</b>"
            f"</blockquote>"
        ),
        reply_markup=kb_exchange_pick_from(from_cur),
    )


async def on_exchange_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    if not q or not q.from_user:
        return
    await q.answer()
    st = context.user_data.get("ex")
    if not isinstance(st, dict):
        return
    from_cur = str(st.get("from") or "").upper()
    to_cur = str(st.get("to") or "").upper()
    amount = float(st.get("amount") or 0.0)
    if from_cur not in EXCHANGE_CURRENCIES or to_cur not in EXCHANGE_CURRENCIES or amount <= 0:
        await q.answer("Данные обмена устарели", show_alert=True)
        return
    if from_cur == to_cur:
        await q.answer("Выберите другую валюту", show_alert=True)
        return
    quote = await convert_currency_amount(context, amount, from_cur, to_cur)
    if quote is None:
        await q.answer("Не удалось получить курс", show_alert=True)
        if q.message:
            await q.message.reply_html(f"<b>{pe('❗️')} Не удалось получить курс обмена. Попробуйте позже.</b>")
        return
    rub_amount, out_amount = quote
    bal = _get_balance(q.from_user.id).get(from_cur, 0.0)
    if bal + 1e-9 < amount:
        await q.answer("Недостаточно средств", show_alert=True)
        if q.message:
            await q.message.reply_html(
                f"<b>{pe('❗️')} Недостаточно {html.escape(from_cur)}</b>\n\n"
                f"<blockquote><b>{pe('💰')} Доступно:</b> <code>{bal:.6f}</code> {html.escape(from_cur)}</blockquote>"
            )
        return
    if not _deduct_balance(q.from_user.id, from_cur, amount):
        await q.answer("Ошибка списания", show_alert=True)
        return
    _add_balance(q.from_user.id, to_cur, out_amount)
    context.user_data.pop("ex", None)
    context.user_data.pop("ex_await", None)
    await _edit_query_message(
        q,
        (
            f"<b>{pe('✅')} Валюта обменена</b>\n\n"
            f"<blockquote>"
            f"<b>{pe('💸')} Списано:</b> <code>{amount:.6f}</code> {html.escape(from_cur)}\n"
            f"<b>{pe('💰')} Получено:</b> <code>{out_amount:.6f}</code> {html.escape(to_cur)}\n"
            f"<b>{pe('💡')} Эквивалент:</b> <code>{rub_amount:.2f}</code> RUB"
            f"</blockquote>"
        ),
        reply_markup=kb_balance(),
    )


async def on_exchange_offer(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    if not q or not q.from_user:
        return
    await q.answer()
    tok = (q.data or "").replace("ex_offer_", "", 1)
    store = _ex_offer_store_app(context)
    item = store.get(tok)
    if not isinstance(item, dict):
        await q.answer("Предложение устарело", show_alert=True)
        return
    if int(item.get("user_id") or 0) not in (0, q.from_user.id):
        await q.answer("Это предложение не для вас", show_alert=True)
        return
    to_cur = str(item.get("to") or "").upper()
    try:
        amount = float(item.get("amount") or 0.0)
    except Exception:
        amount = 0.0
    if not to_cur or amount <= 0:
        await q.answer("Ошибка предложения", show_alert=True)
        return
    rub_needed = await rub_needed_for_currency(context, to_cur, amount)
    if rub_needed is None:
        await q.answer("Не удалось получить курс", show_alert=True)
        if q.message:
            await q.message.reply_html(
                f"<b>{pe('❗️')} Не удалось получить курс обмена</b>\n\n<b>Попробуйте чуть позже.</b>"
            )
        return
    if not _deduct_balance(q.from_user.id, "RUB", float(rub_needed)):
        bal = _get_balance(q.from_user.id).get("RUB", 0.0)
        await q.answer("Недостаточно RUB", show_alert=True)
        if q.message:
            await q.message.reply_html(
                f"<b>{pe('❗️')} Недостаточно RUB для обмена</b>\n\n"
                f"<blockquote><b>{pe('💰')} Нужно:</b> <code>{float(rub_needed):.2f}</code> RUB\n"
                f"<b>{pe('💰')} Доступно:</b> <code>{bal:.2f}</code> RUB</blockquote>"
            )
        return
    _add_balance(q.from_user.id, to_cur, float(amount))
    store.pop(tok, None)
    await context.bot.send_message(
        chat_id=q.message.chat_id if q.message else q.from_user.id,
        text=(
            f"<b>{pe('✅')} Обмен выполнен</b>\n\n"
            f"<blockquote>"
            f"<b>{pe('💱')} -{float(rub_needed):.2f} RUB</b>\n"
            f"<b>{pe('💰')} +{amount} {html.escape(to_cur)}</b>"
            f"</blockquote>\n\n"
            f"<b>{pe('💡')} Теперь повторите создание сделки</b>"
        ),
        parse_mode=ParseMode.HTML,
    )
    await q.answer("Обмен выполнен", show_alert=True)


# ─────────────────────  WITHDRAW  ─────────────────────

def kb_withdraw_currency() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            kbe("RUB", "wd_cur_RUB"),
            kbe("UAH", "wd_cur_UAH"),
        ],
        [
            kbe("KZT", "wd_cur_KZT"),
            kbe("BYN", "wd_cur_BYN"),
        ],
        [kbe("⭐️ STARS", "wd_cur_STARS")],
        [
            kbe("🪙 USDT", "wd_cur_USDT"),
            kbe("🪙 BTC", "wd_cur_BTC"),
        ],
        [kbe("⬇️ Назад", "withdraw_back")],
    ])


async def on_withdraw(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    if not q or not q.from_user:
        return
    await q.answer()
    if _count_completed_deals(q.from_user.id) < 1:
        await _edit_query_message(q, balance_caption_html(q.from_user.id), reply_markup=kb_balance())
        return
    context.user_data["wd"] = {}
    await _edit_query_message(
        q,
        f"<b>{pe('💱')} Вывод средств</b>\n\n<blockquote><b>{pe('🏦')} Выберите валюту вывода</b></blockquote>",
        reply_markup=kb_withdraw_currency(),
    )


async def on_withdraw_back(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    if not q or not q.from_user:
        return
    await q.answer()
    await _edit_query_message(q, balance_caption_html(q.from_user.id), reply_markup=kb_balance())


async def on_wd_currency(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    if not q or not q.from_user:
        return
    await q.answer()
    cur = (q.data or "").replace("wd_cur_", "", 1)
    if cur not in ("RUB", "UAH", "KZT", "BYN", "STARS", "USDT", "BTC"):
        return
    context.user_data["wd"] = {"currency": cur}
    context.user_data["wd_await"] = "amount"
    await q.message.reply_html(
        f"<b>{pe('💰')} Введите сумму для вывода ({html.escape(cur)}):</b>",
        reply_markup=kb_one_back("withdraw_back"),
    )


async def on_withdraw_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    msg = update.effective_message
    user = update.effective_user
    if not msg or not user or not msg.text:
        return
    if context.user_data.get("wd_await") != "amount":
        return
    wd = context.user_data.get("wd")
    if not isinstance(wd, dict) or not wd.get("currency"):
        return
    cur = str(wd["currency"])
    raw = msg.text.strip().replace(",", ".")
    try:
        amt = float(raw)
    except ValueError:
        await msg.reply_html(f"<b>{pe('❗️')} Введите число</b>")
        return
    if amt <= 0:
        await msg.reply_html(f"<b>{pe('❗️')} Сумма должна быть больше 0</b>")
        return
    bal = _get_balance(user.id).get(cur, 0.0)
    if bal + 1e-9 < amt:
        await msg.reply_html(
            f"<b>{pe('❗️')} Недостаточно средств</b>\n\n"
            f"<blockquote><b>Доступно:</b> <code>{bal}</code> {html.escape(cur)}</blockquote>",
        )
        return
    _deduct_balance(user.id, cur, amt)
    context.user_data.pop("wd_await", None)
    await msg.reply_html(
        f"<b>{pe('✅')} Ожидайте вывода…</b>\n\n"
        f"<blockquote><b>{pe('💰')} Сумма:</b> <code>{amt}</code> {html.escape(cur)}</blockquote>",
    )


# ─────────────────────  REQS  ─────────────────────

def reqs_caption_html(user_id: int) -> str:
    r = _get_user_reqs(user_id)
    ton = html.escape(r.get("ton", "—") or "—")
    card = html.escape(r.get("card", "—") or "—")
    stars = html.escape(r.get("stars", "—") or "—")
    usdt = html.escape(r.get("usdt", "—") or "—")
    btc = html.escape(r.get("btc", "—") or "—")
    return (
        f"<b>{pe('📌')} Мои реквизиты</b>\n\n"
        f"<blockquote>"
        f"<b>{pe('💎')} TON-кошелёк:</b> {ton}\n"
        f"<b>{pe('💳')} Карта:</b> {card}\n"
        f"<b>{pe('⭐️')} Stars:</b> {stars}\n"
        f"<b>{pe_id('🪙', '6039802097916974085')} USDT (TRC20):</b> {usdt}\n"
        f"<b>{pe_id('🪙', '5816788957614053645')} BTC:</b> {btc}"
        f"</blockquote>"
    )


def kb_reqs() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            kbe("💎 TON-кошелёк", "req_edit_ton"),
            kbe("💳 Карта", "req_edit_card"),
        ],
        [kbe("⭐️ Stars", "req_edit_stars")],
        [
            kbe("🪙 USDT (TRC20)", "req_edit_usdt"),
            kbe("🪙 BTC", "req_edit_btc"),
        ],
        [kbe("⬇️ Назад", "req_back")],
    ])


def kb_cancel() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[kbe("⬇️ Отмена", "req_cancel")]])


def kb_saved() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[kbe("📞 Назад в профиль", "req_go_profile")]])


def _awaiting_prompt(symbol: str, label: str) -> str:
    return f"<b>{pe(symbol)} Введите {label}:</b>"


async def on_my_reqs(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    if not q or not q.from_user:
        return
    await q.answer()
    context.user_data["reqs_panel"] = {
        "chat_id": q.message.chat_id if q.message else q.from_user.id,
        "message_id": q.message.message_id if q.message else 0,
    }
    await _edit_query_message(q, reqs_caption_html(q.from_user.id), reply_markup=kb_reqs())


async def on_req_back(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    if not q or not q.from_user:
        return
    await q.answer()
    context.user_data.pop("awaiting_req", None)
    await _edit_query_message(
        q,
        welcome_caption_html(q.from_user.id),
        reply_markup=kb_welcome(q.from_user.id),
    )


async def _begin_awaiting(update: Update, context: ContextTypes.DEFAULT_TYPE, key: str, prompt_html: str) -> None:
    q = update.callback_query
    if not q or not q.message:
        return
    await q.answer()
    context.user_data["awaiting_req"] = key
    context.user_data["reqs_panel"] = {"chat_id": q.message.chat_id, "message_id": q.message.message_id}
    await q.message.reply_html(prompt_html, reply_markup=kb_cancel())


async def on_req_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    if not q:
        return
    await q.answer("Отменено")
    context.user_data.pop("awaiting_req", None)
    try:
        await q.message.delete()
    except Exception:
        pass


async def on_req_go_profile(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    if not q or not q.from_user:
        return
    await q.answer()
    panel = context.user_data.get("reqs_panel") or {}
    chat_id = panel.get("chat_id")
    message_id = panel.get("message_id")
    if chat_id and message_id:
        try:
            await context.bot.edit_message_caption(
                chat_id=chat_id,
                message_id=message_id,
                caption=reqs_caption_html(q.from_user.id),
                parse_mode=ParseMode.HTML,
                reply_markup=kb_reqs(),
            )
        except Exception:
            pass
    try:
        await q.message.delete()
    except Exception:
        pass


async def on_req_edit_ton(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await _begin_awaiting(update, context, "ton", _awaiting_prompt("💎", "TON-кошелёк"))


async def on_req_edit_card(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await _begin_awaiting(update, context, "card", _awaiting_prompt("💳", "номер карты"))


async def on_req_edit_stars(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await _begin_awaiting(
        update,
        context,
        "stars",
        f"<b>{pe('⭐️')} Введите Stars (юзернейм кому приходят звезды):</b>",
    )


async def on_req_edit_usdt(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await _begin_awaiting(
        update,
        context,
        "usdt",
        f"<b>{pe_id('🪙', '6039802097916974085')} Введите USDT (TRC20):</b>",
    )


async def on_req_edit_btc(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await _begin_awaiting(
        update,
        context,
        "btc",
        f"<b>{pe_id('🪙', '5816788957614053645')} Введите BTC:</b>",
    )


async def on_reqs_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    msg = update.effective_message
    user = update.effective_user
    if not msg or not user or not msg.text:
        return
    key = context.user_data.get("awaiting_req")
    if not key:
        return
    value = msg.text.strip()
    if not value:
        return
    _set_user_req(user.id, str(key), value)
    context.user_data.pop("awaiting_req", None)
    panel = context.user_data.get("reqs_panel") or {}
    chat_id = panel.get("chat_id")
    message_id = panel.get("message_id")
    if chat_id and message_id:
        try:
            await context.bot.edit_message_caption(
                chat_id=chat_id,
                message_id=message_id,
                caption=reqs_caption_html(user.id),
                parse_mode=ParseMode.HTML,
                reply_markup=kb_reqs(),
            )
        except Exception:
            pass
    await msg.reply_html("<b>✅ Сохранено</b>", reply_markup=kb_saved())


# ─────────────────────  REFS / LANG  ─────────────────────

def kb_refs_empty() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[kbe("⬇️ Назад", "bal_back")]])


def kb_lang() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[kbe("⬇️ Назад", "bal_back")]])


async def on_refs(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    if not q or not q.from_user:
        return
    await q.answer()
    uid = q.from_user.id
    bot_username = await _get_bot_username(context)
    ref_link = f"https://t.me/{bot_username}?start={uid}"
    refs = _load_json(REFS_PATH)
    ref_entry = refs.get(str(uid))
    ref_count = 0
    ref_earned = 0.0
    if isinstance(ref_entry, dict):
        refs_list = ref_entry.get("referrals") or []
        ref_count = len(refs_list) if isinstance(refs_list, list) else 0
        try:
            ref_earned = float(ref_entry.get("earned") or 0.0)
        except Exception:
            ref_earned = 0.0
    await _edit_query_message(
        q,
        (
            f"<b>{pe('👥')} {tr(uid, 'ref_title')}</b>\n\n"
            f"<blockquote>"
            f"<b>{tr(uid, 'ref_link')}:</b>\n<code>{ref_link}</code>\n\n"
            f"<b>{tr(uid, 'ref_count')}:</b> <code>{ref_count}</code>\n"
            f"<b>{tr(uid, 'ref_earned')}:</b> <code>{ref_earned:.2f}</code> RUB\n\n"
            f"<b>{pe('💡')} {tr(uid, 'ref_bonus')}</b>"
            f"</blockquote>"
        ),
        reply_markup=kb_refs_empty(),
    )


async def on_lang(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    if not q or not q.from_user:
        return
    await q.answer()
    uid = q.from_user.id
    cur = _get_lang(uid)
    ru_mark = "✅ " if cur == "ru" else ""
    en_mark = "✅ " if cur == "en" else ""
    await _edit_query_message(
        q,
        (
            f"<b>{tr(uid, 'lang_title')}</b>\n\n"
            f"<blockquote>{tr(uid, 'lang_choose')}\n\n"
            f"<b>{tr(uid, 'lang_current')}:</b> "
            f"{'🇷🇺 Русский' if cur == 'ru' else '🇬🇧 English'}</blockquote>"
        ),
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=f"{ru_mark}🇷🇺 Русский", callback_data="lang_set_ru")],
            [InlineKeyboardButton(text=f"{en_mark}🇬🇧 English", callback_data="lang_set_en")],
            [InlineKeyboardButton(text="⬇️ Назад", callback_data="bal_back")],
        ]),
    )


async def on_lang_set(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    if not q or not q.from_user:
        return
    await q.answer()
    lang = (q.data or "").replace("lang_set_", "")
    if lang in ("ru", "en"):
        _set_lang(q.from_user.id, lang)
    await on_lang(update, context)


# ─────────────────────  DEAL HELPERS  ─────────────────────

def _new_deal_id() -> str:
    alphabet = "abcdefghijklmnopqrstuvwxyz0123456789"
    return "".join(secrets.choice(alphabet) for _ in range(10))


async def _get_bot_username(context: ContextTypes.DEFAULT_TYPE) -> str:
    cached = context.application.bot_data.get("bot_username")
    if isinstance(cached, str) and cached:
        return cached
    me = await context.bot.get_me()
    uname = (me.username or "").strip()
    if uname:
        context.application.bot_data["bot_username"] = uname
        return uname
    return "playerokbot"


def _deal_link(username: str, deal_id: str) -> str:
    return f"https://t.me/{username}?start=deal_{deal_id}"


def _deal_status_label(status: str) -> str:
    return {
        "created": "ожидает второго участника",
        "joined": "участники собраны",
        "paid": "оплачено покупателем",
        "delivered": "продавец передал товар",
        "completed": "завершена",
        "cancelled": "отменена",
    }.get(status, status)


def _deal_role_name(role: str) -> str:
    return {"buyer": "Покупатель", "seller": "Продавец"}.get(role, role)


def warn_no_card_caption_html() -> str:
    return f"<b>{pe('❗️')} Сначала добавьте данные карты в «Мои реквизиты».</b>"


def warn_no_stars_caption_html() -> str:
    return f"<b>{pe('❗️')} Сначала добавьте Stars в «Мои реквизиты».</b>"


def warn_no_crypto_caption_html() -> str:
    return f"<b>{pe('❗️')} Сначала добавьте USDT (TRC20) или BTC в «Мои реквизиты».</b>"


def deal_role_caption_html() -> str:
    return (
        f"<b>{pe('💼')} Новая сделка</b>\n\n"
        f"<blockquote><b>{pe('💭')} Кем вы выступаете в этой сделке?</b></blockquote>\n\n"
        f"<b>{pe('👑')} Продавец</b> — вы продаёте товар/услугу и получаете оплату.\n"
        f"<b>{pe('🛒')} Покупатель</b> — вы платите и получаете товар/услугу."
    )


def kb_deal_role() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            kbe("🛒 Я покупатель", "deal_role_buyer"),
            kbe("👑 Я продавец", "deal_role_seller"),
        ],
        [kbe("⬇️ Назад", "deal_back")],
    ])


def deal_payment_caption_html() -> str:
    return (
        f"<b>{pe('1⃣')} Способ оплаты:</b>\n\n"
        f"<blockquote><b>{pe('💭')} Каким способом вы хотите оплатить?</b></blockquote>"
    )


def deal_seller_payment_caption_html() -> str:
    return (
        f"<b>{pe('1⃣')} Способ получения оплаты:</b>\n\n"
        f"<blockquote><b>{pe('💭')} Куда вы хотите получить оплату?</b></blockquote>"
    )


def kb_deal_payment() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            kbe("💳 Карта", "deal_pay_card"),
            kbe("⭐️ Stars", "deal_pay_stars"),
        ],
        [kbe("🪙 Крипта", "deal_pay_crypto")],
        [kbe("⬇️ Назад", "deal_pay_back")],
    ])


def kb_deal_seller_payment() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            kbe("💳 Карта", "deal_sell_pay_card"),
            kbe("⭐️ Stars", "deal_sell_pay_stars"),
        ],
        [kbe("🪙 Крипта", "deal_sell_pay_crypto")],
        [kbe("⬇️ Назад", "deal_pay_back")],
    ])


def deal_card_currency_caption_html() -> str:
    return f"<b>{pe('🏦')} Выберите валюту карты:</b>"


def kb_deal_card_currency(back_cb: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            kbe("RUB", "deal_cur_RUB"),
            kbe("UAH", "deal_cur_UAH"),
        ],
        [
            kbe("KZT", "deal_cur_KZT"),
            kbe("BYN", "deal_cur_BYN"),
        ],
        [kbe("⬇️ Назад", back_cb)],
    ])


def deal_amount_prompt_html(cur: str) -> str:
    return f"<b>{pe('💰')} Введите сумму в {html.escape(cur)}:</b>"


def deal_desc_prompt_html() -> str:
    return (
        f"<b>{pe('✍️')} Опишите предмет сделки:</b>\n\n"
        f"<blockquote>"
        f"Например: https://t.me/nft/PlushPepe-111\n"
        f"или просто текстовое описание товара"
        f"</blockquote>"
    )


def deal_card_html(deal: dict, viewer_id: int) -> str:
    deal_id = html.escape(str(deal.get("id", "")))
    status = str(deal.get("status", "created"))
    buyer_id = deal.get("buyer_id")
    seller_id = deal.get("seller_id")
    cur = str(deal.get("currency") or "")
    amount = deal.get("amount")
    desc = str(deal.get("desc") or "")
    creator_role = str(deal.get("creator_role") or "")
    share_link = str(deal.get("share_link") or "")

    who = "—"
    if viewer_id and viewer_id == buyer_id:
        who = f"{pe('🛒')} {_deal_role_name('buyer')}"
    elif viewer_id and viewer_id == seller_id:
        who = f"{pe('👑')} {_deal_role_name('seller')}"
    elif viewer_id and viewer_id == int(deal.get("creator_id") or 0):
        who = f"{pe('🧑‍🎓')} Создатель ({html.escape(_deal_role_name(creator_role))})"

    if cur == "RUB":
        cur_icon = pe("🇷🇺")
    elif cur in ("UAH", "KZT", "BYN"):
        cur_icon = html.escape({"UAH": "🇺🇦", "KZT": "🇰🇿", "BYN": "🇧🇾"}[cur])
    elif cur == "STARS":
        cur_icon = pe("⭐️")
    elif cur == "USDT":
        cur_icon = pe_id("🪙", "6039802097916974085")
    elif cur == "BTC":
        cur_icon = pe_id("🪙", "5816788957614053645")
    else:
        cur_icon = html.escape(cur or "—")

    b_line = f"<code>{buyer_id}</code>" if buyer_id else "<i>нет</i>"
    s_line = f"<code>{seller_id}</code>" if seller_id else "<i>нет</i>"

    hint = ""
    if viewer_id and viewer_id == seller_id and status in ("paid", "joined"):
        hint = (
            f"\n\n<blockquote>"
            f"<b>{pe('📦')} Инструкция для продавца:</b>\n"
            f"Передайте подарок менеджеру <code>@playerokspr</code>, "
            f"затем нажмите кнопку <b>«Я передал»</b>."
            f"</blockquote>"
        )
    elif viewer_id and viewer_id == buyer_id and status == "delivered":
        hint = (
            f"\n\n<blockquote>"
            f"<b>{pe('💡')} Важно для покупателя:</b>\n"
            f"Перед нажатием <b>«Подтвердить получение»</b> проверьте, что подарок "
            f"из сделки действительно получен юзером <code>@playerokspr</code>.\n"
            f"После завершения сделки подарок автоматически придёт вам в ЛС "
            f"(если юзернейм указан в профиле)."
            f"</blockquote>"
        )

    payment_notice = ""
    if status == "paid" and viewer_id and viewer_id == buyer_id:
        payment_notice = (
            f"\n\n{pe('🎉')}{pe('🎉')}{pe('🎉')}{pe('🟢')}{pe('🎉')}{pe('🎉')}{pe('🎉')}\n"
            f"<b>{pe('✅')} ОПЛАТА ПОЛУЧЕНА</b>\n"
            f"{pe('🟢')} <b>Сделка перешла в статус «Оплачена»</b>\n"
            f"{pe('💡')} Ожидайте передачи товара от продавца\n"
            f"{pe('🤝')} Продавец свяжется с менеджером @playerokspr\n"
            f"{pe('🎉')}{pe('🎉')}{pe('🎉')}{pe('🟢')}{pe('🎉')}{pe('🎉')}{pe('🎉')}"
        )

    return (
        f"<b>{pe('💼')} Сделка <code>#{deal_id}</code></b>\n\n"
        f"<blockquote>"
        f"<b>{pe('📈')} Статус:</b> {_deal_status_label(status)}\n"
        f"<b>{pe('🧩')} Вы:</b> {who}\n\n"
        f"<b>{pe('🛒')} Покупатель:</b> {b_line}\n"
        f"<b>{pe('👑')} Продавец:</b> {s_line}\n\n"
        f"<b>{cur_icon} Валюта:</b> {html.escape(cur or '—')}\n"
        f"<b>{pe('💰')} Сумма:</b> {html.escape(str(amount))}\n"
        f"<b>{pe('✍️')} Описание:</b> {html.escape(desc) if desc else '—'}"
        f"</blockquote>\n\n"
        f"<b>{pe('🔗')} Ссылка для второго участника:</b>\n"
        f"{html.escape(share_link)}"
        f"{hint}"
        f"{payment_notice}"
    )


def kb_deal_actions(deal: dict, viewer_id: int) -> InlineKeyboardMarkup:
    deal_id = str(deal.get("id", ""))
    status = str(deal.get("status", "created"))
    buyer_id = deal.get("buyer_id")
    seller_id = deal.get("seller_id")

    rows: list[list[InlineKeyboardButton]] = []
    can_cancel = status not in ("completed", "cancelled")

    if status == "created":
        if viewer_id and viewer_id not in (buyer_id, seller_id) and viewer_id != deal.get("creator_id"):
            rows.append([kbe("🧩 Присоединиться к сделке", f"deal_join_{deal_id}")])

    if status in ("joined", "paid", "delivered"):
        if viewer_id and viewer_id == buyer_id and status == "joined":
            rows.append([kbe("✅ Подтвердить получение", f"deal_paid_{deal_id}")])
        if viewer_id and viewer_id == seller_id and status in ("paid", "joined"):
            rows.append([kbe("📦 Я передал менеджеру", f"deal_delivered_{deal_id}")])
        if viewer_id and viewer_id == buyer_id and status == "delivered":
            rows.append([kbe("✅ Подтвердить получение", f"deal_complete_{deal_id}")])

    if can_cancel:
        rows.append([kbe("🚫 Отменить сделку", f"deal_cancel_{deal_id}")])

    rows.append([kbe("⬇️ Назад", "my_deals")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ─────────────────────  DEAL HANDLERS  ─────────────────────

async def on_deal_create(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    if not q or not q.from_user:
        return
    await q.answer()
    context.user_data.pop("deal_flow", None)
    context.user_data.pop("deal_await", None)
    await _edit_query_message(q, deal_role_caption_html(), reply_markup=kb_deal_role())


async def on_deal_back(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    if not q or not q.from_user:
        return
    await q.answer()
    context.user_data.pop("deal_flow", None)
    context.user_data.pop("deal_await", None)
    await _edit_query_message(
        q,
        welcome_caption_html(q.from_user.id),
        reply_markup=kb_welcome(q.from_user.id),
    )


async def on_deal_pay_back(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    if not q or not q.from_user:
        return
    await q.answer()
    context.user_data.pop("deal_flow", None)
    await _edit_query_message(q, deal_role_caption_html(), reply_markup=kb_deal_role())


async def on_deal_role_buyer(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    if not q or not q.from_user:
        return
    await q.answer()
    context.user_data["deal_flow"] = {"role": "buyer"}
    await _edit_query_message(q, deal_payment_caption_html(), reply_markup=kb_deal_payment())


async def on_deal_role_seller(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    if not q or not q.from_user:
        return
    await q.answer()
    context.user_data["deal_flow"] = {"role": "seller"}
    await _edit_query_message(q, deal_seller_payment_caption_html(), reply_markup=kb_deal_seller_payment())


async def on_deal_pay_card(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    if not q or not q.from_user:
        return
    await q.answer()
    reqs = _get_user_reqs(q.from_user.id)
    card = (reqs.get("card") or "").strip()
    if not card or card == "—":
        await _edit_query_message(q, warn_no_card_caption_html(), reply_markup=kb_one_back("deal_role_buyer"))
        return
    context.user_data["deal_flow"] = {"role": "buyer", "pay": "card"}
    await _edit_query_message(
        q,
        deal_card_currency_caption_html(),
        reply_markup=kb_deal_card_currency(back_cb="deal_role_buyer"),
    )


async def on_deal_pay_stars(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    if not q or not q.from_user:
        return
    await q.answer()
    reqs = _get_user_reqs(q.from_user.id)
    stars = (reqs.get("stars") or "").strip()
    if not stars or stars == "—":
        await _edit_query_message(q, warn_no_stars_caption_html(), reply_markup=kb_one_back("deal_role_buyer"))
        return
    context.user_data["deal_flow"] = {"role": "buyer", "pay": "stars", "currency": "STARS"}
    context.user_data["deal_await"] = "amount"
    await q.message.reply_html(deal_amount_prompt_html("STARS"), reply_markup=kb_one_back("deal_amount_back"))


async def on_deal_pay_crypto(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    if not q or not q.from_user:
        return
    await q.answer()
    reqs = _get_user_reqs(q.from_user.id)
    usdt = (reqs.get("usdt") or "").strip()
    btc = (reqs.get("btc") or "").strip()
    if (not usdt or usdt == "—") and (not btc or btc == "—"):
        await _edit_query_message(q, warn_no_crypto_caption_html(), reply_markup=kb_one_back("deal_role_buyer"))
        return
    context.user_data["deal_flow"] = {"role": "buyer", "pay": "crypto"}
    await _edit_query_message(
        q,
        f"<b>{pe_id('🪙', '6039802097916974085')} / {pe_id('🪙', '5816788957614053645')} Выберите криптовалюту:</b>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [
                kbe("USDT (TRC20)", "deal_crypto_USDT"),
                kbe("BTC", "deal_crypto_BTC"),
            ],
            [kbe("⬇️ Назад", "deal_role_buyer")],
        ]),
    )


async def on_deal_sell_pay_card(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    if not q or not q.from_user:
        return
    await q.answer()
    reqs = _get_user_reqs(q.from_user.id)
    card = (reqs.get("card") or "").strip()
    if not card or card == "—":
        await _edit_query_message(q, warn_no_card_caption_html(), reply_markup=kb_one_back("deal_role_seller"))
        return
    context.user_data["deal_flow"] = {"role": "seller", "pay": "card"}
    await _edit_query_message(
        q,
        deal_card_currency_caption_html(),
        reply_markup=kb_deal_card_currency(back_cb="deal_role_seller"),
    )


async def on_deal_sell_pay_stars(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    if not q or not q.from_user:
        return
    await q.answer()
    reqs = _get_user_reqs(q.from_user.id)
    stars = (reqs.get("stars") or "").strip()
    if not stars or stars == "—":
        await _edit_query_message(q, warn_no_stars_caption_html(), reply_markup=kb_one_back("deal_role_seller"))
        return
    context.user_data["deal_flow"] = {"role": "seller", "pay": "stars", "currency": "STARS"}
    context.user_data["deal_await"] = "amount"
    await q.message.reply_html(deal_amount_prompt_html("STARS"), reply_markup=kb_one_back("deal_amount_back"))


async def on_deal_sell_pay_crypto(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    if not q or not q.from_user:
        return
    await q.answer()
    reqs = _get_user_reqs(q.from_user.id)
    usdt = (reqs.get("usdt") or "").strip()
    btc = (reqs.get("btc") or "").strip()
    if (not usdt or usdt == "—") and (not btc or btc == "—"):
        await _edit_query_message(q, warn_no_crypto_caption_html(), reply_markup=kb_one_back("deal_role_seller"))
        return
    context.user_data["deal_flow"] = {"role": "seller", "pay": "crypto"}
    await _edit_query_message(
        q,
        f"<b>{pe_id('🪙', '6039802097916974085')} / {pe_id('🪙', '5816788957614053645')} Выберите криптовалюту:</b>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [
                kbe("USDT (TRC20)", "deal_crypto_USDT"),
                kbe("BTC", "deal_crypto_BTC"),
            ],
            [kbe("⬇️ Назад", "deal_role_seller")],
        ]),
    )


async def on_deal_crypto_pick(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    if not q or not q.from_user:
        return
    await q.answer()
    data = q.data or ""
    cur = data.replace("deal_crypto_", "", 1)
    if cur not in ("USDT", "BTC"):
        return
    reqs = _get_user_reqs(q.from_user.id)
    key = "usdt" if cur == "USDT" else "btc"
    val = (reqs.get(key) or "").strip()
    flow = context.user_data.get("deal_flow")
    if not isinstance(flow, dict):
        flow = {}
        context.user_data["deal_flow"] = flow
    role = flow.get("role", "buyer")
    back_cb = "deal_role_buyer" if role == "buyer" else "deal_role_seller"
    if not val or val == "—":
        await _edit_query_message(q, warn_no_crypto_caption_html(), reply_markup=kb_one_back(back_cb))
        return
    flow["currency"] = cur
    context.user_data["deal_await"] = "amount"
    await q.message.reply_html(deal_amount_prompt_html(cur), reply_markup=kb_one_back("deal_amount_back"))


async def on_deal_currency(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    if not q or not q.from_user:
        return
    await q.answer()
    data = q.data or ""
    cur = data.replace("deal_cur_", "", 1)
    if cur not in ("RUB", "UAH", "KZT", "BYN"):
        return
    flow = context.user_data.get("deal_flow")
    if not isinstance(flow, dict):
        flow = {}
        context.user_data["deal_flow"] = flow
    flow["currency"] = cur
    context.user_data["deal_await"] = "amount"
    await q.message.reply_html(deal_amount_prompt_html(cur), reply_markup=kb_one_back("deal_amount_back"))


async def on_deal_amount_back(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    if not q or not q.from_user:
        return
    await q.answer()
    flow = context.user_data.get("deal_flow") or {}
    role = flow.get("role", "buyer")
    cur = flow.get("currency")
    pay = flow.get("pay")
    context.user_data.pop("deal_await", None)
    if pay == "card" and cur in ("RUB", "UAH", "KZT", "BYN"):
        back_cb = "deal_role_buyer" if role == "buyer" else "deal_role_seller"
        await _edit_query_message(
            q,
            deal_card_currency_caption_html(),
            reply_markup=kb_deal_card_currency(back_cb=back_cb),
        )
    else:
        if role == "buyer":
            await _edit_query_message(q, deal_payment_caption_html(), reply_markup=kb_deal_payment())
        else:
            await _edit_query_message(q, deal_seller_payment_caption_html(), reply_markup=kb_deal_seller_payment())


async def on_deal_desc_back(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    if not q or not q.from_user:
        return
    await q.answer()
    flow = context.user_data.get("deal_flow") or {}
    cur = flow.get("currency")
    if not cur:
        return
    context.user_data["deal_await"] = "amount"
    await _edit_query_message(q, deal_amount_prompt_html(str(cur)), reply_markup=kb_one_back("deal_amount_back"))


async def on_deal_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    msg = update.effective_message
    user = update.effective_user
    if not msg or not user or not msg.text:
        return
    step = context.user_data.get("deal_await")
    if step not in ("amount", "desc"):
        return
    flow = context.user_data.get("deal_flow")
    if not isinstance(flow, dict):
        return

    if step == "amount":
        raw = msg.text.strip().replace(",", ".")
        try:
            amt = float(raw)
        except ValueError:
            await msg.reply_html(f"<b>{pe('❗️')} Введите число, например 3000</b>")
            return
        if amt <= 0:
            await msg.reply_html(f"<b>{pe('❗️')} Сумма должна быть больше 0</b>")
            return
        flow["amount"] = amt
        context.user_data["deal_await"] = "desc"
        await msg.reply_html(deal_desc_prompt_html(), reply_markup=kb_one_back("deal_desc_back"))
        return

    desc = msg.text.strip()
    if not desc:
        return
    flow["desc"] = desc
    context.user_data.pop("deal_await", None)

    creator_role = str(flow.get("role", "buyer"))
    cur = str(flow.get("currency") or "")
    try:
        amt = float(flow.get("amount") or 0.0)
    except Exception:
        amt = 0.0

    escrow_reserved = False
    if creator_role == "buyer":
        if not cur or amt <= 0:
            await msg.reply_html(f"<b>{pe('❗️')} Некорректные данные сделки</b>")
            return
        if not _deduct_balance(user.id, cur, amt):
            rub_needed = await rub_needed_for_currency(context, cur, amt)
            bal_cur = _get_balance(user.id).get(cur, 0.0)
            bal_rub = _get_balance(user.id).get("RUB", 0.0)
            if rub_needed is None:
                tok = secrets.token_urlsafe(6)
                store = _ex_offer_store_app(context)
                store[tok] = {"to": cur, "amount": float(amt)}
                await msg.reply_html(
                    f"<b>{pe('❗️')} Недостаточно средств</b>\n\n"
                    f"<blockquote>"
                    f"<b>{pe('💰')} Нужно:</b> <code>{amt}</code> {html.escape(cur)}\n"
                    f"<b>{pe('💰')} Доступно:</b> <code>{bal_cur}</code> {html.escape(cur)}\n"
                    f"<b>{pe('💰')} RUB:</b> <code>{bal_rub}</code>"
                    f"</blockquote>\n\n"
                    f"<b>{pe('💱')} Можно обменять RUB → {html.escape(cur)}</b>",
                    reply_markup=kb_exchange_offer(tok, back_cb="balance"),
                )
                return
            if float(bal_rub) + 1e-9 < float(rub_needed):
                await msg.reply_html(
                    f"<b>{pe('❗️')} Недостаточно средств</b>\n\n"
                    f"<blockquote>"
                    f"<b>{pe('💰')} Нужно:</b> <code>{amt}</code> {html.escape(cur)}\n"
                    f"<b>{pe('💰')} Доступно:</b> <code>{bal_cur}</code> {html.escape(cur)}\n"
                    f"<b>{pe('💰')} RUB:</b> <code>{bal_rub}</code>"
                    f"</blockquote>"
                )
                return
            tok = secrets.token_urlsafe(6)
            store = _ex_offer_store_app(context)
            store[tok] = {"user_id": user.id, "to": cur, "amount": float(amt), "ts": int(time.time())}
            await msg.reply_html(
                f"<b>{pe('❗️')} Недостаточно средств</b>\n\n"
                f"<blockquote>"
                f"<b>{pe('💰')} Нужно:</b> <code>{amt}</code> {html.escape(cur)}\n"
                f"<b>{pe('💰')} Доступно:</b> <code>{bal_cur}</code> {html.escape(cur)}\n"
                f"<b>{pe('💰')} RUB:</b> <code>{bal_rub}</code>"
                f"</blockquote>\n\n"
                f"<b>{pe('💱')} Предлагаю обмен RUB → {html.escape(cur)}</b>\n"
                f"<blockquote><b>Нужно RUB:</b> <code>{float(rub_needed):.2f}</code></blockquote>",
                reply_markup=kb_exchange_offer(tok, back_cb="balance"),
            )
            return
        escrow_reserved = True

    deal_id = _new_deal_id()
    deals = _load_deals()
    buyer_id = user.id if creator_role == "buyer" else None
    seller_id = user.id if creator_role == "seller" else None
    username = await _get_bot_username(context)
    link = _deal_link(username, deal_id)
    deals[deal_id] = {
        "id": deal_id,
        "created_at": int(time.time()),
        "creator_id": user.id,
        "pay": flow.get("pay"),
        "currency": flow.get("currency"),
        "amount": flow.get("amount"),
        "desc": flow.get("desc"),
        "status": "created",
        "creator_role": creator_role,
        "buyer_id": buyer_id,
        "seller_id": seller_id,
        "share_link": link,
        "escrow_reserved": escrow_reserved,
    }
    _save_deals(deals)

    await msg.reply_html(
        deal_card_html(deals[deal_id], viewer_id=user.id),
        reply_markup=kb_deal_actions(deals[deal_id], viewer_id=user.id),
        disable_web_page_preview=True,
    )


async def on_deal_open(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    if not q or not q.from_user:
        return
    await q.answer()
    deal_id = (q.data or "").replace("deal_open_", "", 1)
    deals = _load_deals()
    d = deals.get(deal_id)
    if not isinstance(d, dict):
        await q.answer("Сделка не найдена", show_alert=True)
        return
    await _edit_query_message(
        q,
        deal_card_html(d, viewer_id=q.from_user.id),
        reply_markup=kb_deal_actions(d, viewer_id=q.from_user.id),
    )


async def on_deal_join(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    if not q or not q.from_user:
        return
    await q.answer()
    deal_id = (q.data or "").replace("deal_join_", "", 1)
    deals = _load_deals()
    d = deals.get(deal_id)
    if not isinstance(d, dict):
        await q.answer("Сделка не найдена", show_alert=True)
        return
    if str(d.get("status")) != "created":
        await q.answer("Сделка уже активна", show_alert=True)
        return
    creator_role = str(d.get("creator_role") or "buyer")
    if creator_role == "buyer":
        d["seller_id"] = q.from_user.id
    else:
        d["buyer_id"] = q.from_user.id
    d["status"] = "joined"
    deals[deal_id] = d
    _save_deals(deals)
    await _edit_query_message(
        q,
        deal_card_html(d, viewer_id=q.from_user.id),
        reply_markup=kb_deal_actions(d, viewer_id=q.from_user.id),
    )
    # Уведомить создателя
    try:
        creator_id = int(d.get("creator_id") or 0)
        if creator_id and creator_id != q.from_user.id:
            await context.bot.send_message(
                chat_id=creator_id,
                text=(
                    f"<b>{pe('✅')} К вашей сделке присоединились</b>\n\n"
                    f"{deal_card_html(d, viewer_id=creator_id)}"
                ),
                parse_mode=ParseMode.HTML,
                reply_markup=kb_deal_actions(d, viewer_id=creator_id),
                disable_web_page_preview=True,
            )
    except Exception:
        pass


async def _deal_set_status(update: Update, context: ContextTypes.DEFAULT_TYPE, prefix: str, new_status: str) -> None:
    q = update.callback_query
    if not q or not q.from_user:
        return
    await q.answer()
    deal_id = (q.data or "").replace(prefix, "", 1)
    deals = _load_deals()
    d = deals.get(deal_id)
    if not isinstance(d, dict):
        await q.answer("Сделка не найдена", show_alert=True)
        return

    if new_status == "paid" and not d.get("escrow_reserved"):
        buyer_id = d.get("buyer_id")
        cur = str(d.get("currency") or "")
        try:
            amt = float(d.get("amount") or 0.0)
        except Exception:
            amt = 0.0
        if not buyer_id or not cur or amt <= 0:
            await q.answer("Ошибка данных сделки", show_alert=True)
            return
        if q.from_user.id != buyer_id:
            await q.answer("Оплату подтверждает покупатель", show_alert=True)
            return
        if not _deduct_balance(int(buyer_id), cur, amt):
            rub_needed = await rub_needed_for_currency(context, cur, amt)
            if rub_needed is None or not _deduct_balance(int(buyer_id), "RUB", float(rub_needed)):
                bal = _get_balance(int(buyer_id)).get(cur, 0.0)
                bal_rub = _get_balance(int(buyer_id)).get("RUB", 0.0)
                await q.answer(
                    f"Недостаточно средств. Доступно: {bal} {cur} | RUB: {bal_rub}",
                    show_alert=True,
                )
                return
            d["escrow_from"] = "RUB"
            d["escrow_rub_amount"] = float(rub_needed)
        d["escrow_reserved"] = True

    d["status"] = new_status
    deals[deal_id] = d
    _save_deals(deals)

    await _edit_query_message(
        q,
        deal_card_html(d, viewer_id=q.from_user.id),
        reply_markup=kb_deal_actions(d, viewer_id=q.from_user.id),
    )

    other = None
    if q.from_user.id == d.get("buyer_id"):
        other = d.get("seller_id")
    elif q.from_user.id == d.get("seller_id"):
        other = d.get("buyer_id")
    try:
        if other:
            await context.bot.send_message(
                chat_id=other,
                text=f"<b>{pe('📞')} Обновление по сделке</b>\n\n{deal_card_html(d, viewer_id=int(other))}",
                parse_mode=ParseMode.HTML,
                reply_markup=kb_deal_actions(d, viewer_id=int(other)),
                disable_web_page_preview=True,
            )
    except Exception:
        pass


async def on_deal_paid(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await _deal_set_status(update, context, "deal_paid_", "paid")


async def on_deal_delivered(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await _deal_set_status(update, context, "deal_delivered_", "delivered")


async def on_deal_complete(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await _deal_set_status(update, context, "deal_complete_", "completed")
    q = update.callback_query
    if not q or not q.from_user:
        return
    deal_id = (q.data or "").replace("deal_complete_", "", 1)
    deals = _load_deals()
    d = deals.get(deal_id)
    if not isinstance(d, dict):
        return
    if d.get("_credited"):
        return
    seller_id = d.get("seller_id")
    if not seller_id:
        return
    try:
        amount = float(d.get("amount") or 0.0)
    except Exception:
        amount = 0.0
    cur = str(d.get("currency") or "")
    if amount > 0 and cur and d.get("escrow_reserved"):
        _add_balance(int(seller_id), cur, amount)
        d["_credited"] = True
        d["escrow_reserved"] = False
        deals[deal_id] = d
        _save_deals(deals)


async def on_deal_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    if not q or not q.from_user:
        return
    await q.answer()
    deal_id = (q.data or "").replace("deal_cancel_", "", 1)
    deals = _load_deals()
    d = deals.get(deal_id)
    if not isinstance(d, dict):
        await q.answer("Сделка не найдена", show_alert=True)
        return
    d["status"] = "cancelled"
    try:
        if d.get("escrow_reserved") and d.get("buyer_id") and d.get("currency") and d.get("amount"):
            if d.get("escrow_from") == "RUB" and d.get("escrow_rub_amount"):
                _add_balance(int(d["buyer_id"]), "RUB", float(d["escrow_rub_amount"]))
            else:
                _add_balance(int(d["buyer_id"]), str(d["currency"]), float(d["amount"]))
            d["escrow_reserved"] = False
    except Exception:
        pass
    deals[deal_id] = d
    _save_deals(deals)
    await _edit_query_message(
        q,
        deal_card_html(d, viewer_id=q.from_user.id) + f"\n\n<b>{pe('✅')} Сделка отменена</b>",
        reply_markup=kb_one_back("my_deals"),
    )


# ─────────────────────  MY DEALS  ─────────────────────

async def on_my_deals(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    if not q or not q.from_user:
        return
    await q.answer()
    user_id = q.from_user.id
    deals = _load_deals()
    user_deals = [
        d for d in deals.values()
        if isinstance(d, dict) and (
            d.get("buyer_id") == user_id
            or d.get("seller_id") == user_id
            or d.get("creator_id") == user_id
        )
    ]
    if not user_deals:
        await _edit_query_message(
            q,
            f"<b>{pe('📈')} {tr(user_id, 'mydeals_title')}</b>\n\n"
            f"<blockquote>У вас пока нет сделок</blockquote>",
            reply_markup=kb_one_back("bal_back"),
        )
        return
    total = len(user_deals)
    completed = sum(1 for d in user_deals if str(d.get("status")) == "completed")
    rows: list[list[InlineKeyboardButton]] = []
    for d in user_deals[-10:]:
        deal_id = d.get("id", "")
        status = d.get("status", "")
        amt = d.get("amount", "?")
        cur = d.get("currency", "")
        label = f"#{deal_id} — {amt} {cur} — {_deal_status_label(status)}"
        rows.append([kbe(label[:60], f"deal_open_{deal_id}")])
    rows.append([kbe("⬇️ Назад", "bal_back")])
    await _edit_query_message(
        q,
        (
            f"<b>{pe('📈')} {tr(user_id, 'mydeals_title')}</b>\n\n"
            f"<blockquote>"
            f"<b>{tr(user_id, 'mydeals_total')}:</b> <code>{total}</code>\n"
            f"<b>{tr(user_id, 'mydeals_completed')}:</b> <code>{completed}</code>"
            f"</blockquote>"
        ),
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
    )


# ─────────────────────  TEXT ROUTER  ─────────────────────

async def on_text_router(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if context.user_data.get("awaiting_req"):
        await on_reqs_text(update, context)
        return
    if context.user_data.get("dep_await"):
        await on_deposit_text(update, context)
        return
    if context.user_data.get("ex_await"):
        await on_exchange_text(update, context)
        return
    if context.user_data.get("wd_await"):
        await on_withdraw_text(update, context)
        return
    if context.user_data.get("deal_await"):
        await on_deal_text(update, context)
        return


# ─────────────────────  MAIN  ─────────────────────

def main() -> None:
    token = _get_token()
    if not token:
        print("ERROR: BOT_TOKEN not set")
        return
    app = Application.builder().token(token).build()

    # Команды
    app.add_handler(CommandHandler("start", on_start))

    # Меню
    app.add_handler(CallbackQueryHandler(on_deal_create, pattern="^create_deal$"))
    app.add_handler(CallbackQueryHandler(on_balance, pattern="^balance$"))
    app.add_handler(CallbackQueryHandler(on_my_deals, pattern="^my_deals$"))
    app.add_handler(CallbackQueryHandler(on_my_reqs, pattern="^my_reqs$"))
    app.add_handler(CallbackQueryHandler(on_refs, pattern="^refs$"))
    app.add_handler(CallbackQueryHandler(on_lang, pattern="^lang$"))
    app.add_handler(CallbackQueryHandler(on_lang_set, pattern="^lang_set_"))
    app.add_handler(CallbackQueryHandler(on_bal_back, pattern="^bal_back$"))

    # Депозит
    app.add_handler(CallbackQueryHandler(on_deposit, pattern="^deposit$"))
    app.add_handler(CallbackQueryHandler(on_dep_cryptobot, pattern="^dep_cryptobot$"))
    app.add_handler(CallbackQueryHandler(on_deposit_cancel, pattern="^deposit_cancel$"))
    app.add_handler(CallbackQueryHandler(on_dep_check, pattern="^dep_check_"))

    # Обмен
    app.add_handler(CallbackQueryHandler(on_exchange, pattern="^exchange$"))
    app.add_handler(CallbackQueryHandler(on_exchange_cancel, pattern="^exchange_cancel$"))
    app.add_handler(CallbackQueryHandler(on_exchange_from_currency, pattern="^ex_from_"))
    app.add_handler(CallbackQueryHandler(on_exchange_to_currency, pattern="^ex_to_"))
    app.add_handler(CallbackQueryHandler(on_exchange_confirm, pattern="^ex_confirm$"))
    app.add_handler(CallbackQueryHandler(on_exchange_back_amount, pattern="^ex_back_amount$"))
    app.add_handler(CallbackQueryHandler(on_exchange_offer, pattern="^ex_offer_"))

    # Вывод
    app.add_handler(CallbackQueryHandler(on_withdraw, pattern="^withdraw$"))
    app.add_handler(CallbackQueryHandler(on_withdraw_back, pattern="^withdraw_back$"))
    app.add_handler(CallbackQueryHandler(on_wd_currency, pattern="^wd_cur_"))

    # Реквизиты
    app.add_handler(CallbackQueryHandler(on_req_back, pattern="^req_back$"))
    app.add_handler(CallbackQueryHandler(on_req_edit_ton, pattern="^req_edit_ton$"))
    app.add_handler(CallbackQueryHandler(on_req_edit_card, pattern="^req_edit_card$"))
    app.add_handler(CallbackQueryHandler(on_req_edit_stars, pattern="^req_edit_stars$"))
    app.add_handler(CallbackQueryHandler(on_req_edit_usdt, pattern="^req_edit_usdt$"))
    app.add_handler(CallbackQueryHandler(on_req_edit_btc, pattern="^req_edit_btc$"))
    app.add_handler(CallbackQueryHandler(on_req_cancel, pattern="^req_cancel$"))
    app.add_handler(CallbackQueryHandler(on_req_go_profile, pattern="^req_go_profile$"))

    # Сделки — роли и оплата
    app.add_handler(CallbackQueryHandler(on_deal_role_buyer, pattern="^deal_role_buyer$"))
    app.add_handler(CallbackQueryHandler(on_deal_role_seller, pattern="^deal_role_seller$"))
    app.add_handler(CallbackQueryHandler(on_deal_back, pattern="^deal_back$"))
    app.add_handler(CallbackQueryHandler(on_deal_pay_back, pattern="^deal_pay_back$"))
    app.add_handler(CallbackQueryHandler(on_deal_pay_card, pattern="^deal_pay_card$"))
    app.add_handler(CallbackQueryHandler(on_deal_pay_stars, pattern="^deal_pay_stars$"))
    app.add_handler(CallbackQueryHandler(on_deal_pay_crypto, pattern="^deal_pay_crypto$"))
    app.add_handler(CallbackQueryHandler(on_deal_sell_pay_card, pattern="^deal_sell_pay_card$"))
    app.add_handler(CallbackQueryHandler(on_deal_sell_pay_stars, pattern="^deal_sell_pay_stars$"))
    app.add_handler(CallbackQueryHandler(on_deal_sell_pay_crypto, pattern="^deal_sell_pay_crypto$"))
    app.add_handler(CallbackQueryHandler(on_deal_currency, pattern="^deal_cur_"))
    app.add_handler(CallbackQueryHandler(on_deal_crypto_pick, pattern="^deal_crypto_"))
    app.add_handler(CallbackQueryHandler(on_deal_amount_back, pattern="^deal_amount_back$"))
    app.add_handler(CallbackQueryHandler(on_deal_desc_back, pattern="^deal_desc_back$"))

    # Сделки — действия
    app.add_handler(CallbackQueryHandler(on_deal_open, pattern="^deal_open_"))
    app.add_handler(CallbackQueryHandler(on_deal_join, pattern="^deal_join_"))
    app.add_handler(CallbackQueryHandler(on_deal_paid, pattern="^deal_paid_"))
    app.add_handler(CallbackQueryHandler(on_deal_delivered, pattern="^deal_delivered_"))
    app.add_handler(CallbackQueryHandler(on_deal_complete, pattern="^deal_complete_"))
    app.add_handler(CallbackQueryHandler(on_deal_cancel, pattern="^deal_cancel_"))

    # Текстовый роутер (должен быть последним)
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text_router))

    log.info("Bot started")
    app.run_polling(allowed_updates=Update.ALL_TYPES, drop_pending_updates=True)


if __name__ == "__main__":
    main()

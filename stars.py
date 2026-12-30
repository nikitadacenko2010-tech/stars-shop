# bot.py
# pip install "aiogram>=3.22" aiosqlite
# ВАЖНО: бот должен быть администратором канала t.me/nikf1z

import asyncio
import logging
import random
import os
import time
from datetime import datetime, timezone
from pathlib import Path
import aiosqlite
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    Message, CallbackQuery,
    InlineKeyboardMarkup, InlineKeyboardButton,
    LabeledPrice, PreCheckoutQuery,
    FSInputFile, WebAppInfo,
)
from aiogram.exceptions import TelegramBadRequest
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties

BOT_TOKEN       = "9022589804:AAEePXszPkBFS9TOLsufDzpyqbKni-k9VB8"
OWNER_ID        = 0
SUPPORT_HANDLE  = "gllok17"
SUPPORT_URL     = f"https://t.me/{SUPPORT_HANDLE}"
REVIEWS_URL     = "https://t.me/otzuvunik"
BOT_USERNAME    = "starsovnew_bot"

CHANNEL_USERNAME = "nikf1z"
CHANNEL_URL      = f"https://t.me/{CHANNEL_USERNAME}"

TONKEEPER_ADDR  = "UQAK9d_w9I9KHJeREapik3vc6R-esMsci3E8nlqMwFsaRs3"
UAH_CARD        = "4874070065896027"
PREM_GRAM_ADDR  = "UQAghwzp_tOi6aWdfHeAtXs6teFbkuwuRUEiewnxb1HgQz-x"

WEBAPP_URL = "https://mfrket-nft-production.up.railway.app"

# ─── Цены в гривнах (UAH) ───
PRICE_PER_STAR_UAH  = 0.90
SELL_RATE_UAH       = 0.40
UAH_PER_USDT        = 40.85
GRAM_PER_UAH        = 17.8942 / 560
REF_PERCENT         = 0.30
TON_RATE_UAH        = 38.58

STAR_AMOUNTS = [50, 100, 150, 200, 250, 350, 500, 750, 1000, 1500, 2500, 5000, 10000, 25000]

PREMIUM_PLANS = {
    "3":  {"label": "3 месяца",  "months": 3,  "price": 600},
    "6":  {"label": "6 месяцев", "months": 6,  "price": 800},
    "12": {"label": "1 год",     "months": 12, "price": 1400},
}

GIFTS_PAGE1 = [
    {"key": "bear",       "name": "Мишка",         "price": 20, "emoji": "🧸"},
    {"key": "heart",      "name": "Сердечко",      "price": 20, "emoji": "💗"},
    {"key": "rose",       "name": "Роза",          "price": 40, "emoji": "🌹"},
    {"key": "cake",       "name": "Торт",          "price": 50, "emoji": "🎂"},
    {"key": "flowers",    "name": "Цветы",         "price": 40, "emoji": "💐"},
]

GIFTS_PAGE2 = [
    {"key": "rocket",     "name": "Ракета",        "price": 50, "emoji": "🚀"},
    {"key": "champagne",  "name": "Шампанское",    "price": 50, "emoji": "🍾"},
    {"key": "cup",        "name": "Кубок",         "price": 85, "emoji": "🏆"},
    {"key": "ring",       "name": "Кольцо",        "price": 85, "emoji": "💍"},
    {"key": "diamond",    "name": "Алмаз",         "price": 85, "emoji": "💎"},
]

def get_gift(key: str):
    for g in GIFTS_PAGE1 + GIFTS_PAGE2:
        if g["key"] == key:
            return g
    return None


# ────────────────────────  NFT-ПОДАРКИ  ────────────────────────

NFT_PAGE1 = [
    {"key": "sock",        "name": "Різдвяний чобіток", "price": 319,  "emoji": "🧦"},
    {"key": "lollipop",    "name": "Льодяник",          "price": 319,  "emoji": "🍭"},
    {"key": "candy_319",   "name": "Цукерка",           "price": 319,  "emoji": "🍬"},
    {"key": "chocolate_319","name": "Шоколад",          "price": 319,  "emoji": "🍫"},
    {"key": "gift_399",    "name": "Подарунок",         "price": 399,  "emoji": "🎁"},
    {"key": "firework",    "name": "Феєрверк",          "price": 449,  "emoji": "🎆"},
    {"key": "bear_429",    "name": "Ведмедик",          "price": 429,  "emoji": "🧸"},
    {"key": "cake_639",    "name": "Тортик",            "price": 639,  "emoji": "🍰"},
]

NFT_PAGE2 = [
    {"key": "tree_1300",   "name": "Ялинка",            "price": 1300, "emoji": "🎄"},
    {"key": "sock_1700",   "name": "Носок",             "price": 1700, "emoji": "🧦"},
    {"key": "watch",       "name": "Годинник",          "price": 3300, "emoji": "⌚"},
    {"key": "backpack",    "name": "Рюкзак",            "price": 399,  "emoji": "🎒"},
    {"key": "deer",        "name": "Олень",             "price": 479,  "emoji": "🦌"},
    {"key": "bear_1999",   "name": "Ведмідь",           "price": 1999, "emoji": "🐻"},
    {"key": "santa_349",   "name": "Дід Мороз",         "price": 349,  "emoji": "🎅"},
    {"key": "candy_379",   "name": "Цукерка",           "price": 379,  "emoji": "🍬"},
]

NFT_PAGE3 = [
    {"key": "cake_479",    "name": "Тортик",            "price": 479,  "emoji": "🎂"},
    {"key": "ice",         "name": "Крига",             "price": 2099, "emoji": "🧊"},
    {"key": "unicorn",     "name": "Єдиноріг",          "price": 419,  "emoji": "🦄"},
    {"key": "bear_389",    "name": "Ведмедик",          "price": 389,  "emoji": "🧸"},
    {"key": "candle",      "name": "Свічка",            "price": 1150, "emoji": "🕯"},
    {"key": "santa_419",   "name": "Дід Мороз",         "price": 419,  "emoji": "🎅"},
    {"key": "bow",         "name": "Бантик",            "price": 599,  "emoji": "🎀"},
    {"key": "hat",         "name": "Циліндр",           "price": 469,  "emoji": "🎩"},
]

NFT_PAGE4 = [
    {"key": "bear_999",    "name": "Ведмедик",          "price": 999,  "emoji": "🧸"},
    {"key": "tree_3350",   "name": "Ялинка",            "price": 3350, "emoji": "🎄"},
    {"key": "chocolate_479","name": "Шоколад",          "price": 479,  "emoji": "🍫"},
    {"key": "hotdog",      "name": "Хот-дог",           "price": 449,  "emoji": "🌭"},
    {"key": "siren",       "name": "Сирена",            "price": 1900, "emoji": "🚨"},
    {"key": "gift_399b",   "name": "Подарунок",         "price": 399,  "emoji": "🎁"},
    {"key": "popcorn",     "name": "Попкорн",           "price": 349,  "emoji": "🍿"},
]

NFT_PAGES = {1: NFT_PAGE1, 2: NFT_PAGE2, 3: NFT_PAGE3, 4: NFT_PAGE4}

def get_nft(page: int, key: str):
    for g in NFT_PAGES.get(page, []):
        if g["key"] == key:
            return g
    return None


# ────────────────────────  ПРЕМИУМ ЭМОДЗИ (custom emoji)  ────────────────────────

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
    "💳_CUR": "5269292098955256141",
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
    "📊_DEALS": "5190806721286657692",
    "✅_DEALS": "5902002809573740949",
    "🚫": "5278578973595427038",
    "💱": "5377336227533969892",
    "👛": "5215420556089776398",
    "🎉": "5940229376336519160",
    "🟢": "5331090125612144385",
}

def _norm_emoji(s: str) -> str:
    return s.replace("\ufe0f", "").replace("\ufe0e", "")

_E_KEYS_NORM = [(_norm_emoji(k), v) for k, v in E.items()]

def _extract_icon(text: str) -> tuple[str, str | None]:
    text_norm = _norm_emoji(text)
    for key_norm, eid in _E_KEYS_NORM:
        if key_norm and text_norm.startswith(key_norm):
            count = 0
            idx = 0
            for i, ch in enumerate(text):
                n = _norm_emoji(ch)
                count += len(n)
                if count >= len(key_norm):
                    idx = i + 1
                    break
            return text[idx:].lstrip(), eid
    return text, None


# ────────────────────────  ТЕКСТЫ ПОДПИСКИ  ────────────────────────

SUBSCRIBE_TEXT = (
    "Чтобы пользоваться ботом, подпишись на наши каналы с новостями и розыгрышами!\n\n"
    "✅ После подписки нажми кнопку «Я подписался»"
)

SUBSCRIBE_NOT_YET_TEXT = (
    "❗ Вы не подписаны на канал!\n\n"
    "Чтобы пользоваться ботом, подпишись на наши каналы с новостями и розыгрышами!\n\n"
    "✅ После подписки нажми кнопку «Я подписался»"
)


# ────────────────────────  ПОИСК КАРТИНКИ  ────────────────────────

_BASE = Path(__file__).resolve().parent
_CANDIDATES = [
    _BASE / "stars_shop.jpg",
    _BASE / "stars_shop.jpeg",
    _BASE / "stars_shop.png",
    Path.home() / "Downloads" / "stars_shop.jpg",
    Path.home() / "Downloads" / "stars_shop.jpeg",
    Path.home() / "Downloads" / "stars_shop.png",
]
PHOTO_PATH: Path | None = next((p for p in _CANDIDATES if p.exists()), None)


# ────────────────────────  ТЕКСТЫ ДОКУМЕНТОВ  ────────────────────────

RULES_TEXT = """<b>Правила использования</b>
October 15, 2025

<b>1. Общие положения</b>
1.1. Сервис выступает посредником для покупки звезд на Fragment, а также предоставляет возможность приобретения и отправки подарков через Telegram.
1.2. Используя сервис, вы подтверждаете, что вам исполнилось 18 лет или больше.
1.3. Мы оставляем за собой право изменять условия в любое время.

<b>2. Услуги</b>
2.1. Сервис позволяет пользователям покупать звезды и подарки Telegram.
2.2. Минимальная сумма покупки: 50 звезд или эквивалент для подарков.
2.3. Все транзакции являются окончательными и невозвратными.

<b>3. Оплата и доставка</b>
3.1. Оплата должна производиться с использованием методов, доступных на сервисе во время создания заказа.
3.2. Звезды начисляются после подтверждения транзакции.
3.3. Время начисления зависит от скорости обработки сети TON.
3.4. Подарки отправляются получателю после подтверждения оплаты.

<b>4. Ответственность</b>
4.1. Мы не несем ответственности за задержки в работе сети TON.
4.2. Мы не несем ответственности за неправильно указанные данные получателя (username или ID Telegram).
4.3. Если звезды или подарок были отправлены по указанным данным, но не получены из-за ошибки пользователя, возврат средств невозможен.
4.4. Пользователи должны указывать правильный Memo при переводах.
4.5. Сервис не гарантирует наличие звезд Telegram.
4.6. Пользователь несет полную ответственность за содержание комментария, добавленного к подарку. Сервис не проверяет и не модерирует текстовые сообщения, сопровождающие подарки, и не несет ответственности за их содержание.

<b>5. Гарантии и политика возврата</b>
5.1. Провайдер принимает полную ответственность за предоставление услуги. Если услуга не была полностью предоставлена по техническим причинам, пользователь имеет право на возврат средств в размере стоимости недоставленной услуги.
5.2. Пользователь соглашается, что после успешного завершения оплаты он не будет поднимать споры или претензии с платежными агрегаторами.
5.3. Возврат средств осуществляется в течение 10 рабочих дней с момента подтверждения недоставленной услуги. Возвраты производятся на реквизиты, использованные для транзакции (банковская карта или электронный кошелек), или через платежную систему, выбранную пользователем.
5.4. Пользователь может запросить возврат в течение 14 дней с даты оплаты, обратившись к провайдеру в службу поддержки StarsBuy Support.
5.5. Если пользователь занимается подозрительной или мошеннической деятельностью, провайдер оставляет за собой право отказать в предоставлении услуги.
5.6. Запросы на возврат можно отправлять через службу поддержки сайта.
5.7. Провайдер не несет ответственности за комиссии платежных агрегаторов, но информирует пользователя о возможных комиссиях.
5.8. Возвраты не производятся, если услуга была предоставлена полностью или по причинам, находящимся вне контроля провайдера (например, пользователь предоставил неверные данные).

<b>6. Ограничения</b>
6.1. Использование сервиса для незаконных целей строго запрещено.
6.2. Мы оставляем за собой право отказать в обслуживании или любому пользователю.

<b>7. Конфиденциальность</b>
7.1. Мы собираем только те данные, которые необходимы для предоставления наших услуг.
7.2. Данные пользователей не будут передаваться третьим лицам.

<b>8. Контактная информация</b>
8.1. Для запросов обращайтесь к нам: StarsBuy Support.
8.2. Время ответа службы поддержки: до 24 часов.

<b>9. Отказ от ответственности</b>
9.1. Сервис предоставляется 'как есть'.
9.2. Мы не гарантируем бесперебойную работу сервиса.
9.3. Пользователи берут на себя все риски, связанные с использованием криптовалют.
9.4. Сервис не несет ответственности за содержание комментариев, добавленных к подаркам. Пользователь обязуется не размещать незаконные, оскорбительные или нарушающие права третьих лиц сообщения. В случае нарушения пользователь несет всю ответственность самостоятельно.

<b>10. Реферальная система</b>
10.1. Реферальная система предназначена для привлечения новых пользователей. Пользователь, пригласивший друга, может получить бонус в виде звезд или иной формы вознаграждения.
10.2. Сервис оставляет за собой право провести проверку активности, связанной с реферальными бонусами.
10.3. Если будет обнаружено, что реферальная программа используется для получения бонусов на собственные или связанные аккаунты (в том числе с использованием фиктивных учетных записей), мы имеем право аннулировать такие бонусы без предварительного уведомления.
10.4. В случае серьезных нарушений мы также оставляем за собой право заблокировать доступ к сервису для нарушителя.
Используя этот сервис, вы автоматически соглашаетесь с этими условиями."""

PRIVACY_TEXT = """<b>Политика конфиденциальности</b>
October 15, 2025

<b>1. Сбор данных</b>
1.1. Сбор и обработка данных применяются к пользователям, завершившим процесс авторизации на сайте.
1.2. Регистрация и авторизация на StarsBuy проводятся исключительно через Telegram-бота. Во время авторизации через Telegram сервис получает только общедоступные данные пользователя, такие как ID, имя, имя пользователя и аватар.
1.3. Данные, генерируемые пользователем во время взаимодействия с StarsBuy, такие как статистика, не могут быть удалены или изменены по запросу пользователя.
1.4. Авторизуясь на сайте, пользователи соглашаются с данной Политикой конфиденциальности и дают согласие на обработку своих данных.

<b>2. Хранение, сбор, передача и обработка данных</b>
2.1. Данные хранятся и обрабатываются на серверах до тех пор, пока это необходимо для обеспечения функциональности и доступа к сервису. Данные не передаются третьим лицам каким-либо непрозрачным способом.
2.2. StarsBuy использует аналитические службы, такие как Google Analytics и Яндекс.Метрика, которые самостоятельно собирают анонимизированную информацию об использовании сайта.

<b>3. Политика использования файлов cookie</b>
3.1. Что такое файлы cookie? Файлы cookie — это небольшие текстовые файлы, которые размещаются на вашем компьютере посещаемыми вами сайтами. Они широко используются для правильной работы сайтов или их более эффективного функционирования, а также для предоставления информации владельцам сайтов. Использование файлов cookie является стандартной практикой для большинства сайтов.
3.2. Управление файлами cookie на вашем устройстве: Мы используем файлы cookie для улучшения пользовательского опыта. Просматривая этот сайт, вы соглашаетесь на использование файлов cookie. Вы можете управлять файлами cookie через свой браузер. Обратите внимание, что удаление или блокировка файлов cookie может повлиять на интерфейс сайта и сделать некоторые функции недоступными.
3.3. Управление файлами cookie через браузер: Большинство браузеров позволяют просматривать, удалять и блокировать файлы cookie с сайтов. Если вы удалите все файлы cookie, все ваши настройки будут сброшены, включая возможность отказаться от файлов cookie, так как эта функция сама требует сохранения соответствующего файла cookie на вашем устройстве.
3.4. Типы используемых файлов cookie: Сайт использует сессионные файлы cookie (сохраняются во время сессии браузера), постоянные файлы cookie (сохраняются после окончания сессии), собственные файлы cookie (устанавливаются самим сайтом) и сторонние файлы cookie (устанавливаются другими доменами, такими как службы аналитики).

<b>4. Дополнительные положения</b>
4.1. Сервис может отправлять пользователям уведомления о новых продуктах, услугах, специальных предложениях и различных событиях через личные сообщения в Telegram-боте. Пользователи могут отказаться от этих сообщений, связавшись со службой поддержки StarsBuy Support.
4.2. Настоящая Политика может быть изменена в любое время. StarsBuy оставляет за собой право вносить изменения по своему усмотрению и без предварительного уведомления пользователей.
4.3. Текущая версия Политики доступна на сайте.
Используя этот сервис, вы автоматически соглашаетесь с этими условиями."""

OFFER_TEXT = """<b>Публичная оферта</b>
<b>Исполнитель</b>
ОсОО «НОВАПЭЙ»
ОГРН: 175671-3301-ООО
ИНН: 9909710276
Адрес: Кыргызская Республика, Бишкек, Свердловский район, ул. Киевская, 62

<b>1. Общие положения</b>
Настоящий документ является официальным предложением (публичной офертой) ОсОО «НОВАПЭЙ» (далее — Исполнитель) любому физическому или юридическому лицу (далее — Заказчик) заключить договор на оказание услуг по приобретению цифровых товаров (Telegram Stars, Telegram Premium, подарков и иных цифровых активов) на условиях, изложенных ниже.

Оферта вступает в силу с момента её размещения и действует до момента её отзыва Исполнителем.

<b>2. Предмет оферты</b>
Исполнитель обязуется оказать Заказчику услуги по приобретению и доставке цифровых товаров в соответствии с выбранным Заказчиком тарифом, а Заказчик обязуется оплатить указанные услуги.

Перечень доступных услуг, их описание и стоимость размещены в Telegram-боте Исполнителя.

<b>3. Акцепт оферты</b>
Акцептом (принятием) настоящей оферты является совершение Заказчиком оплаты за выбранные услуги. Момент оплаты считается моментом заключения договора между Исполнителем и Заказчиком.

Совершая оплату, Заказчик подтверждает, что ознакомлен и согласен с условиями настоящей оферты, правилами использования сервиса и политикой конфиденциальности.

<b>4. Порядок оказания услуг</b>
4.1. Заказчик выбирает необходимую услугу и указывает данные получателя в Telegram-боте Исполнителя.
4.2. После подтверждения заказа и поступления оплаты, услуги оказываются автоматически.
4.3. Срок доставки цифровых товаров — до 24 часов с момента подтверждения оплаты. В большинстве случаев доставка осуществляется в течение нескольких минут.

<b>5. Стоимость и порядок оплаты</b>
5.1. Стоимость услуг определяется в соответствии с действующими тарифами, указанными в боте на момент оплаты.
5.2. Оплата производится любым доступным способом, представленным в боте (банковская карта, СБП, криптовалюта и др.).
5.3. Исполнитель вправе изменять стоимость услуг в одностороннем порядке. Изменение цен не распространяется на уже оплаченные заказы.

<b>6. Возврат средств</b>
6.1. Возврат денежных средств осуществляется в случае невозможности оказания услуг по вине Исполнителя.
6.2. Заявка на возврат направляется в службу поддержки через Telegram-бот.
6.3. Срок рассмотрения заявки на возврат — до 7 рабочих дней.
6.4. Возврат средств за успешно оказанные услуги не производится.

<b>7. Ответственность сторон</b>
7.1. Исполнитель не несёт ответственности за действия третьих лиц (Telegram, платёжных систем и т.д.), которые могут повлиять на исполнение обязательств.
7.2. Исполнитель не несёт ответственности за убытки Заказчика, возникшие вследствие некорректного указания данных получателя.
7.3. Заказчик несёт полную ответственность за достоверность предоставленных данных.

<b>8. Прочие условия</b>
8.1. Исполнитель оставляет за собой право вносить изменения в настоящую оферту без предварительного уведомления Заказчика.
8.2. Все споры и разногласия разрешаются путём переговоров. В случае невозможности разрешения спора путём переговоров, спор подлежит рассмотрению в соответствии с действующим законодательством Республики Казахстан.

<b>9. Контактные данные Исполнителя</b>
ОсОО «НОВАПЭЙ»
ОГРН: 175671-3301-ООО
ИНН: 9909710276
Адрес: Кыргызская Республика, Бишкек, Свердловский район, ул. Киевская, 62"""

FRANCHISE_TEXT = f"""👑 Создадим вам бота по покупке Telegram Stars, Premium, GRAM и USDT!

Мечтаете о пассивном доходе? Мы предлагаем франшизу специально созданную для инфлюенсеров, администраторов каналов и владельцев крупных проектов. Всё полностью автоматизировано, включая поддержку клиентов.

💰 В вашем боте будет доступно:
— Продажа Telegram Stars
— Продажа Telegram Premium
— Продажа GRAM и USDT на кошельки
— Система чеков на звезды

Внимание: если вы инфлюенсер, администратор канала или у вас есть крупный проект и вы хотите стать нашим партнёром, мы сотрудничаем на особых условиях — с повышенным процентом. Обратитесь к @{SUPPORT_HANDLE}, чтобы узнать подробности."""


logging.basicConfig(level=logging.INFO)
bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp  = Dispatcher(storage=MemoryStorage())

orders: dict[int, dict] = {}
premium_orders: dict[int, dict] = {}
gift_orders: dict[int, dict] = {}
pending_sells: dict[int, dict] = {}
ref_list_state: dict[int, dict] = {}

# Кэш положительной проверки подписки: user_id -> timestamp (сек)
_sub_cache: dict[int, float] = {}
_SUB_CACHE_TTL = 60  # секунд


class BuyStars(StatesGroup):
    waiting_username = State()

class SellStars(StatesGroup):
    waiting_amount     = State()
    waiting_requisites = State()

class PremiumBuy(StatesGroup):
    waiting_username = State()

class BuyGift(StatesGroup):
    waiting_username = State()
    waiting_comment  = State()
    waiting_time     = State()

class Withdraw(StatesGroup):
    waiting_requisites = State()

class BuyTon(StatesGroup):
    waiting_amount = State()
    waiting_wallet = State()

class BuyNFT(StatesGroup):
    waiting_username = State()


DB_PATH = "/app/data/shop.db"
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)


# ────────────────────────  ХЕЛПЕР: безопасный answer ────────────────────────

async def safe_answer(call: CallbackQuery, text: str | None = None, show_alert: bool = False) -> None:
    """Вызывает call.answer() и никогда не роняет хендлер."""
    try:
        if text is not None:
            await call.answer(text, show_alert=show_alert)
        else:
            await call.answer()
    except Exception as e:
        logging.warning(f"call.answer failed: {e}")


# ────────────────────────  ПРОВЕРКА ПОДПИСКИ  ────────────────────────

async def check_subscription(user_id: int, use_cache: bool = True) -> bool:
    """Проверяет подписку. Если use_cache=True и недавно проверяли успешно — возвращает True без запроса."""
    if use_cache:
        ts = _sub_cache.get(user_id)
        if ts and time.time() - ts < _SUB_CACHE_TTL:
            return True
    try:
        member = await bot.get_chat_member(chat_id=f"@{CHANNEL_USERNAME}", user_id=user_id)
        ok = member.status in ("member", "administrator", "creator")
        if ok:
            _sub_cache[user_id] = time.time()
        else:
            _sub_cache.pop(user_id, None)
        return ok
    except TelegramBadRequest as e:
        err = str(e).lower()
        if "chat_admin_required" in err or "not enough rights" in err or "administrator" in err:
            logging.warning(
                f"Bot is not admin in channel @{CHANNEL_USERNAME}. Subscription check skipped."
            )
            return True
        logging.error(f"Failed to check subscription: {e}")
        return False
    except Exception as e:
        logging.error(f"Failed to check subscription: {e}")
        return False


def kb_subscribe() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [kbe("📢 Подписаться", url=CHANNEL_URL)],
        [kbe("✅ Я подписался", "check_sub")],
    ])


# ────────────────────────  БАЗА ДАННЫХ  ────────────────────────

async def _ensure_columns(db, table: str, columns: list[tuple[str, str]]) -> None:
    cur = await db.execute(f"PRAGMA table_info({table})")
    existing = {row[1] for row in await cur.fetchall()}
    for name, ddl in columns:
        if name not in existing:
            await db.execute(f"ALTER TABLE {table} ADD COLUMN {name} {ddl}")


async def init_db() -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id               INTEGER PRIMARY KEY,
                username              TEXT,
                first_name            TEXT,
                registered            TEXT,
                balance               REAL DEFAULT 0,
                ref_balance           REAL DEFAULT 0,
                ref_total_income      REAL DEFAULT 0,
                total_stars           INTEGER DEFAULT 0,
                total_stars_rub       REAL DEFAULT 0,
                total_premium_months  INTEGER DEFAULT 0,
                total_premium_rub     REAL DEFAULT 0,
                total_deposit         REAL DEFAULT 0,
                ref_id                INTEGER
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS purchases (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     INTEGER,
                kind        TEXT,
                amount      REAL,
                rub         REAL,
                created_at  TEXT
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS withdrawals (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     INTEGER,
                method      TEXT,
                amount      REAL,
                requisites  TEXT,
                created_at  TEXT
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                key   TEXT PRIMARY KEY,
                value TEXT
            )
        """)

        await _ensure_columns(db, "users", [
            ("username",             "TEXT"),
            ("first_name",           "TEXT"),
            ("registered",           "TEXT"),
            ("balance",              "REAL DEFAULT 0"),
            ("ref_balance",          "REAL DEFAULT 0"),
            ("ref_total_income",     "REAL DEFAULT 0"),
            ("total_stars",          "INTEGER DEFAULT 0"),
            ("total_stars_rub",      "REAL DEFAULT 0"),
            ("total_premium_months", "INTEGER DEFAULT 0"),
            ("total_premium_rub",    "REAL DEFAULT 0"),
            ("total_deposit",        "REAL DEFAULT 0"),
            ("ref_id",               "INTEGER"),
        ])
        await _ensure_columns(db, "purchases", [
            ("user_id",    "INTEGER"),
            ("kind",       "TEXT"),
            ("amount",     "REAL"),
            ("rub",        "REAL"),
            ("created_at", "TEXT"),
        ])
        await _ensure_columns(db, "withdrawals", [
            ("user_id",    "INTEGER"),
            ("method",     "TEXT"),
            ("amount",     "REAL"),
            ("requisites", "TEXT"),
            ("created_at", "TEXT"),
        ])
        await db.commit()


async def get_setting(key: str) -> str | None:
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT value FROM settings WHERE key = ?", (key,))
        row = await cur.fetchone()
        return row[0] if row else None


async def set_setting(key: str, value: str) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
            (key, value),
        )
        await db.commit()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


async def ensure_user(user_id: int, username: str | None, first_name: str, ref_id: int | None = None) -> None:
    global OWNER_ID
    if username and username.lower() == SUPPORT_HANDLE.lower():
        if OWNER_ID != user_id:
            OWNER_ID = user_id
            await set_setting("owner_id", str(user_id))
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            INSERT INTO users (user_id, username, first_name, registered, ref_id)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                username   = COALESCE(excluded.username, users.username),
                first_name = COALESCE(excluded.first_name, users.first_name)
        """, (user_id, username, first_name, _now(), ref_id))
        await db.commit()


async def get_user(user_id: int) -> tuple | None:
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("""
            SELECT user_id, username, first_name, registered, balance,
                   ref_balance, ref_total_income,
                   total_stars, total_stars_rub,
                   total_premium_months, total_premium_rub,
                   total_deposit, ref_id
            FROM users WHERE user_id = ?
        """, (user_id,))
        return await cur.fetchone()


async def add_stars_purchase(user_id: int, amount: int, rub: float) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            UPDATE users SET
                total_stars = total_stars + ?,
                total_stars_rub = total_stars_rub + ?,
                total_deposit = total_deposit + ?
            WHERE user_id = ?
        """, (amount, rub, rub, user_id))
        await db.execute("""
            INSERT INTO purchases (user_id, kind, amount, rub, created_at)
            VALUES (?, 'stars', ?, ?, ?)
        """, (user_id, amount, rub, _now()))
        await db.commit()
    await add_ref_bonus(user_id, rub)


async def add_premium_purchase(user_id: int, months: int, rub: float) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            UPDATE users SET
                total_premium_months = total_premium_months + ?,
                total_premium_rub = total_premium_rub + ?,
                total_deposit = total_deposit + ?
            WHERE user_id = ?
        """, (months, rub, rub, user_id))
        await db.execute("""
            INSERT INTO purchases (user_id, kind, amount, rub, created_at)
            VALUES (?, 'premium', ?, ?, ?)
        """, (user_id, months, rub, _now()))
        await db.commit()
    await add_ref_bonus(user_id, rub)


async def add_gift_purchase(user_id: int, rub: float) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            UPDATE users SET
                total_deposit = total_deposit + ?
            WHERE user_id = ?
        """, (rub, user_id))
        await db.execute("""
            INSERT INTO purchases (user_id, kind, amount, rub, created_at)
            VALUES (?, 'gift', 1, ?, ?)
        """, (user_id, rub, _now()))
        await db.commit()
    await add_ref_bonus(user_id, rub)


async def add_nft_purchase(user_id: int, rub: float) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            UPDATE users SET
                total_deposit = total_deposit + ?
            WHERE user_id = ?
        """, (rub, user_id))
        await db.execute("""
            INSERT INTO purchases (user_id, kind, amount, rub, created_at)
            VALUES (?, 'nft', 1, ?, ?)
        """, (user_id, rub, _now()))
        await db.commit()
    await add_ref_bonus(user_id, rub)


async def add_ton_purchase(user_id: int, qty: float, rub: float) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            UPDATE users SET
                total_deposit = total_deposit + ?
            WHERE user_id = ?
        """, (rub, user_id))
        await db.execute("""
            INSERT INTO purchases (user_id, kind, amount, rub, created_at)
            VALUES (?, 'ton', ?, ?, ?)
        """, (user_id, qty, rub, _now()))
        await db.commit()
    await add_ref_bonus(user_id, rub)


async def add_ref_bonus(user_id: int, rub: float) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT ref_id FROM users WHERE user_id = ?", (user_id,))
        row = await cur.fetchone()
        if row and row[0]:
            ref_id = row[0]
            bonus = round(rub * REF_PERCENT, 2)
            await db.execute("""
                UPDATE users SET
                    ref_balance = ref_balance + ?,
                    ref_total_income = ref_total_income + ?
                WHERE user_id = ?
            """, (bonus, bonus, ref_id))
            await db.commit()


async def get_referrals_count(user_id: int) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT COUNT(*) FROM users WHERE ref_id = ?", (user_id,))
        row = await cur.fetchone()
        return row[0] if row else 0


async def get_referrals(user_id: int, sort: str, page: int) -> list[tuple]:
    order = "total_deposit DESC" if sort == "sum" else "registered DESC"
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(f"""
            SELECT user_id, username, first_name, total_deposit, registered
            FROM users WHERE ref_id = ?
            ORDER BY {order}
            LIMIT 5 OFFSET ?
        """, (user_id, page * 5))
        return await cur.fetchall()


async def get_purchases(user_id: int, page: int = 0, per_page: int = 5) -> tuple[list[tuple], int]:
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "SELECT COUNT(*) FROM purchases WHERE user_id = ?", (user_id,)
        )
        total = (await cur.fetchone())[0]
        cur = await db.execute("""
            SELECT id, kind, amount, rub, created_at
            FROM purchases WHERE user_id = ?
            ORDER BY id DESC
            LIMIT ? OFFSET ?
        """, (user_id, per_page, page * per_page))
        rows = await cur.fetchall()
        return rows, total


async def create_withdrawal(user_id: int, method: str, amount: float, requisites: str) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            INSERT INTO withdrawals (user_id, method, amount, requisites, created_at)
            VALUES (?, ?, ?, ?, ?)
        """, (user_id, method, amount, requisites, _now()))
        await db.commit()


async def deduct_ref_balance(user_id: int, amount: float) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            UPDATE users SET ref_balance = MAX(0, ref_balance - ?)
            WHERE user_id = ?
        """, (amount, user_id))
        await db.commit()


# ────────────────────────  ХЕЛПЕРЫ  ────────────────────────

def price_uah(amount: int) -> float:
    return round(amount * PRICE_PER_STAR_UAH, 2)


def price_usdt(amount: int) -> float:
    return round(price_uah(amount) / UAH_PER_USDT, 2)


def sell_uah(amount: int) -> float:
    return round(amount * SELL_RATE_UAH, 2)


def price_gram(uah: float) -> float:
    return round(uah * GRAM_PER_UAH, 4)


def fmt_uah(value: float) -> str:
    if abs(value - round(value)) < 1e-9:
        return f"{int(round(value))}"
    return f"{value:.2f}"


def gen_comment() -> int:
    return random.randint(10000000, 99999999)


def kbe(text: str, cb: str | None = None, url: str | None = None, icon: str | None = None) -> InlineKeyboardButton:
    eid = None
    if icon is not None:
        eid = E.get(icon)
    else:
        text, eid = _extract_icon(text)
    kwargs: dict = {"text": text}
    if cb is not None:
        kwargs["callback_data"] = cb
    if url is not None:
        kwargs["url"] = url
    if eid and "icon_custom_emoji_id" in InlineKeyboardButton.model_fields:
        kwargs["icon_custom_emoji_id"] = eid
    return InlineKeyboardButton(**kwargs)


def fmt_date(iso: str | None) -> str:
    if not iso:
        return "—"
    try:
        dt = datetime.fromisoformat(iso)
        return dt.strftime("%d.%m.%Y %H:%M")
    except Exception:
        return iso[:16].replace("T", " ")


def user_tag(u) -> str:
    username = getattr(u, "username", None)
    if username:
        return f"@{username}"
    name = (getattr(u, "first_name", "") or "").strip()
    if name:
        return name
    return f"ID {getattr(u, 'id', '?')}"


def is_self_recipient(recipient: str | None) -> bool:
    return recipient in (None, "", "себе", "self")


async def notify_owner(text: str) -> None:
    try:
        if OWNER_ID:
            await bot.send_message(OWNER_ID, text)
        else:
            await bot.send_message(f"@{SUPPORT_HANDLE}", text)
    except Exception as e:
        logging.error(f"Failed to notify owner: {e}")


async def send_screen(target, text: str, kb: InlineKeyboardMarkup | None = None) -> None:
    if isinstance(target, CallbackQuery):
        msg = target.message
        chat_id = target.from_user.id
    elif isinstance(target, Message):
        msg = target
        chat_id = target.chat.id
    else:
        return

    if isinstance(target, CallbackQuery) and msg is not None and getattr(msg, "photo", None):
        try:
            if len(text) <= 1024:
                await msg.edit_caption(caption=text, reply_markup=kb)
                return
            else:
                await msg.edit_caption(caption="📄 <b>Документ</b>", reply_markup=kb)
                await bot.send_message(chat_id=chat_id, text=text)
                return
        except TelegramBadRequest as e:
            if "message is not modified" in str(e).lower():
                return
            logging.warning(f"edit_caption failed: {e}")
        except Exception as e:
            logging.warning(f"edit_caption failed: {e}")

    if isinstance(target, CallbackQuery) and msg is not None and getattr(msg, "text", None):
        try:
            if len(text) <= 4096:
                await msg.edit_text(text=text, reply_markup=kb)
                return
            else:
                await msg.edit_text(text="📄 <b>Документ</b>", reply_markup=kb)
                await bot.send_message(chat_id=chat_id, text=text)
                return
        except TelegramBadRequest as e:
            if "message is not modified" in str(e).lower():
                return
            logging.warning(f"edit_text failed: {e}")
        except Exception as e:
            logging.warning(f"edit_text failed: {e}")

    if PHOTO_PATH is not None:
        try:
            if len(text) <= 1024:
                await bot.send_photo(
                    chat_id=chat_id,
                    photo=FSInputFile(str(PHOTO_PATH)),
                    caption=text,
                    reply_markup=kb,
                )
                return
            else:
                await bot.send_photo(
                    chat_id=chat_id,
                    photo=FSInputFile(str(PHOTO_PATH)),
                    caption="📄 <b>Документ</b>",
                    reply_markup=kb,
                )
                await bot.send_message(chat_id=chat_id, text=text)
                return
        except Exception as e:
            logging.warning(f"send_photo failed: {e}")

    try:
        await bot.send_message(chat_id=chat_id, text=text, reply_markup=kb)
    except Exception as e:
        logging.warning(f"send_message failed (user may have blocked bot): {e}")


# ────────────────────────  ГЛАВНОЕ МЕНЮ  ────────────────────────

def kb_main() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="🛒 Маркет NFT",
                web_app=WebAppInfo(url=WEBAPP_URL),
            ),
        ],
        [
            kbe("⭐ Купить звёзды",  "buy_stars"),
            kbe("💸 Продать звёзды", "sell_stars"),
        ],
        [
            kbe("👑 Премиум",       "premium"),
            kbe("🎁 Купить подарок","buy_gift"),
        ],
        [
            kbe("🪙 Купить TON",     "buy_ton"),
        ],
        [
            kbe("📞 Поддержка",  url=SUPPORT_URL),
            kbe("💬 Отзывы",     url=REVIEWS_URL),
            kbe("💡 Информация", "info"),
        ],
        [
            kbe("😎 Профиль", "profile"),
            kbe("🧾 Чеки",    "checks"),
        ],
    ])


def kb_recipient() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            kbe("🪙 Себе",     "bs_self"),
            kbe("💎 Подарить", "bs_gift"),
        ],
        [kbe("⬇️ Назад", "menu")],
    ])


def kb_method() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            kbe("💎 Tonkeeper", "bs_method:ton"),
            kbe("💳 Укр карта", "bs_method:card"),
        ],
        [kbe("⬇️ Назад", "buy_stars")],
    ])


def kb_amounts() -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for i in range(0, len(STAR_AMOUNTS), 2):
        chunk = STAR_AMOUNTS[i:i + 2]
        rows.append([
            kbe(f"⭐ {amt} — {fmt_uah(price_uah(amt))} ₴", f"bs_amount:{amt}")
            for amt in chunk
        ])
    rows.append([kbe("⬇️ Назад", "bs_back_method")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def kb_confirm_username(username: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            kbe("✅ Подтвердить", f"bs_gift_confirm:{username}"),
            kbe("🚫 Отменить",    "bs_gift_cancel"),
        ],
    ])


def kb_payment() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [kbe("✅ Я оплатил", "bs_paid")],
        [kbe("⬇️ Назад", "bs_back_amount")],
    ])


def kb_back() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [kbe("⬇️ Назад", "menu")],
    ])


def kb_sell_methods() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            kbe("💳 Банк. карта Украина", "ss_method:card"),
            kbe("💎 GRAM(USDT)",          "ss_method:gram"),
        ],
        [kbe("⬇️ Назад", "menu")],
    ])


def kb_sell_confirm() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            kbe("⭐ Оплатить счёт", "ss_pay"),
            kbe("🚫 Отмена",        "menu"),
        ],
    ])


def kb_premium_recipient() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            kbe("👤 Себе",     "pm_self"),
            kbe("🎁 Подарить", "pm_gift"),
        ],
        [kbe("⬇️ Назад", "menu")],
    ])


def kb_premium_months() -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for key, plan in PREMIUM_PLANS.items():
        rows.append([
            kbe(f"👑 {plan['label']} — {plan['price']:,} ₴", f"pm_months:{key}")
        ])
    rows.append([kbe("⬇️ Назад", "premium")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def kb_premium_methods() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            kbe("💎 GRAM",      "pm_method:gram"),
            kbe("💳 Укр карта", "pm_method:card"),
        ],
        [kbe("⬇️ Назад", "pm_back_months")],
    ])


def kb_premium_payment() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [kbe("✅ Я оплатил", "pm_paid")],
        [kbe("⬇️ Назад", "pm_back_method")],
    ])


def kb_gift_recipient() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            kbe("👤 Себе",     "gf_self"),
            kbe("🎁 Подарить", "gf_gift"),
        ],
        [kbe("⬇️ Назад", "menu")],
    ])


def kb_gift_select(page: int) -> InlineKeyboardMarkup:
    gifts = GIFTS_PAGE1 if page == 1 else GIFTS_PAGE2
    rows: list[list[InlineKeyboardButton]] = []
    for i in range(0, len(gifts), 2):
        chunk = gifts[i:i + 2]
        rows.append([
            kbe(f"{g['emoji']} {g['name']} — {g['price']} ₴", f"gf_select:{g['key']}")
            for g in chunk
        ])
    if page == 1:
        rows.append([kbe("1/2", "gf_page:1"), kbe("➡️", "gf_page:2")])
    else:
        rows.append([kbe("⬅️", "gf_page:1"), kbe("2/2", "gf_page:2")])
    rows.append([kbe("⬇️ Назад", "buy_gift")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def kb_gift_comment(anonymous: bool) -> InlineKeyboardMarkup:
    anon_text = "анонимно да" if anonymous else "анонимно нет"
    return InlineKeyboardMarkup(inline_keyboard=[
        [kbe(anon_text, "gf_toggle_anon")],
        [
            kbe("✏️ Добавить комментарий", "gf_add_comment"),
            kbe("➡️ Отправить без комментария", "gf_skip_comment"),
        ],
        [kbe("⬇️ Назад", "gf_back_select")],
    ])


def kb_gift_comment_input() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [kbe("🚫 Передумал отправлять комментарий", "gf_skip_comment")],
        [kbe("⬇️ Назад", "gf_back_comment")],
    ])


def kb_gift_time() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [kbe("📤 Отправить сразу", "gf_send_now")],
        [kbe("⏰ Отправить ко времени", "gf_send_scheduled")],
        [kbe("⬇️ Назад", "gf_back_comment")],
    ])


def kb_gift_methods() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            kbe("💎 GRAM",      "gf_method:gram"),
            kbe("💳 Укр карта", "gf_method:card"),
        ],
        [kbe("⬇️ Назад", "gf_back_time")],
    ])


def kb_gift_payment() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [kbe("✅ Я оплатил", "gf_paid")],
        [kbe("⬇️ Назад", "gf_back_method")],
    ])


# ────────────────────────  КЛАВИАТУРЫ NFT  ────────────────────────

def kb_nft_page(page: int) -> InlineKeyboardMarkup:
    items = NFT_PAGES.get(page, NFT_PAGE1)
    rows: list[list[InlineKeyboardButton]] = []
    for i in range(0, len(items), 2):
        chunk = items[i:i + 2]
        rows.append([
            kbe(f"{g['emoji']} {g['price']} грн", f"nft_open:{page}:{g['key']}")
            for g in chunk
        ])
    nav: list[InlineKeyboardButton] = []
    if page > 1:
        nav.append(kbe("◀️", f"nft_page:{page - 1}"))
    else:
        nav.append(kbe("·", "checks_noop"))
    nav.append(kbe(f"{page}/4", "checks_noop"))
    if page < 4:
        nav.append(kbe("▶️", f"nft_page:{page + 1}"))
    else:
        nav.append(kbe("·", "checks_noop"))
    rows.append(nav)
    rows.append([kbe("⬇️ Назад", "menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def kb_nft_open(page: int, key: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            kbe("⬇️ Назад", f"nft_page:{page}"),
            kbe("🛒 Купити", f"nft_buy:{page}:{key}"),
        ],
    ])


def kb_nft_recipient(page: int, key: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            kbe("👤 Собі",  f"nft_self:{page}:{key}"),
            kbe("👥 Другу", f"nft_gift:{page}:{key}"),
        ],
        [kbe("⬇️ Назад", f"nft_open:{page}:{key}")],
    ])


def kb_nft_method(page: int, key: str, recipient: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            kbe("💎 Tonkeeper", f"nft_method:{page}:{key}:{recipient}:ton"),
            kbe("💳 Укр карта", f"nft_method:{page}:{key}:{recipient}:card"),
        ],
        [kbe("⬇️ Назад", f"nft_buy:{page}:{key}")],
    ])


def kb_nft_payment(page: int, key: str, recipient: str, method: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [kbe("✅ Я оплатил", f"nft_paid:{page}:{key}:{recipient}:{method}")],
        [kbe("⬇️ Назад", f"nft_method:{page}:{key}:{recipient}:{method}")],
    ])


# ────────────────────────  КЛАВИАТУРЫ TON  ────────────────────────

def kb_ton_back() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [kbe("⬇️ Назад", "menu")],
    ])


def kb_ton_payment() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [kbe("✅ Я оплатил", "ton_paid")],
        [kbe("⬇️ Назад", "menu")],
    ])


# ────────────────────────  КЛАВИАТУРЫ ИНФОРМАЦИИ  ────────────────────────

def kb_info() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [kbe("📜 Правила",                  "info_rules")],
        [kbe("🔒 Политика конфиденциальности","info_privacy")],
        [kbe("📄 Публичная оферта",         "info_offer")],
        [kbe("👑 Франшиза",                 "info_franchise")],
        [kbe("📞 Поддержка",                url=SUPPORT_URL)],
        [kbe("⬇️ Назад",                    "menu")],
    ])


def kb_info_doc() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [kbe("⬇️ Назад", "info")],
    ])


def kb_info_franchise() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [kbe("💬 Связаться", url=SUPPORT_URL)],
        [kbe("⬇️ Назад", "info")],
    ])


def kb_profile() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [kbe("👥 Реферальная система", "ref_system")],
        [kbe("⬇️ Назад", "menu")],
    ])


def kb_ref_system() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [kbe("💸 Вывести", "ref_withdraw")],
        [kbe("👥 Мои рефералы", "ref_list")],
        [kbe("⬇️ Назад", "profile")],
    ])


def kb_ref_withdraw() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            kbe("💎 GRAM", "rw_method:gram"),
            kbe("⭐ СТАРС", "rw_method:stars"),
        ],
        [kbe("💳 УКР БАНК", "rw_method:card")],
        [kbe("⬇️ Назад", "ref_system")],
    ])


def kb_ref_withdraw_confirm(method: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [kbe("✅ Вывести", f"rw_confirm:{method}")],
        [kbe("⬇️ Назад", "ref_withdraw")],
    ])


def kb_ref_list(sort: str) -> InlineKeyboardMarkup:
    sort_label = (
        "📊 Сортировка по сумме покупок"
        if sort == "sum"
        else "📅 Сортировка по дате"
    )
    return InlineKeyboardMarkup(inline_keyboard=[
        [kbe(sort_label, "ref_list_sort")],
        [kbe("➡️ Перелистнуть страницу", "ref_list_next")],
        [kbe("⬇️ Назад", "ref_system")],
    ])


def kb_checks(page: int, total_pages: int) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    nav: list[InlineKeyboardButton] = []
    if page > 0:
        nav.append(kbe("⬅️ Предыдущая", f"checks_page:{page - 1}"))
    else:
        nav.append(kbe("·", "checks_noop"))
    nav.append(kbe(f"📄 {page + 1}/{total_pages}", "checks_noop"))
    if page < total_pages - 1:
        nav.append(kbe("Следующая ➡️", f"checks_page:{page + 1}"))
    else:
        nav.append(kbe("·", "checks_noop"))
    rows.append(nav)
    rows.append([kbe("🛒 Купить звёзды", "buy_stars")])
    rows.append([kbe("⬇️ Назад", "menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def kb_checks_empty() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [kbe("⭐ Купить звёзды", "buy_stars")],
        [kbe("👑 Премиум",       "premium")],
        [kbe("🎁 Купить подарок","buy_gift")],
        [kbe("⬇️ Назад",         "menu")],
    ])


# ────────────────────────  СТАРТ  ────────────────────────

@dp.message(CommandStart())
async def cmd_start(message: Message) -> None:
    ref_id = None
    parts = message.text.split()
    if len(parts) > 1 and parts[1].isdigit():
        candidate = int(parts[1])
        if candidate != message.from_user.id:
            ref_id = candidate
    await ensure_user(
        message.from_user.id,
        message.from_user.username,
        message.from_user.first_name or "—",
        ref_id,
    )
    if not await check_subscription(message.from_user.id, use_cache=False):
        await send_screen(message, SUBSCRIBE_TEXT, kb_subscribe())
        return
    await send_screen(
        message,
        f"👋 Привет, <b>{message.from_user.first_name or 'друг'}</b>!\n\n"
        "Здесь вы можете быстро приобрести Telegram Stars и подарки на свой аккаунт за гривны",
        kb_main(),
    )


@dp.callback_query(F.data == "check_sub")
async def cb_check_sub(call: CallbackQuery, state: FSMContext) -> None:
    await ensure_user(call.from_user.id, call.from_user.username, call.from_user.first_name or "—")
    ok = await check_subscription(call.from_user.id, use_cache=False)
    if not ok:
        # answer ДО send_screen — алерт появляется сразу
        await safe_answer(call, "Вы не подписаны на канал ❌", show_alert=True)
        await send_screen(call, SUBSCRIBE_NOT_YET_TEXT, kb_subscribe())
        return
    await safe_answer(call, "Подписка подтверждена ✅")
    await state.clear()
    await send_screen(
        call,
        f"👋 Привет, <b>{call.from_user.first_name or 'друг'}</b>!\n\n"
        "Здесь вы можете быстро приобрести Telegram Stars и подарки на свой аккаунт за гривны",
        kb_main(),
    )


@dp.message(Command("menu"))
async def cmd_menu(message: Message, state: FSMContext) -> None:
    await state.clear()
    await ensure_user(message.from_user.id, message.from_user.username, message.from_user.first_name or "—")
    if not await check_subscription(message.from_user.id, use_cache=False):
        await send_screen(message, SUBSCRIBE_TEXT, kb_subscribe())
        return
    await send_screen(message, "Главное меню:", kb_main())


@dp.callback_query(F.data == "menu")
async def cb_menu(call: CallbackQuery, state: FSMContext) -> None:
    await safe_answer(call)
    await ensure_user(call.from_user.id, call.from_user.username, call.from_user.first_name or "—")
    if not await check_subscription(call.from_user.id, use_cache=True):
        await send_screen(call, SUBSCRIBE_TEXT, kb_subscribe())
        return
    await state.clear()
    await send_screen(
        call,
        "👋 Привет!\n\n"
        "Здесь вы можете быстро приобрести Telegram Stars и подарки на свой аккаунт за гривны",
        kb_main(),
    )


@dp.callback_query(F.data == "checks_noop")
async def cb_checks_noop(call: CallbackQuery) -> None:
    await safe_answer(call)


# ────────────────────────  ПОКУПКА ЗВЁЗД  ────────────────────────

@dp.callback_query(F.data == "buy_stars")
async def cb_buy_stars(call: CallbackQuery, state: FSMContext) -> None:
    await safe_answer(call)
    await ensure_user(call.from_user.id, call.from_user.username, call.from_user.first_name or "—")
    await state.clear()
    await send_screen(
        call,
        "⭐ <b>Выбор получателя звёзд</b>\n\n"
        f"Цена за 1 звезду: <b>{PRICE_PER_STAR_UAH:.2f} ₴</b>\n\n"
        "Выберите, кому Вы хотите купить Telegram Stars",
        kb_recipient(),
    )


@dp.callback_query(F.data == "bs_self")
async def cb_bs_self(call: CallbackQuery, state: FSMContext) -> None:
    await safe_answer(call)
    u = call.from_user
    await ensure_user(u.id, u.username, u.first_name or "—")
    display = user_tag(u)
    orders.setdefault(u.id, {})
    orders[u.id]["recipient"] = "self"
    orders[u.id]["recipient_display"] = display
    await state.clear()
    await send_screen(call, "💳 <b>Выберите способ оплаты</b>\n\nВыберите удобный вариант оплаты:", kb_method())


@dp.callback_query(F.data == "bs_gift")
async def cb_bs_gift(call: CallbackQuery, state: FSMContext) -> None:
    await safe_answer(call)
    await state.set_state(BuyStars.waiting_username)
    await send_screen(
        call,
        "⭐ <b>Покупка звёзд</b>\n\n"
        "🔎 Введите юзернейм пользователя, которому будем дарить звёзды:\n"
        "— Пример: @gllok17",
        InlineKeyboardMarkup(inline_keyboard=[[kbe("⬇️ Назад", "buy_stars")]]),
    )


@dp.message(BuyStars.waiting_username, F.text)
async def msg_username(message: Message, state: FSMContext) -> None:
    raw = message.text.strip()
    username = raw.lstrip("@").strip()
    if (not username or not username.replace("_", "").isalnum() or len(username) < 3 or len(username) > 32):
        await send_screen(
            message,
            "❗ Некорректный юзернейм. Попробуй ещё раз, например: @gllok17",
            InlineKeyboardMarkup(inline_keyboard=[[kbe("⬇️ Назад", "buy_stars")]]),
        )
        return
    await state.update_data(gift_username=username)
    await send_screen(
        message,
        "⭐ <b>Покупка звёзд</b>\n\n"
        f"👤 Имя пользователя: @{username}\n\n"
        "Подтвердите действие:",
        kb_confirm_username(username),
    )


@dp.callback_query(F.data.startswith("bs_gift_confirm:"))
async def cb_gift_confirm(call: CallbackQuery, state: FSMContext) -> None:
    await safe_answer(call)
    username = call.data.split(":", 1)[1]
    u = call.from_user
    await ensure_user(u.id, u.username, u.first_name or "—")
    orders.setdefault(u.id, {})
    orders[u.id]["recipient"] = f"@{username}"
    orders[u.id]["recipient_display"] = f"@{username}"
    await state.clear()
    await send_screen(call, "💳 <b>Выберите способ оплаты</b>\n\nВыберите удобный вариант оплаты:", kb_method())


@dp.callback_query(F.data == "bs_gift_cancel")
async def cb_gift_cancel(call: CallbackQuery, state: FSMContext) -> None:
    await safe_answer(call)
    await state.clear()
    await send_screen(call, "Главное меню:", kb_main())


@dp.callback_query(F.data.startswith("bs_method:"))
async def cb_method(call: CallbackQuery) -> None:
    await safe_answer(call)
    method = call.data.split(":", 1)[1]
    u = call.from_user
    await ensure_user(u.id, u.username, u.first_name or "—")
    orders.setdefault(u.id, {})
    orders[u.id]["method"] = method
    recipient = orders[u.id].get("recipient_display", "себе")
    await send_screen(
        call,
        "⭐ <b>Покупка звёзд</b>\n\n"
        f"👤 Получатель: {recipient}\n\n"
        "— Минимум: 50 звёзд\n"
        "— Максимум (за один заказ): 100 000 звёзд\n\n"
        "🔎 Выберите количество звёзд для пoкyпки:",
        kb_amounts(),
    )


@dp.callback_query(F.data == "bs_back_method")
async def cb_back_method(call: CallbackQuery) -> None:
    await safe_answer(call)
    await send_screen(call, "💳 <b>Выберите способ оплаты</b>\n\nВыберите удобный вариант оплаты:", kb_method())


@dp.callback_query(F.data.startswith("bs_amount:"))
async def cb_amount(call: CallbackQuery) -> None:
    amount = int(call.data.split(":", 1)[1])
    if amount < 50 or amount > 100000:
        await safe_answer(call, "Недопустимое количество", show_alert=True)
        return
    await safe_answer(call)
    orders.setdefault(call.from_user.id, {})
    orders[call.from_user.id]["amount"] = amount
    await show_payment(call, amount)


async def show_payment(call: CallbackQuery, amount: int) -> None:
    o = orders[call.from_user.id]
    method = o.get("method", "ton")
    recipient = o.get("recipient_display", "себе")
    if method == "ton":
        requisite   = f"<code>{TONKEEPER_ADDR}</code>"
        pay_str     = f"{price_usdt(amount):.2f} USDT"
        step2_line  = "2. Выберите криптовалюту на открывшейся странице\n"
    else:
        requisite   = f"<code>{UAH_CARD}</code>"
        pay_str     = f"{price_uah(amount):.2f} UAH"
        step2_line  = "2. Переведите сумму на карту\n"
    await send_screen(
        call,
        "⭐ <b>Покупка звёзд</b>\n\n"
        f"👤 Получатель: {recipient}\n\n"
        f"Для пополнения <b>{amount} Telegram Stars</b>\n\n"
        f"1. Реквезиты для оплаты:\n{requisite}\n\n"
        f"{step2_line}"
        "3. Завершите оплату\n\n"
        f"Сумма к оплате: <b>{pay_str}</b>\n\n"
        "⏳ На оплату счёта есть 30 минут. После оплаты бот получит оповещение и автоматически обработает заказ",
        kb_payment(),
    )


@dp.callback_query(F.data == "bs_back_amount")
async def cb_back_amount(call: CallbackQuery) -> None:
    await safe_answer(call)
    recipient = orders.get(call.from_user.id, {}).get("recipient_display", "себе")
    await send_screen(
        call,
        "⭐ <b>Покупка звёзд</b>\n\n"
        f"👤 Получатель: {recipient}\n\n"
        "— Минимум: 50 звёзд\n"
        "— Максимум (за один заказ): 100 000 звёзд\n\n"
        "🔎 Выберите количество звёзд для пoкyпки:",
        kb_amounts(),
    )


@dp.callback_query(F.data == "bs_paid")
async def cb_paid(call: CallbackQuery) -> None:
    o = orders.get(call.from_user.id, {})
    amount    = o.get("amount", 0)
    method    = o.get("method", "ton")
    recipient = o.get("recipient_display", "себе")
    u = call.from_user
    if amount <= 0:
        await safe_answer(call, "Сначала выберите количество звёзд", show_alert=True)
        return
    await safe_answer(call)
    await ensure_user(u.id, u.username, u.first_name or "—")
    if is_self_recipient(recipient):
        recipient = user_tag(u)
        orders[call.from_user.id]["recipient_display"] = recipient
    pay_str = f"{price_usdt(amount):.2f} USDT" if method == "ton" else f"{price_uah(amount):.2f} UAH"
    await add_stars_purchase(u.id, amount, price_uah(amount))
    method_label = "Tonkeeper" if method == "ton" else "Укр карта"
    tag = user_tag(u)
    username_line = f"@{u.username}" if u.username else "нет username"
    await notify_owner(
        "🎉 <b>Новая оплата звёзд!</b>\n\n"
        f"👤 Покупатель: <b>{u.first_name or '—'}</b>\n"
        f"🔗 Юзернейм: {username_line}\n"
        f"📞 Тег: {tag}\n"
        f"🆔 ID: <code>{u.id}</code>\n\n"
        f"📌 Куда начислить звёзды: <b>{recipient}</b>\n"
        f"⭐ Количество: <b>{amount}</b>\n"
        f"💰 Сумма: <b>{pay_str}</b>\n"
        f"💳 Метод: <b>{method_label}</b>"
    )
    await send_screen(
        call,
        "✅ <b>Заявка отправлена!</b>\n\n"
        "Мы получили уведомление о вашей оплате:\n"
        f"⭐ {amount} звёзд → {recipient}\n"
        f"💰 {pay_str}\n\n"
        "⏳ Ожидайте оплату в течение 20 минут. После подтверждения оплаты звёзды будут начислены получателю.",
        InlineKeyboardMarkup(inline_keyboard=[[kbe("⬇️ На главную", "menu")]]),
    )


# ────────────────────────  ПРОДАЖА ЗВЁЗД  ────────────────────────

@dp.callback_query(F.data == "sell_stars")
async def cb_sell_stars(call: CallbackQuery, state: FSMContext) -> None:
    await safe_answer(call)
    await ensure_user(call.from_user.id, call.from_user.username, call.from_user.first_name or "—")
    await state.set_state(SellStars.waiting_amount)
    await send_screen(
        call,
        "Продажа звёзд\n\n"
        f"💰 Курс выкупа: <b>{SELL_RATE_UAH:.2f}₴</b> за 1 ⭐\n\n"
        "— Минимум: 50 звёзд\n"
        "— Максимум (за один заказ): 100,000 звёзд\n\n"
        "🔎 Введите количество звёзд для продажи:",
        InlineKeyboardMarkup(inline_keyboard=[[kbe("⬇️ Назад", "menu")]]),
    )


@dp.message(SellStars.waiting_amount, F.text)
async def msg_sell_amount(message: Message, state: FSMContext) -> None:
    await ensure_user(message.from_user.id, message.from_user.username, message.from_user.first_name or "—")
    raw = message.text.strip()
    if not raw.isdigit():
        await send_screen(message, "❗ Введите число из списка: " + ", ".join(map(str, STAR_AMOUNTS)))
        return
    amount = int(raw)
    if amount not in STAR_AMOUNTS:
        await send_screen(message, "❗ Недопустимое количество. Доступно: " + ", ".join(map(str, STAR_AMOUNTS)))
        return
    await state.update_data(sell_amount=amount)
    total = sell_uah(amount)
    await send_screen(
        message,
        "Выбранное количество для продажи: "
        f"<b>{amount} Stars</b>\n\n"
        f"💰 К выплате: <b>{fmt_uah(total)}₴</b>\n\n"
        "Выберите метод для получения средств",
        kb_sell_methods(),
    )


@dp.callback_query(F.data.startswith("ss_method:"))
async def cb_sell_method(call: CallbackQuery, state: FSMContext) -> None:
    u = call.from_user
    await ensure_user(u.id, u.username, u.first_name or "—")
    method = call.data.split(":", 1)[1]
    data = await state.get_data()
    amount = data.get("sell_amount")
    if not amount:
        await safe_answer(call, "Сначала введите количество звёзд", show_alert=True)
        return
    await safe_answer(call)
    await state.update_data(sell_method=method)
    await state.set_state(SellStars.waiting_requisites)
    total = sell_uah(amount)
    if method == "gram":
        text = (
            "Продажа звезд за GRAM\n\n"
            "Введите адрес вашего GRAM кошелька:\n\n"
            f"💰 Сумма к получению: <b>{fmt_uah(total)}₴</b> в GRAM (без комиссии)"
        )
    else:
        text = (
            "Продажа звезд на карту\n\n"
            "Введите реквезиты вашей карты:\n\n"
            f"💰 Сумма к получению: <b>{fmt_uah(total)}₴</b>"
        )
    await send_screen(call, text, InlineKeyboardMarkup(inline_keyboard=[[kbe("⬇️ Назад", "sell_stars")]]))


@dp.message(SellStars.waiting_requisites, F.text)
async def msg_sell_requisites(message: Message, state: FSMContext) -> None:
    await ensure_user(message.from_user.id, message.from_user.username, message.from_user.first_name or "—")
    req = message.text.strip()
    if len(req) < 8:
        await send_screen(message, "❗ Слишком короткие реквизиты. Введите корректные данные.")
        return
    data = await state.get_data()
    amount = data.get("sell_amount")
    method = data.get("sell_method", "gram")
    await state.update_data(sell_requisites=req)
    total = sell_uah(amount)
    if method == "gram":
        masked = req[:12] + "..." + req[-6:] if len(req) > 18 else req
        method_label = "GRAM"
        req_label = "Кошелёк"
        sum_line = f"{fmt_uah(total)}₴ в GRAM"
    else:
        masked = "**** " + req[-4:] if len(req) >= 4 else req
        method_label = "карту"
        req_label = "Карта"
        sum_line = f"{fmt_uah(total)}₴"
    await state.update_data(sell_masked=masked)
    await send_screen(
        message,
        f"Проверьте данные продажи звезд за {method_label}:\n\n"
        f"• {req_label}: <code>{masked}</code>\n"
        f"• Сумма: <b>{sum_line}</b>\n\n"
        "Обращаем ваше внимание, что выплата средств за продажу звёзд может "
        "задержаться до 21 дней включительно, в случае обнаружения нашей системой "
        "подозрительных факторов. В таком случае, выплату можно будет получить, "
        "обратившись в поддержку, и предоставив доказательства легального "
        "происхождения звезд\n"
        "⚠️ Важно: звезды, купленные через @PremiumBot или через внутреннюю оплату "
        "Google Play/App Store моментальной выплате не подлежат.\n\n"
        "⭐ Оплатите счет, нажав на кнопку ниже, чтобы продолжить",
        kb_sell_confirm(),
    )


@dp.callback_query(F.data == "ss_pay")
async def cb_sell_pay(call: CallbackQuery, state: FSMContext) -> None:
    u = call.from_user
    await ensure_user(u.id, u.username, u.first_name or "—")
    data = await state.get_data()
    amount = data.get("sell_amount")
    method = data.get("sell_method", "gram")
    req = data.get("sell_requisites")
    if not amount or not req:
        await safe_answer(call, "Данные заказа потеряны, начните заново", show_alert=True)
        return
    await safe_answer(call)
    await state.clear()
    pending_sells[u.id] = {"amount": amount, "method": method, "req": req}
    payload = f"sell:{u.id}"
    await send_screen(
        call,
        "⭐ <b>Счёт на оплату</b>\n\n"
        f"Для завершения продажи <b>{amount} Stars</b> оплатите счёт "
        "через Telegram Stars.\n\n"
        "После оплаты с вами свяжутся для перевода средств.",
    )
    await bot.send_invoice(
        chat_id=u.id,
        title=f"{amount} Stars",
        description=f"Продажа {amount} звёзд. Выплата: {fmt_uah(sell_uah(amount))}₴",
        payload=payload,
        provider_token="",
        currency="XTR",
        prices=[LabeledPrice(label=f"{amount} Stars", amount=amount)],
    )


# ────────────────────────  PREMIUM  ────────────────────────

@dp.callback_query(F.data == "premium")
async def cb_premium(call: CallbackQuery, state: FSMContext) -> None:
    await safe_answer(call)
    await ensure_user(call.from_user.id, call.from_user.username, call.from_user.first_name or "—")
    await state.clear()
    premium_orders.pop(call.from_user.id, None)
    await send_screen(
        call,
        "👑 <b>Telegram Premium</b>\n\n"
        "Выберите, кому оформить подписку:",
        kb_premium_recipient(),
    )


@dp.callback_query(F.data == "pm_self")
async def cb_pm_self(call: CallbackQuery, state: FSMContext) -> None:
    await safe_answer(call)
    u = call.from_user
    await ensure_user(u.id, u.username, u.first_name or "—")
    premium_orders[u.id] = {"recipient": user_tag(u), "is_self": True}
    await state.clear()
    await send_screen(
        call,
        "👑 <b>Telegram Premium</b>\n\n"
        f"👤 Получатель: <b>{user_tag(u)}</b>\n\n"
        "Выберите срок подписки:",
        kb_premium_months(),
    )


@dp.callback_query(F.data == "pm_gift")
async def cb_pm_gift(call: CallbackQuery, state: FSMContext) -> None:
    await safe_answer(call)
    await state.set_state(PremiumBuy.waiting_username)
    await send_screen(
        call,
        "👑 <b>Telegram Premium</b>\n\n"
        "🔎 Введите юзернейм получателя:\n— Пример: @gllok17",
        InlineKeyboardMarkup(inline_keyboard=[[kbe("⬇️ Назад", "premium")]]),
    )


@dp.message(PremiumBuy.waiting_username, F.text)
async def msg_pm_username(message: Message, state: FSMContext) -> None:
    raw = message.text.strip().lstrip("@").strip()
    if (not raw or not raw.replace("_", "").isalnum() or len(raw) < 3 or len(raw) > 32):
        await send_screen(
            message,
            "❗ Некорректный юзернейм. Попробуйте ещё раз, например: @gllok17",
            InlineKeyboardMarkup(inline_keyboard=[[kbe("⬇️ Назад", "premium")]]),
        )
        return
    u = message.from_user
    await ensure_user(u.id, u.username, u.first_name or "—")
    premium_orders[u.id] = {"recipient": f"@{raw}", "is_self": False}
    await state.clear()
    await send_screen(
        message,
        "👑 <b>Telegram Premium</b>\n\n"
        f"👤 Получатель: <b>@{raw}</b>\n\n"
        "Выберите срок подписки:",
        kb_premium_months(),
    )


@dp.callback_query(F.data.startswith("pm_months:"))
async def cb_pm_months(call: CallbackQuery) -> None:
    u = call.from_user
    key = call.data.split(":", 1)[1]
    plan = PREMIUM_PLANS.get(key)
    if not plan:
        await safe_answer(call, "Неверный тариф", show_alert=True)
        return
    await safe_answer(call)
    await ensure_user(u.id, u.username, u.first_name or "—")
    po = premium_orders.setdefault(u.id, {})
    po["plan_key"] = key
    po["months"] = plan["months"]
    po["price"] = plan["price"]
    po["label"] = plan["label"]
    recipient = po.get("recipient", user_tag(u))
    await send_screen(
        call,
        "👑 <b>Telegram Premium</b>\n\n"
        f"👤 Получатель: <b>{recipient}</b>\n"
        f"📅 Срок: <b>{plan['label']}</b>\n"
        f"💰 Стоимость: <b>{plan['price']} ₴</b>\n\n"
        "Выберите способ оплаты:",
        kb_premium_methods(),
    )


@dp.callback_query(F.data == "pm_back_months")
async def cb_pm_back_months(call: CallbackQuery) -> None:
    await safe_answer(call)
    await send_screen(
        call,
        "👑 <b>Telegram Premium</b>\n\n"
        "Выберите срок подписки:",
        kb_premium_months(),
    )


@dp.callback_query(F.data.startswith("pm_method:"))
async def cb_pm_method(call: CallbackQuery) -> None:
    u = call.from_user
    method = call.data.split(":", 1)[1]
    po = premium_orders.get(u.id, {})
    if not po.get("months"):
        await safe_answer(call, "Сначала выберите срок", show_alert=True)
        return
    await safe_answer(call)
    po["method"] = method
    price = po["price"]
    recipient = po.get("recipient", user_tag(u))
    if method == "gram":
        requisite = f"<code>{PREM_GRAM_ADDR}</code>"
        pay_str = f"{price_gram(price):.4f} GRAM"
        pay_hint = f"или эквивалент <b>{pay_str}</b>"
    else:
        requisite = f"<code>{UAH_CARD}</code>"
        pay_str = f"{fmt_uah(price)} UAH"
        pay_hint = f"<b>{pay_str}</b>"
    await send_screen(
        call,
        "👑 <b>Telegram Premium</b>\n\n"
        f"👤 Получатель: <b>{recipient}</b>\n"
        f"📅 Срок: <b>{po['label']}</b>\n"
        f"💰 Сумма: {pay_hint}\n\n"
        f"1. Реквизиты для оплаты:\n{requisite}\n\n"
        "2. Переведите сумму\n\n"
        "3. Нажмите «Я оплатил» после перевода\n\n"
        "⏳ На оплату счёта есть 30 минут.",
        kb_premium_payment(),
    )


@dp.callback_query(F.data == "pm_back_method")
async def cb_pm_back_method(call: CallbackQuery) -> None:
    await safe_answer(call)
    po = premium_orders.get(call.from_user.id, {})
    if not po.get("months"):
        await send_screen(call, "Выберите срок подписки:", kb_premium_months())
    else:
        await send_screen(call, "Выберите способ оплаты:", kb_premium_methods())


@dp.callback_query(F.data == "pm_paid")
async def cb_pm_paid(call: CallbackQuery) -> None:
    u = call.from_user
    po = premium_orders.get(u.id)
    if not po or not po.get("months"):
        await safe_answer(call, "Данные заказа потеряны, начните заново", show_alert=True)
        return
    await safe_answer(call)
    await ensure_user(u.id, u.username, u.first_name or "—")
    months = po["months"]
    price = po["price"]
    recipient = po.get("recipient", user_tag(u))
    method = po.get("method", "gram")
    method_label = "GRAM" if method == "gram" else "Укр карта"
    await add_premium_purchase(u.id, months, price)
    await notify_owner(
        "🎉 <b>Новая оплата Premium!</b>\n\n"
        f"👤 Покупатель: <b>{u.first_name or '—'}</b>\n"
        f"🔗 Юзернейм: @{u.username if u.username else 'нет'}\n"
        f"🆔 ID: <code>{u.id}</code>\n\n"
        f"📌 Получатель Premium: <b>{recipient}</b>\n"
        f"👑 Срок: <b>{po['label']}</b>\n"
        f"💰 Сумма: <b>{fmt_uah(price)} ₴</b>\n"
        f"💳 Метод: <b>{method_label}</b>"
    )
    premium_orders.pop(u.id, None)
    await send_screen(
        call,
        "✅ <b>Заявка на Premium отправлена!</b>\n\n"
        f"👤 Получатель: {recipient}\n"
        f"📅 Срок: {po['label']}\n"
        f"💰 {fmt_uah(price)} ₴\n\n"
        "⏳ После подтверждения оплаты Premium будет активирован.",
        InlineKeyboardMarkup(inline_keyboard=[[kbe("⬇️ На главную", "menu")]]),
    )


# ────────────────────────  ПОДАРКИ  ────────────────────────

@dp.callback_query(F.data == "buy_gift")
async def cb_buy_gift(call: CallbackQuery, state: FSMContext) -> None:
    await safe_answer(call)
    await ensure_user(call.from_user.id, call.from_user.username, call.from_user.first_name or "—")
    await state.clear()
    gift_orders.pop(call.from_user.id, None)
    await send_screen(
        call,
        "🎁 <b>Покупка подарка</b>\n\n"
        "Выберите, кому отправить подарок:",
        kb_gift_recipient(),
    )


@dp.callback_query(F.data == "gf_self")
async def cb_gf_self(call: CallbackQuery, state: FSMContext) -> None:
    await safe_answer(call)
    u = call.from_user
    await ensure_user(u.id, u.username, u.first_name or "—")
    gift_orders[u.id] = {
        "recipient": "self",
        "recipient_display": user_tag(u),
        "anonymous": False,
        "comment": None,
        "time": "now",
    }
    await state.clear()
    await send_screen(
        call,
        "🎁 <b>Покупка подарка</b>\n\n"
        "Выберите подарок:",
        kb_gift_select(1),
    )


@dp.callback_query(F.data == "gf_gift")
async def cb_gf_gift(call: CallbackQuery, state: FSMContext) -> None:
    await safe_answer(call)
    await state.set_state(BuyGift.waiting_username)
    await send_screen(
        call,
        "🎁 <b>Покупка подарка</b>\n\n"
        "🔎 Введите юзернейм получателя:\n— Пример: @gllok17",
        InlineKeyboardMarkup(inline_keyboard=[[kbe("⬇️ Назад", "buy_gift")]]),
    )


@dp.message(BuyGift.waiting_username, F.text)
async def msg_gf_username(message: Message, state: FSMContext) -> None:
    raw = message.text.strip().lstrip("@").strip()
    if (not raw or not raw.replace("_", "").isalnum() or len(raw) < 3 or len(raw) > 32):
        await send_screen(
            message,
            "❗ Некорректный юзернейм. Попробуйте ещё раз, например: @gllok17",
            InlineKeyboardMarkup(inline_keyboard=[[kbe("⬇️ Назад", "buy_gift")]]),
        )
        return
    u = message.from_user
    await ensure_user(u.id, u.username, u.first_name or "—")
    gift_orders[u.id] = {
        "recipient": f"@{raw}",
        "recipient_display": f"@{raw}",
        "anonymous": False,
        "comment": None,
        "time": "now",
    }
    await state.clear()
    await send_screen(
        message,
        "🎁 <b>Покупка подарка</b>\n\n"
        f"👤 Получатель: <b>@{raw}</b>\n\n"
        "Выберите подарок:",
        kb_gift_select(1),
    )


@dp.callback_query(F.data.startswith("gf_page:"))
async def cb_gf_page(call: CallbackQuery) -> None:
    await safe_answer(call)
    page = int(call.data.split(":", 1)[1])
    if page not in (1, 2):
        page = 1
    await send_screen(
        call,
        "🎁 <b>Покупка подарка</b>\n\n"
        "Выберите подарок:",
        kb_gift_select(page),
    )


@dp.callback_query(F.data == "gf_back_select")
async def cb_gf_back_select(call: CallbackQuery) -> None:
    await safe_answer(call)
    await send_screen(
        call,
        "🎁 <b>Покупка подарка</b>\n\n"
        "Выберите подарок:",
        kb_gift_select(1),
    )


@dp.callback_query(F.data.startswith("gf_select:"))
async def cb_gf_select(call: CallbackQuery) -> None:
    key = call.data.split(":", 1)[1]
    gift = get_gift(key)
    if not gift:
        await safe_answer(call, "Подарок не найден", show_alert=True)
        return
    await safe_answer(call)
    u = call.from_user
    await ensure_user(u.id, u.username, u.first_name or "—")
    go = gift_orders.setdefault(u.id, {})
    go["gift_key"] = key
    go["gift_name"] = gift["name"]
    go["gift_price"] = gift["price"]
    go["gift_emoji"] = gift["emoji"]
    recipient = go.get("recipient_display", user_tag(u))
    await send_screen(
        call,
        "🎁 <b>Покупка подарка</b>\n\n"
        f"👤 Получатель: <b>{recipient}</b>\n"
        f"{gift['emoji']} Подарок: <b>{gift['name']}</b>\n"
        f"💰 Цена: <b>{gift['price']} ₴</b>\n\n"
        "Хотите добавить комментарий к подарку?",
        kb_gift_comment(go.get("anonymous", False)),
    )


@dp.callback_query(F.data == "gf_toggle_anon")
async def cb_gf_toggle_anon(call: CallbackQuery) -> None:
    await safe_answer(call)
    u = call.from_user
    go = gift_orders.setdefault(u.id, {})
    go["anonymous"] = not go.get("anonymous", False)
    await send_screen(
        call,
        "🎁 <b>Покупка подарка</b>\n\n"
        f"👤 Получатель: <b>{go.get('recipient_display', user_tag(u))}</b>\n"
        f"{go.get('gift_emoji','🎁')} Подарок: <b>{go.get('gift_name','')}</b>\n"
        f"💰 Цена: <b>{go.get('gift_price', 0)} ₴</b>\n\n"
        "Хотите добавить комментарий к подарку?",
        kb_gift_comment(go.get("anonymous", False)),
    )


@dp.callback_query(F.data == "gf_add_comment")
async def cb_gf_add_comment(call: CallbackQuery, state: FSMContext) -> None:
    await safe_answer(call)
    await state.set_state(BuyGift.waiting_comment)
    await send_screen(
        call,
        "✏️ <b>Введите комментарий к подарку</b>\n\n"
        "Максимум 128 символов.",
        kb_gift_comment_input(),
    )


@dp.message(BuyGift.waiting_comment, F.text)
async def msg_gf_comment(message: Message, state: FSMContext) -> None:
    text = message.text.strip()
    if len(text) > 128:
        await send_screen(message, "❗ Слишком длинный комментарий (макс. 128 символов).")
        return
    u = message.from_user
    go = gift_orders.setdefault(u.id, {})
    go["comment"] = text
    await state.clear()
    await send_screen(
        message,
        "🎁 <b>Покупка подарка</b>\n\n"
        f"💬 Комментарий: <i>{text}</i>\n\n"
        "Когда отправить подарок?",
        kb_gift_time(),
    )


@dp.callback_query(F.data == "gf_skip_comment")
async def cb_gf_skip_comment(call: CallbackQuery, state: FSMContext) -> None:
    await safe_answer(call)
    u = call.from_user
    go = gift_orders.setdefault(u.id, {})
    go["comment"] = None
    await state.clear()
    await send_screen(
        call,
        "🎁 <b>Покупка подарка</b>\n\n"
        "Когда отправить подарок?",
        kb_gift_time(),
    )


@dp.callback_query(F.data == "gf_back_comment")
async def cb_gf_back_comment(call: CallbackQuery, state: FSMContext) -> None:
    await safe_answer(call)
    u = call.from_user
    go = gift_orders.get(u.id, {})
    await send_screen(
        call,
        "🎁 <b>Покупка подарка</b>\n\n"
        f"👤 Получатель: <b>{go.get('recipient_display', user_tag(u))}</b>\n"
        f"{go.get('gift_emoji','🎁')} Подарок: <b>{go.get('gift_name','')}</b>\n"
        f"💰 Цена: <b>{go.get('gift_price', 0)} ₴</b>\n\n"
        "Хотите добавить комментарий к подарку?",
        kb_gift_comment(go.get("anonymous", False)),
    )


@dp.callback_query(F.data == "gf_send_now")
async def cb_gf_send_now(call: CallbackQuery, state: FSMContext) -> None:
    await safe_answer(call)
    u = call.from_user
    go = gift_orders.setdefault(u.id, {})
    go["time"] = "now"
    await state.clear()
    await send_screen(
        call,
        "🎁 <b>Покупка подарка</b>\n\n"
        f"👤 Получатель: <b>{go.get('recipient_display', user_tag(u))}</b>\n"
        f"{go.get('gift_emoji','🎁')} Подарок: <b>{go.get('gift_name','')}</b>\n"
        f"💰 Цена: <b>{go.get('gift_price', 0)} ₴</b>\n\n"
        "Выберите способ оплаты:",
        kb_gift_methods(),
    )


@dp.callback_query(F.data == "gf_send_scheduled")
async def cb_gf_send_scheduled(call: CallbackQuery, state: FSMContext) -> None:
    await safe_answer(call)
    await state.set_state(BuyGift.waiting_time)
    await send_screen(
        call,
        "⏰ <b>Введите время отправки</b>\n\n"
        "Формат: <code>ДД.ММ.ГГГГ ЧЧ:ММ</code>\n"
        "Например: <code>25.12.2025 18:00</code>",
        InlineKeyboardMarkup(inline_keyboard=[[kbe("⬇️ Назад", "gf_back_time")]]),
    )


@dp.message(BuyGift.waiting_time, F.text)
async def msg_gf_time(message: Message, state: FSMContext) -> None:
    text = message.text.strip()
    try:
        dt = datetime.strptime(text, "%d.%m.%Y %H:%M")
    except Exception:
        await send_screen(
            message,
            "❗ Неверный формат. Попробуйте, например: <code>25.12.2025 18:00</code>",
            InlineKeyboardMarkup(inline_keyboard=[[kbe("⬇️ Назад", "gf_back_time")]]),
        )
        return
    u = message.from_user
    go = gift_orders.setdefault(u.id, {})
    go["time"] = dt.strftime("%d.%m.%Y %H:%M")
    await state.clear()
    await send_screen(
        message,
        "🎁 <b>Покупка подарка</b>\n\n"
        f"👤 Получатель: <b>{go.get('recipient_display', user_tag(u))}</b>\n"
        f"{go.get('gift_emoji','🎁')} Подарок: <b>{go.get('gift_name','')}</b>\n"
        f"💰 Цена: <b>{go.get('gift_price', 0)} ₴</b>\n"
        f"⏰ Отправка: <b>{dt.strftime('%d.%m.%Y %H:%M')}</b>\n\n"
        "Выберите способ оплаты:",
        kb_gift_methods(),
    )


@dp.callback_query(F.data == "gf_back_time")
async def cb_gf_back_time(call: CallbackQuery, state: FSMContext) -> None:
    await safe_answer(call)
    await state.clear()
    await send_screen(
        call,
        "🎁 <b>Покупка подарка</b>\n\n"
        "Когда отправить подарок?",
        kb_gift_time(),
    )


@dp.callback_query(F.data.startswith("gf_method:"))
async def cb_gf_method(call: CallbackQuery) -> None:
    u = call.from_user
    method = call.data.split(":", 1)[1]
    go = gift_orders.get(u.id, {})
    if not go.get("gift_key"):
        await safe_answer(call, "Сначала выберите подарок", show_alert=True)
        return
    await safe_answer(call)
    go["method"] = method
    price = go["gift_price"]
    recipient = go.get("recipient_display", user_tag(u))
    if method == "gram":
        requisite = f"<code>{PREM_GRAM_ADDR}</code>"
        pay_str = f"{price_gram(price):.4f} GRAM"
    else:
        requisite = f"<code>{UAH_CARD}</code>"
        pay_str = f"{fmt_uah(price)} UAH"
    await send_screen(
        call,
        "🎁 <b>Покупка подарка</b>\n\n"
        f"👤 Получатель: <b>{recipient}</b>\n"
        f"{go.get('gift_emoji','🎁')} Подарок: <b>{go.get('gift_name','')}</b>\n"
        f"💰 Цена: <b>{fmt_uah(price)} ₴</b>\n"
        + (f"💬 Комментарий: <i>{go.get('comment')}</i>\n" if go.get("comment") else "")
        + (f"⏰ Отправка: <b>{go.get('time')}</b>\n" if go.get("time") and go["time"] != "now" else "")
        + f"\n1. Реквизиты:\n{requisite}\n\n"
        f"2. Сумма: <b>{pay_str}</b>\n\n"
        "3. Нажмите «Я оплатил» после перевода",
        kb_gift_payment(),
    )


@dp.callback_query(F.data == "gf_back_method")
async def cb_gf_back_method(call: CallbackQuery) -> None:
    await safe_answer(call)
    u = call.from_user
    go = gift_orders.get(u.id, {})
    await send_screen(
        call,
        "🎁 <b>Покупка подарка</b>\n\n"
        f"👤 Получатель: <b>{go.get('recipient_display', user_tag(u))}</b>\n"
        f"{go.get('gift_emoji','🎁')} Подарок: <b>{go.get('gift_name','')}</b>\n"
        f"💰 Цена: <b>{go.get('gift_price', 0)} ₴</b>\n\n"
        "Выберите способ оплаты:",
        kb_gift_methods(),
    )


@dp.callback_query(F.data == "gf_paid")
async def cb_gf_paid(call: CallbackQuery) -> None:
    u = call.from_user
    go = gift_orders.get(u.id)
    if not go or not go.get("gift_key"):
        await safe_answer(call, "Данные заказа потеряны, начните заново", show_alert=True)
        return
    await safe_answer(call)
    await ensure_user(u.id, u.username, u.first_name or "—")
    price = go["gift_price"]
    recipient = go.get("recipient_display", user_tag(u))
    method = go.get("method", "gram")
    method_label = "GRAM" if method == "gram" else "Укр карта"
    await add_gift_purchase(u.id, price)
    comment_line = f"💬 Комментарий: <i>{go['comment']}</i>\n" if go.get("comment") else ""
    time_line = f"⏰ Время: <b>{go['time']}</b>\n" if go.get("time") and go["time"] != "now" else ""
    await notify_owner(
        "🎉 <b>Новая оплата подарка!</b>\n\n"
        f"👤 Покупатель: <b>{u.first_name or '—'}</b>\n"
        f"🔗 Юзернейм: @{u.username if u.username else 'нет'}\n"
        f"🆔 ID: <code>{u.id}</code>\n\n"
        f"📌 Получатель: <b>{recipient}</b>\n"
        f"{go['gift_emoji']} Подарок: <b>{go['gift_name']}</b>\n"
        f"💰 Сумма: <b>{fmt_uah(price)} ₴</b>\n"
        f"💳 Метод: <b>{method_label}</b>\n"
        f"{comment_line}{time_line}"
    )
    gift_orders.pop(u.id, None)
    await send_screen(
        call,
        "✅ <b>Заявка на подарок отправлена!</b>\n\n"
        f"{go['gift_emoji']} {go['gift_name']} → {recipient}\n"
        f"💰 {fmt_uah(price)} ₴\n\n"
        "⏳ После подтверждения оплаты подарок будет отправлен.",
        InlineKeyboardMarkup(inline_keyboard=[[kbe("⬇️ На главную", "menu")]]),
    )


# ────────────────────────  TON  ────────────────────────

@dp.callback_query(F.data == "buy_ton")
async def cb_buy_ton(call: CallbackQuery, state: FSMContext) -> None:
    await safe_answer(call)
    await ensure_user(call.from_user.id, call.from_user.username, call.from_user.first_name or "—")
    await state.clear()
    await state.set_state(BuyTon.waiting_amount)
    await send_screen(
        call,
        "🪙 <b>Покупка TON</b>\n\n"
        f"Курс: <b>{TON_RATE_UAH:.2f} ₴</b> за 1 TON\n\n"
        "🔎 Введите количество TON (например: <code>5</code> или <code>10.5</code>):",
        InlineKeyboardMarkup(inline_keyboard=[[kbe("⬇️ Назад", "menu")]]),
    )


@dp.message(BuyTon.waiting_amount, F.text)
async def msg_ton_amount(message: Message, state: FSMContext) -> None:
    raw = message.text.strip().replace(",", ".")
    try:
        qty = float(raw)
    except ValueError:
        await send_screen(message, "❗ Введите число, например: 5 или 10.5")
        return
    if qty <= 0 or qty > 10000:
        await send_screen(message, "❗ Недопустимое количество TON.")
        return
    await state.update_data(ton_qty=qty)
    await state.set_state(BuyTon.waiting_wallet)
    total_uah = round(qty * TON_RATE_UAH, 2)
    await send_screen(
        message,
        "🪙 <b>Покупка TON</b>\n\n"
        f"💎 Количество: <b>{qty:g} TON</b>\n"
        f"💰 Стоимость: <b>{fmt_uah(total_uah)} ₴</b>\n\n"
        "🔎 Введите адрес вашего TON-кошелька:\n— Пример: <code>UQ...</code>",
        InlineKeyboardMarkup(inline_keyboard=[[kbe("⬇️ Назад", "menu")]]),
    )


@dp.message(BuyTon.waiting_wallet, F.text)
async def msg_ton_wallet(message: Message, state: FSMContext) -> None:
    wallet = message.text.strip()
    if len(wallet) < 20:
        await send_screen(
            message,
            "❗ Слишком короткий адрес. Попробуйте ещё раз.",
            InlineKeyboardMarkup(inline_keyboard=[[kbe("⬇️ Назад", "menu")]]),
        )
        return
    data = await state.get_data()
    qty = data.get("ton_qty", 0)
    await state.clear()
    u = message.from_user
    await ensure_user(u.id, u.username, u.first_name or "—")
    total_uah = round(qty * TON_RATE_UAH, 2)
    masked_wallet = wallet[:10] + "..." + wallet[-6:] if len(wallet) > 20 else wallet
    await send_screen(
        message,
        "🪙 <b>Покупка TON</b>\n\n"
        f"💎 Количество: <b>{qty:g} TON</b>\n"
        f"👛 Кошелёк: <code>{masked_wallet}</code>\n"
        f"💰 Сумма: <b>{fmt_uah(total_uah)} ₴</b>\n\n"
        f"1. Реквизиты для оплаты:\n<code>{TONKEEPER_ADDR}</code>\n\n"
        "2. Переведите сумму\n\n"
        "3. Нажмите «Я оплатил» после перевода",
        kb_ton_payment(),
    )
    orders[u.id] = {
        "kind": "ton",
        "qty": qty,
        "wallet": wallet,
        "total": total_uah,
    }


@dp.callback_query(F.data == "ton_paid")
async def cb_ton_paid(call: CallbackQuery) -> None:
    u = call.from_user
    o = orders.get(u.id, {})
    if o.get("kind") != "ton":
        await safe_answer(call, "Данные заказа потеряны, начните заново", show_alert=True)
        return
    await safe_answer(call)
    await ensure_user(u.id, u.username, u.first_name or "—")
    qty = o["qty"]
    wallet = o["wallet"]
    total_uah = o["total"]
    await add_ton_purchase(u.id, qty, total_uah)
    await notify_owner(
        "🎉 <b>Новая оплата TON!</b>\n\n"
        f"👤 Покупатель: <b>{u.first_name or '—'}</b>\n"
        f"🔗 Юзернейм: @{u.username if u.username else 'нет'}\n"
        f"🆔 ID: <code>{u.id}</code>\n\n"
        f"💎 Количество: <b>{qty:g} TON</b>\n"
        f"👛 Кошелёк: <code>{wallet}</code>\n"
        f"💰 Сумма: <b>{fmt_uah(total_uah)} ₴</b>\n"
        f"💳 Метод: <b>Tonkeeper</b>"
    )
    orders.pop(u.id, None)
    await send_screen(
        call,
        "✅ <b>Заявка на TON отправлена!</b>\n\n"
        f"💎 {qty:g} TON → <code>{wallet[:14]}...</code>\n"
        f"💰 {fmt_uah(total_uah)} ₴\n\n"
        "⏳ После подтверждения оплаты TON будут отправлены на ваш кошелёк.",
        InlineKeyboardMarkup(inline_keyboard=[[kbe("⬇️ На главную", "menu")]]),
    )


# ────────────────────────  NFT  ────────────────────────

@dp.callback_query(F.data.startswith("nft_page:"))
async def cb_nft_page(call: CallbackQuery) -> None:
    await safe_answer(call)
    page = int(call.data.split(":", 1)[1])
    if page not in NFT_PAGES:
        page = 1
    await send_screen(
        call,
        "🖼 <b>NFT-подарки</b>\n\n"
        "Выберите подарок:",
        kb_nft_page(page),
    )


@dp.callback_query(F.data.startswith("nft_open:"))
async def cb_nft_open(call: CallbackQuery) -> None:
    _, page_s, key = call.data.split(":", 2)
    page = int(page_s)
    nft = get_nft(page, key)
    if not nft:
        await safe_answer(call, "NFT не найден", show_alert=True)
        return
    await safe_answer(call)
    await ensure_user(call.from_user.id, call.from_user.username, call.from_user.first_name or "—")
    await send_screen(
        call,
        "🖼 <b>NFT-подарок</b>\n\n"
        f"{nft['emoji']} <b>{nft['name']}</b>\n"
        f"💰 Цена: <b>{nft['price']} ₴</b>\n\n"
        "Оформить подарок?",
        kb_nft_open(page, key),
    )


@dp.callback_query(F.data.startswith("nft_buy:"))
async def cb_nft_buy(call: CallbackQuery) -> None:
    _, page_s, key = call.data.split(":", 2)
    page = int(page_s)
    nft = get_nft(page, key)
    if not nft:
        await safe_answer(call, "NFT не найден", show_alert=True)
        return
    await safe_answer(call)
    await send_screen(
        call,
        "🖼 <b>NFT-подарок</b>\n\n"
        f"{nft['emoji']} <b>{nft['name']}</b>\n"
        f"💰 Цена: <b>{nft['price']} ₴</b>\n\n"
        "Кому оформить подарок?",
        kb_nft_recipient(page, key),
    )


@dp.callback_query(F.data.startswith("nft_self:"))
async def cb_nft_self(call: CallbackQuery) -> None:
    _, page_s, key = call.data.split(":", 2)
    page = int(page_s)
    nft = get_nft(page, key)
    if not nft:
        await safe_answer(call, "NFT не найден", show_alert=True)
        return
    await safe_answer(call)
    await send_screen(
        call,
        "🖼 <b>NFT-подарок</b>\n\n"
        f"{nft['emoji']} <b>{nft['name']}</b>\n"
        f"💰 Цена: <b>{nft['price']} ₴</b>\n\n"
        "Выберите способ оплаты:",
        kb_nft_method(page, key, "self"),
    )


@dp.callback_query(F.data.startswith("nft_gift:"))
async def cb_nft_gift(call: CallbackQuery, state: FSMContext) -> None:
    await safe_answer(call)
    await ensure_user(call.from_user.id, call.from_user.username, call.from_user.first_name or "—")
    _, page_s, key = call.data.split(":", 2)
    page = int(page_s)
    nft = get_nft(page, key)
    if not nft:
        await state.clear()
        await safe_answer(call, "NFT не найден", show_alert=True)
        return
    await state.update_data(nft_page=page, nft_key=key)
    await state.set_state(BuyNFT.waiting_username)
    await send_screen(
        call,
        "🖼 <b>NFT-подарок</b>\n\n"
        f"{nft['emoji']} <b>{nft['name']}</b>\n"
        f"💰 Цена: <b>{nft['price']} ₴</b>\n\n"
        "🔎 Введите юзернейм получателя:\n— Пример: @gllok17",
        InlineKeyboardMarkup(inline_keyboard=[[kbe("⬇️ Назад", f"nft_open:{page}:{key}")]]),
    )


@dp.message(BuyNFT.waiting_username, F.text)
async def msg_nft_username(message: Message, state: FSMContext) -> None:
    raw = message.text.strip().lstrip("@").strip()
    if (not raw or not raw.replace("_", "").isalnum() or len(raw) < 3 or len(raw) > 32):
        await send_screen(
            message,
            "❗ Некорректный юзернейм. Попробуйте ещё раз, например: @gllok17",
            InlineKeyboardMarkup(inline_keyboard=[[kbe("⬇️ Назад", "menu")]]),
        )
        return
    data = await state.get_data()
    page = data.get("nft_page", 1)
    key = data.get("nft_key", "")
    nft = get_nft(page, key)
    if not nft:
        await state.clear()
        await send_screen(message, "❌ Подарок не найден.", kb_back())
        return
    await state.clear()
    await send_screen(
        message,
        "🖼 <b>NFT-подарок</b>\n\n"
        f"{nft['emoji']} <b>{nft['name']}</b>\n"
        f"👤 Получатель: <b>@{raw}</b>\n"
        f"💰 Цена: <b>{nft['price']} ₴</b>\n\n"
        "Выберите способ оплаты:",
        kb_nft_method(page, key, f"@{raw}"),
    )


@dp.callback_query(F.data.startswith("nft_method:"))
async def cb_nft_method(call: CallbackQuery) -> None:
    parts = call.data.split(":")
    if len(parts) < 5:
        await safe_answer(call, "Некорректные данные", show_alert=True)
        return
    _, page_s, key, recipient, method = parts[0], parts[1], parts[2], parts[3], parts[4]
    page = int(page_s)
    nft = get_nft(page, key)
    if not nft:
        await safe_answer(call, "NFT не найден", show_alert=True)
        return
    await safe_answer(call)
    price = nft["price"]
    if method == "gram":
        requisite = f"<code>{PREM_GRAM_ADDR}</code>"
        pay_str = f"{price_gram(price):.4f} GRAM"
    else:
        requisite = f"<code>{UAH_CARD}</code>"
        pay_str = f"{fmt_uah(price)} UAH"
    await send_screen(
        call,
        "🖼 <b>NFT-подарок</b>\n\n"
        f"{nft['emoji']} <b>{nft['name']}</b>\n"
        f"👤 Получатель: <b>{recipient}</b>\n"
        f"💰 Цена: <b>{fmt_uah(price)} ₴</b>\n\n"
        f"1. Реквизиты для оплаты:\n{requisite}\n\n"
        f"2. Переведите сумму: <b>{pay_str}</b>\n\n"
        "3. Нажмите «Я оплатил» после перевода",
        kb_nft_payment(page, key, recipient, method),
    )


@dp.callback_query(F.data.startswith("nft_paid:"))
async def cb_nft_paid(call: CallbackQuery) -> None:
    parts = call.data.split(":")
    if len(parts) < 5:
        await safe_answer(call, "Некорректные данные", show_alert=True)
        return
    _, page_s, key, recipient, method = parts[0], parts[1], parts[2], parts[3], parts[4]
    page = int(page_s)
    nft = get_nft(page, key)
    if not nft:
        await safe_answer(call, "NFT не найден", show_alert=True)
        return
    await safe_answer(call)
    u = call.from_user
    await ensure_user(u.id, u.username, u.first_name or "—")
    price = nft["price"]
    method_label = "GRAM" if method == "gram" else "Укр карта"
    await add_nft_purchase(u.id, price)
    await notify_owner(
        "🎉 <b>Новая оплата NFT!</b>\n\n"
        f"👤 Покупатель: <b>{u.first_name or '—'}</b>\n"
        f"🔗 Юзернейм: @{u.username if u.username else 'нет'}\n"
        f"🆔 ID: <code>{u.id}</code>\n\n"
        f"📌 Получатель: <b>{recipient}</b>\n"
        f"{nft['emoji']} NFT: <b>{nft['name']}</b>\n"
        f"💰 Сумма: <b>{fmt_uah(price)} ₴</b>\n"
        f"💳 Метод: <b>{method_label}</b>"
    )
    await send_screen(
        call,
        "✅ <b>Заявка на NFT-подарок отправлена!</b>\n\n"
        f"{nft['emoji']} {nft['name']} → {recipient}\n"
        f"💰 {fmt_uah(price)} ₴\n\n"
        "⏳ После подтверждения оплаты подарок будет отправлен.",
        InlineKeyboardMarkup(inline_keyboard=[[kbe("⬇️ На главную", "menu")]]),
    )


# ────────────────────────  ПРОФИЛЬ  ────────────────────────

@dp.callback_query(F.data == "profile")
async def cb_profile(call: CallbackQuery) -> None:
    await safe_answer(call)
    u = call.from_user
    await ensure_user(u.id, u.username, u.first_name or "—")
    row = await get_user(u.id)
    if not row:
        await send_screen(call, "❌ Профиль не найден.", kb_back())
        return
    (
        _uid, _uname, _fname, registered,
        _balance, ref_balance, ref_total_income,
        total_stars, total_stars_rub,
        total_premium_months, total_premium_rub,
        total_deposit, ref_id,
    ) = row
    refs_count = await get_referrals_count(u.id)
    text = (
        "😎 <b>Профиль</b>\n\n"
        f"👤 <b>Имя:</b> {u.first_name or '—'}\n"
        f"🔗 <b>Юзернейм:</b> @{u.username if u.username else 'нет'}\n"
        f"🆔 <b>ID:</b> <code>{u.id}</code>\n"
        f"📅 <b>Регистрация:</b> {fmt_date(registered)}\n\n"
        "📊 <b>Статистика покупок:</b>\n"
        f"⭐ Куплено звёзд: <b>{total_stars}</b> ({fmt_uah(total_stars_rub or 0)} ₴)\n"
        f"👑 Premium месяцев: <b>{total_premium_months}</b> ({fmt_uah(total_premium_rub or 0)} ₴)\n"
        f"💰 Всего пополнений: <b>{fmt_uah(total_deposit or 0)} ₴</b>\n\n"
        "🤝 <b>Реферальная система:</b>\n"
        f"👥 Приглашено: <b>{refs_count}</b>\n"
        f"💸 Реф. баланс: <b>{fmt_uah(ref_balance or 0)} ₴</b>\n"
        f"📈 Всего заработано: <b>{fmt_uah(ref_total_income or 0)} ₴</b>"
    )
    await send_screen(call, text, kb_profile())


# ────────────────────────  РЕФЕРАЛЬНАЯ СИСТЕМА  ────────────────────────

@dp.callback_query(F.data == "ref_system")
async def cb_ref_system(call: CallbackQuery) -> None:
    await safe_answer(call)
    u = call.from_user
    await ensure_user(u.id, u.username, u.first_name or "—")
    row = await get_user(u.id)
    if not row:
        await send_screen(call, "❌ Профиль не найден.", kb_back())
        return
    ref_balance = row[5] or 0
    ref_total_income = row[6] or 0
    refs_count = await get_referrals_count(u.id)
    link = f"https://t.me/{BOT_USERNAME}?start={u.id}"
    text = (
        "🤝 <b>Реферальная система</b>\n\n"
        "Приглашайте друзей и получайте <b>30%</b> от суммы их покупок!\n\n"
        f"🔗 <b>Ваша ссылка:</b>\n<code>{link}</code>\n\n"
        f"👥 <b>Приглашено:</b> {refs_count}\n"
        f"💰 <b>Баланс:</b> {fmt_uah(ref_balance)} ₴\n"
        f"📈 <b>Всего заработано:</b> {fmt_uah(ref_total_income)} ₴"
    )
    await send_screen(call, text, kb_ref_system())


@dp.callback_query(F.data == "ref_withdraw")
async def cb_ref_withdraw(call: CallbackQuery) -> None:
    await safe_answer(call)
    u = call.from_user
    row = await get_user(u.id)
    if not row:
        await send_screen(call, "❌ Профиль не найден.", kb_back())
        return
    ref_balance = row[5] or 0
    if ref_balance < 50:
        await send_screen(
            call,
            "💸 <b>Вывод средств</b>\n\n"
            f"💰 Ваш баланс: <b>{fmt_uah(ref_balance)} ₴</b>\n\n"
            "❗ Минимальная сумма вывода: <b>50 ₴</b>",
            kb_ref_system(),
        )
        return
    await send_screen(
        call,
        "💸 <b>Вывод средств</b>\n\n"
        f"💰 Доступно: <b>{fmt_uah(ref_balance)} ₴</b>\n\n"
        "Выберите способ вывода:",
        kb_ref_withdraw(),
    )


@dp.callback_query(F.data.startswith("rw_method:"))
async def cb_rw_method(call: CallbackQuery, state: FSMContext) -> None:
    await safe_answer(call)
    u = call.from_user
    method = call.data.split(":", 1)[1]
    await ensure_user(u.id, u.username, u.first_name or "—")
    await state.update_data(rw_method=method)
    await state.set_state(Withdraw.waiting_requisites)
    if method == "gram":
        prompt = "Введите адрес GRAM-кошелька:"
    elif method == "stars":
        prompt = "Введите юзернейм получателя звёзд (например @username):"
    else:
        prompt = "Введите реквизиты банковской карты:"
    await send_screen(
        call,
        "💸 <b>Вывод средств</b>\n\n"
        f"{prompt}",
        InlineKeyboardMarkup(inline_keyboard=[[kbe("⬇️ Назад", "ref_withdraw")]]),
    )


@dp.message(Withdraw.waiting_requisites, F.text)
async def msg_withdraw_requisites(message: Message, state: FSMContext) -> None:
    u = message.from_user
    await ensure_user(u.id, u.username, u.first_name or "—")
    req = message.text.strip()
    if len(req) < 4:
        await send_screen(message, "❗ Слишком короткие реквизиты.", kb_ref_system())
        return
    data = await state.get_data()
    method = data.get("rw_method", "gram")
    await state.update_data(rw_req=req)
    await state.clear()
    await state.set_state(Withdraw.waiting_requisites)
    await state.update_data(rw_method=method, rw_req=req)
    row = await get_user(u.id)
    ref_balance = row[5] or 0 if row else 0
    masked = req[:12] + "..." + req[-4:] if len(req) > 18 else req
    await send_screen(
        message,
        "💸 <b>Подтверждение вывода</b>\n\n"
        f"📌 Метод: <b>{method}</b>\n"
        f"🔑 Реквизиты: <code>{masked}</code>\n"
        f"💰 Сумма: <b>{fmt_uah(ref_balance)} ₴</b>\n\n"
        "Подтвердить вывод?",
        kb_ref_withdraw_confirm(method),
    )


@dp.callback_query(F.data.startswith("rw_confirm:"))
async def cb_rw_confirm(call: CallbackQuery, state: FSMContext) -> None:
    u = call.from_user
    data = await state.get_data()
    req = data.get("rw_req")
    method = data.get("rw_method", "gram")
    if not req:
        await safe_answer(call, "Данные потеряны, начните заново", show_alert=True)
        return
    row = await get_user(u.id)
    ref_balance = row[5] or 0 if row else 0
    if ref_balance < 50:
        await safe_answer(call, "Недостаточно средств", show_alert=True)
        return
    await safe_answer(call)
    await state.clear()
    await create_withdrawal(u.id, method, ref_balance, req)
    await deduct_ref_balance(u.id, ref_balance)
    await notify_owner(
        "💸 <b>Новая заявка на вывод!</b>\n\n"
        f"👤 Пользователь: <b>{u.first_name or '—'}</b>\n"
        f"🔗 Юзернейм: @{u.username if u.username else 'нет'}\n"
        f"🆔 ID: <code>{u.id}</code>\n\n"
        f"📌 Метод: <b>{method}</b>\n"
        f"🔑 Реквизиты: <code>{req}</code>\n"
        f"💰 Сумма: <b>{fmt_uah(ref_balance)} ₴</b>"
    )
    await send_screen(
        call,
        "✅ <b>Заявка на вывод отправлена!</b>\n\n"
        f"📌 Метод: {method}\n"
        f"💰 Сумма: {fmt_uah(ref_balance)} ₴\n\n"
        "⏳ Ожидайте обработки в течение 24 часов.",
        kb_ref_system(),
    )


@dp.callback_query(F.data == "ref_list")
async def cb_ref_list(call: CallbackQuery) -> None:
    await safe_answer(call)
    u = call.from_user
    await ensure_user(u.id, u.username, u.first_name or "—")
    ref_list_state.setdefault(u.id, {"sort": "date", "page": 0})
    await show_ref_list(call, u.id)


async def show_ref_list(target, uid: int) -> None:
    st = ref_list_state.setdefault(uid, {"sort": "date", "page": 0})
    refs = await get_referrals(uid, st["sort"], st["page"])
    if not refs:
        if st["page"] == 0:
            text = "👥 <b>Мои рефералы</b>\n\nУ вас пока нет рефералов."
        else:
            st["page"] = 0
            ref_list_state[uid] = st
            refs = await get_referrals(uid, st["sort"], 0)
            if not refs:
                text = "👥 <b>Мои рефералы</b>\n\nУ вас пока нет рефералов."
            else:
                lines = ["👥 <b>Мои рефералы</b>\n"]
                for i, (rid, uname, fname, deposit, reg) in enumerate(refs, 1):
                    name = f"@{uname}" if uname else (fname or f"ID {rid}")
                    lines.append(f"{i}. {name} — {fmt_uah(deposit or 0)} ₴")
                lines.append(f"\n📄 Страница {st['page'] + 1}")
                text = "\n".join(lines)
    else:
        lines = ["👥 <b>Мои рефералы</b>\n"]
        for i, (rid, uname, fname, deposit, reg) in enumerate(refs, 1):
            name = f"@{uname}" if uname else (fname or f"ID {rid}")
            lines.append(f"{i}. {name} — {fmt_uah(deposit or 0)} ₴")
        lines.append(f"\n📄 Страница {st['page'] + 1}")
        text = "\n".join(lines)
    await send_screen(target, text, kb_ref_list(st["sort"]))


@dp.callback_query(F.data == "ref_list_sort")
async def cb_ref_list_sort(call: CallbackQuery) -> None:
    await safe_answer(call)
    u = call.from_user
    st = ref_list_state.setdefault(u.id, {"sort": "date", "page": 0})
    st["sort"] = "sum" if st["sort"] == "date" else "date"
    st["page"] = 0
    ref_list_state[u.id] = st
    await show_ref_list(call, u.id)


@dp.callback_query(F.data == "ref_list_next")
async def cb_ref_list_next(call: CallbackQuery) -> None:
    await safe_answer(call)
    u = call.from_user
    st = ref_list_state.setdefault(u.id, {"sort": "date", "page": 0})
    st["page"] += 1
    await show_ref_list(call, u.id)


# ────────────────────────  ЧЕКИ  ────────────────────────

@dp.callback_query(F.data == "checks")
async def cb_checks(call: CallbackQuery) -> None:
    await safe_answer(call)
    u = call.from_user
    await ensure_user(u.id, u.username, u.first_name or "—")
    rows, total = await get_purchases(u.id, 0, 5)
    if total == 0:
        await send_screen(
            call,
            "🧾 <b>Чеки</b>\n\nУ вас пока нет покупок.",
            kb_checks_empty(),
        )
        return
    total_pages = (total + 4) // 5
    lines = ["🧾 <b>Ваши чеки</b>\n"]
    for i, (pid, kind, amount, rub, created) in enumerate(rows, 1):
        if kind == "stars":
            desc = f"⭐ {int(amount)} звёзд"
        elif kind == "premium":
            desc = f"👑 Premium {int(amount)} мес."
        elif kind == "gift":
            desc = "🎁 Подарок"
        elif kind == "nft":
            desc = "🖼 NFT-подарок"
        elif kind == "ton":
            desc = f"🪙 {amount:g} TON"
        else:
            desc = kind
        lines.append(f"{i}. {desc} — {fmt_uah(rub or 0)} ₴\n   📅 {fmt_date(created)}")
    await send_screen(call, "\n".join(lines), kb_checks(0, total_pages))


@dp.callback_query(F.data.startswith("checks_page:"))
async def cb_checks_page(call: CallbackQuery) -> None:
    await safe_answer(call)
    u = call.from_user
    page = int(call.data.split(":", 1)[1])
    rows, total = await get_purchases(u.id, page, 5)
    if total == 0:
        await send_screen(call, "🧾 <b>Чеки</b>\n\nУ вас пока нет покупок.", kb_checks_empty())
        return
    total_pages = (total + 4) // 5
    lines = ["🧾 <b>Ваши чеки</b>\n"]
    start = page * 5
    for i, (pid, kind, amount, rub, created) in enumerate(rows, start + 1):
        if kind == "stars":
            desc = f"⭐ {int(amount)} звёзд"
        elif kind == "premium":
            desc = f"👑 Premium {int(amount)} мес."
        elif kind == "gift":
            desc = "🎁 Подарок"
        elif kind == "nft":
            desc = "🖼 NFT-подарок"
        elif kind == "ton":
            desc = f"🪙 {amount:g} TON"
        else:
            desc = kind
        lines.append(f"{i}. {desc} — {fmt_uah(rub or 0)} ₴\n   📅 {fmt_date(created)}")
    await send_screen(call, "\n".join(lines), kb_checks(page, total_pages))


# ────────────────────────  ИНФОРМАЦИЯ  ────────────────────────

@dp.callback_query(F.data == "info")
async def cb_info(call: CallbackQuery) -> None:
    await safe_answer(call)
    await send_screen(
        call,
        "💡 <b>Информация</b>\n\nВыберите раздел:",
        kb_info(),
    )


@dp.callback_query(F.data == "info_rules")
async def cb_info_rules(call: CallbackQuery) -> None:
    await safe_answer(call)
    await send_screen(call, RULES_TEXT, kb_info_doc())


@dp.callback_query(F.data == "info_privacy")
async def cb_info_privacy(call: CallbackQuery) -> None:
    await safe_answer(call)
    await send_screen(call, PRIVACY_TEXT, kb_info_doc())


@dp.callback_query(F.data == "info_offer")
async def cb_info_offer(call: CallbackQuery) -> None:
    await safe_answer(call)
    await send_screen(call, OFFER_TEXT, kb_info_doc())


@dp.callback_query(F.data == "info_franchise")
async def cb_info_franchise(call: CallbackQuery) -> None:
    await safe_answer(call)
    await send_screen(call, FRANCHISE_TEXT, kb_info_franchise())


# ────────────────────────  ПЛАТЕЖИ TELEGRAM STARS  ────────────────────────

@dp.pre_checkout_query()
async def process_pre_checkout(pre_checkout_q: PreCheckoutQuery) -> None:
    await bot.answer_pre_checkout_query(pre_checkout_q.id, ok=True)


@dp.message(F.successful_payment)
async def process_successful_payment(message: Message) -> None:
    payload = message.successful_payment.invoice_payload
    u = message.from_user
    await ensure_user(u.id, u.username, u.first_name or "—")
    if payload.startswith("sell:"):
        sell = pending_sells.pop(u.id, None)
        if not sell:
            await message.answer("⚠️ Данные заказа потеряны. Обратитесь в поддержку.")
            return
        amount = sell["amount"]
        method = sell["method"]
        req = sell["req"]
        method_label = "GRAM" if method == "gram" else "карта"
        await notify_owner(
            "🎉 <b>Оплата счёта на продажу звёзд!</b>\n\n"
            f"👤 Продавец: <b>{u.first_name or '—'}</b>\n"
            f"🔗 Юзернейм: @{u.username if u.username else 'нет'}\n"
            f"🆔 ID: <code>{u.id}</code>\n\n"
            f"⭐ Количество: <b>{amount} Stars</b>\n"
            f"💰 Выплата: <b>{fmt_uah(sell_uah(amount))} ₴</b>\n"
            f"📌 Метод: <b>{method_label}</b>\n"
            f"🔑 Реквизиты: <code>{req}</code>"
        )
        await message.answer(
            "✅ <b>Оплата получена!</b>\n\n"
            f"⭐ {amount} Stars\n"
            f"💰 К выплате: <b>{fmt_uah(sell_uah(amount))} ₴</b>\n\n"
            "⏳ С вами свяжутся для перевода средств в течение 24 часов."
        )
    else:
        await notify_owner(f"ℹ️ Неизвестный payload: {payload}")


# ────────────────────────  ЗАПУСК  ────────────────────────

async def main() -> None:
    await init_db()
    logging.info("Bot started")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())

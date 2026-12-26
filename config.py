import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()
BASE_DIR = Path(__file__).resolve().parent

raw_db = os.getenv("DATABASE_URL") or os.getenv("MYSQL_URL")
if raw_db:
    if raw_db.startswith("postgres://"):
        raw_db = "postgresql+psycopg://" + raw_db[len("postgres://"):]
    elif raw_db.startswith("postgresql://") and "+" not in raw_db.split("://", 1)[0]:
        raw_db = "postgresql+psycopg://" + raw_db[len("postgresql://"):]
    DATABASE_URL = raw_db
else:
    DATABASE_URL = f"sqlite:///{(BASE_DIR / 'annabot.db').as_posix()}"

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN", "").strip()
TELEGRAM_BOT_NAME = os.getenv("TELEGRAM_BOT_NAME", "Anna")

# ── MiniMax (V3.167.1: единственный провайдер её слов) ───────────────────
# Официальный прямой API: свой ключ, свой endpoint, имя модели без слеша.
# Чат-агрегатор (лег «minimax/minimax-m3» через него) выпилен целиком: он мог
# отвечать только 401, потому что тот же ключ лежал в его переменной.
MINIMAX_API_KEY = os.getenv("MINIMAX_API_KEY", "").strip()
# V3.77.9: Arli AI test route for the owner only (/testmode). The key saved by /testmode in the DB wins.
ARLIAI_API_KEY = os.getenv("ARLIAI_API_KEY", "").strip()
ARLIAI_BASE_URL = os.getenv("ARLIAI_BASE_URL", "https://api.arliai.com/v1").strip() or "https://api.arliai.com/v1"
# V3.78.4: GLM-4.6-Derestricted-v5 by default; /testmode model <name> switches it in the DB
ARLIAI_MODEL = os.getenv("ARLIAI_MODEL", "GLM-4.6-Derestricted-v5").strip() or "GLM-4.6-Derestricted-v5"
# V3.113.0 (owner ТЗ): two Qwen3.8 models — Romance and «Без цензуры»; ARLI_DUO=0 returns the single ARLIAI_MODEL
ARLI_MODEL_ROMANCE = os.getenv("ARLI_MODEL_ROMANCE", "Qwen3.8-27B-Dark-Scarlett-v2.0").strip() or "Qwen3.8-27B-Dark-Scarlett-v2.0"
ARLI_MODEL_UNCENSORED = os.getenv("ARLI_MODEL_UNCENSORED", "Qwen3.8-27B-DarkIdol-v1.1").strip() or "Qwen3.8-27B-DarkIdol-v1.1"
ARLI_DUO = os.getenv("ARLI_DUO", "1").strip().lower() not in ("0", "false", "no", "off")
MINIMAX_BASE_URL = os.getenv("MINIMAX_BASE_URL", "https://api.minimax.io/v1").strip().rstrip("/")
MINIMAX_MODEL = os.getenv("MINIMAX_MODEL", "MiniMax-M3").strip()
# V3.63.12: optional separate model for the chat itself (e.g. to try a role-play model); empty = MINIMAX_MODEL.
MINIMAX_DIALOGUE_MODEL = os.getenv("MINIMAX_DIALOGUE_MODEL", "").strip() or MINIMAX_MODEL
# V3.116.16 (owner: «пусть общается минимакс м4»): who writes her live replies. 'arli' = Arli first, MiniMax on
# overflow; 'minimax' = the same compact chat prompt goes straight to MiniMax. /testmode engine beats it from the DB.
DIALOGUE_ENGINE = os.getenv("DIALOGUE_ENGINE", "arli").strip().lower()
# the MiniMax dialogue model picked without a code change ('' = MINIMAX_DIALOGUE_MODEL, which stays the retry model);
# /testmode mm beats it from the DB
MINIMAX_DIALOGUE_PREFERRED = os.getenv("MINIMAX_DIALOGUE_PREFERRED", "").strip()
# V3.116.20 (owner: «одна подписка, одна модель»): DIALOGUE_ENGINE=nanogpt sends EVERY text call (her replies, helpers,
# photo eyes) to NanoGPT. Subscription limits: 16 requests at once, 60 a minute; the subscription costs nothing per call.
NANOGPT_API_KEY = os.getenv("NANOGPT_API_KEY", "").strip()
NANOGPT_BASE_URL = os.getenv("NANOGPT_BASE_URL", "https://api.nano-gpt.com/api/v1").strip()
NANOGPT_MODEL = os.getenv("NANOGPT_MODEL", "deepseek/deepseek-v4.1-flash-1214-uncensored").strip()
NANOGPT_FALLBACK_MODEL = os.getenv("NANOGPT_FALLBACK_MODEL", "qwen/qwen3.8-27b-queen").strip()
# V3.116.61: the «Аниме» tab — each heroine's card is redrawn once as anime on NanoGPT (image-to-image, same key).
ANIME_ART_URL = os.getenv("ANIME_ART_URL", "https://api.nano-gpt.com/v1/images/generations").strip()
# V3.116.63: variant names from services/anime_art.VARIANTS tried in order (empty = the admin's /anime_model
# pick, then wai-illustrious img2img, then qwen-image from the subscription).
ANIME_ART_MODEL = os.getenv("ANIME_ART_MODEL", "").strip()
ANIME_ART_SIZE = os.getenv("ANIME_ART_SIZE", "").strip()
# V3.116.68: once an hour the bot draws anime cards that are still missing (a new heroine, a failed one)
# when NanoGPT's daily quota allows; at most ANIME_BACKFILL_PER_RUN per hour, stops at the first quota/balance error.
ANIME_BACKFILL_ENABLED = os.getenv("ANIME_BACKFILL_ENABLED", "true").strip().lower() not in {"0", "false", "no", "off"}
ANIME_BACKFILL_PER_RUN = max(1, int(os.getenv("ANIME_BACKFILL_PER_RUN", "2") or 2))
# V3.116.71 (owner: «пока скрой от всех аниме»): who sees the «🌸 Аниме» tab and gets her photos drawn as anime —
# "admin" (default: only the admins, to keep checking it), "all" everyone, "off" nobody. The cards keep being drawn.
ANIME_TAB = (os.getenv("ANIME_TAB", "admin").strip().lower() or "admin")
# V3.116.75 (owner: «национальные костюмы пока для меня как для админа»): who sees and buys the national
# costumes — "admin" (default), "all" everyone, "off" nobody. What is already bought stays wearable.
NAT_WARDROBE = (os.getenv("NAT_WARDROBE", "admin").strip().lower() or "admin")
NANOGPT_CONCURRENCY = max(1, int(os.getenv("NANOGPT_CONCURRENCY", "16") or 16))
NANOGPT_RPM = max(1, int(os.getenv("NANOGPT_RPM", "60") or 60))
NANOGPT_TIMEOUT = max(5.0, min(60.0, float(os.getenv("NANOGPT_TIMEOUT", "25") or 25)))
NANOGPT_QUEUE_WAIT = max(0.5, min(60.0, float(os.getenv("NANOGPT_QUEUE_WAIT", "15") or 15)))
# 1 = when NanoGPT fails, the old chain (Arli/MiniMax/Gemini) still answers; 0 (owner: «остальное убери») = no.
NANOGPT_PROD_FALLBACK = os.getenv("NANOGPT_PROD_FALLBACK", "0").strip().lower() in ("1", "true", "yes", "on")
NANOGPT_USD_PER_M_INPUT = float(os.getenv("NANOGPT_USD_PER_M_INPUT", "0") or 0)
NANOGPT_USD_PER_M_OUTPUT = float(os.getenv("NANOGPT_USD_PER_M_OUTPUT", "0") or 0)

# ── SpicyAPI (V3.45: uncensored Seedream для фото «наедине» и «косплей») ──
SPICYAPI_KEY = os.getenv("SPICYAPI_KEY", "").strip()
# V3.46.1: this is the base the photo engine actually calls. It was previously
# hardcoded in private_photo_service (…/api/v1) while this config value (…/v1)
# was dead and pointed at the wrong path — so the endpoint could not be
# overridden from the environment. The real (working) path is now the default
# and remains overridable via SPICYAPI_BASE_URL without a code change.
SPICYAPI_BASE_URL = os.getenv("SPICYAPI_BASE_URL", "https://api.spicyapi.ai/api/v1").strip().rstrip("/")

# V3.65.0: peaches ×100 (owner: «чтобы прям вау было» — a competitor prices a
# photo at 300 and sells 3000-packs; big numbers feel generous and blur the
# ruble price). Every peach amount in this file is in the NEW unit. Env
# overrides keep the OLD unit (the values Railway already holds) and are
# scaled here, so CHAT_PHOTO_PEACH_COST=2 in the env still means 200 🍑.
# Stored balances were multiplied once by services/db.py (_rescale_peaches).
PEACH_SCALE = 100


def _peach_env(name: str, default: int, floor: int = 1) -> int:
    """An old-unit peach amount from the env (or its default) × PEACH_SCALE."""
    return max(floor, int(os.getenv(name, str(default)))) * PEACH_SCALE


def _peaches(name: str, default: int) -> int:
    """A new-unit peach amount (300 means 300 🍑), env override optional.

    V3.165.0: prices that moved with the mode split read NEW env names on
    purpose — Railway still holds the old PRIVATE_PHOTO_PEACH_COST=2 and
    COSPLAY_PHOTO_PEACH_COST=2, and reusing those names would silently put the
    old prices back. An unset name simply means the default."""
    raw = (os.getenv(name) or '').strip()
    amount = int(float(raw)) if raw else int(default)
    return max(PEACH_SCALE, amount)


# ── V3.45: Фото «наедине» и «Косплей» — монетизация через персики ──────────
# Бесплатные лимиты (1 наедине + 1 косплей = 2 всего в день)
PRIVATE_PHOTO_FREE_DAILY = max(0, int(os.getenv("PRIVATE_PHOTO_FREE_DAILY", "1")))
COSPLAY_PHOTO_FREE_DAILY = max(0, int(os.getenv("COSPLAY_PHOTO_FREE_DAILY", "1")))
# Цена после бесплатного лимита (в персиках)
# V3.165.0: owner — одна цена на любой откровенный кадр в обоих режимах:
# 300 🍑 (было 200 у «Наедине» и косплея, 400 у «Раздеть»). Он правил её трижды
# за день (200 → 400 → 300), поэтому все три цены берутся из одной константы.
# Имена env — новые нарочно: на Railway могут лежать старые
# PRIVATE_PHOTO_PEACH_COST=2 / COSPLAY_PHOTO_PEACH_COST=2, и они бы молча
# вернули прежние ценники (так же поступили с CHAT_PHOTO_PRICE_PEACHES).
# V3.167.1: owner — «250 персиков раздеть». Рендер стоит ~$0.04, поэтому 250 🍑
# (25 ₽) всё ещё окупается; цена одна на раздевание, «Наедине», косплей и фетиш.
EXPLICIT_PHOTO_PEACH_COST = _peaches("EXPLICIT_PHOTO_PEACH_COST", 250)
PRIVATE_PHOTO_PEACH_COST = _peaches("PRIVATE_PHOTO_PEACHES_V165", EXPLICIT_PHOTO_PEACH_COST)
# V3.166.2: owner — «30 любых сообщений в сутки на весь аккаунт, оба режима и
# обе платформы; безлимита для бесплатных больше нет». Считается каждый
# принятый ход (текст и голос, Mini App и Telegram), обнуляется в полночь МСК,
# после 30-го — жёсткая стена с покупкой Premium. Premium снимает её совсем.
# 0 = стена выключена у всех (для кухни и экстренного отката лимита).
# Имя env — новое нарочно: EXPLICIT_MSGS_PER_DAY_V165 лежал бы на Railway
# и вернул бы прошлый смысл (только откровенные реплики).
CHAT_MSGS_PER_DAY = max(0, int(os.getenv("CHAT_MSGS_PER_DAY_V166", "30")))
# V3.60.3: a photo asked for in the app chat (owner: «2 персика это фото»).
# V3.123.0: owner — a chat photo past the Premium daily two costs 300 🍑 (was
# 200). New env name on purpose: Railway may still hold the old
# CHAT_PHOTO_PEACH_COST=2, which would silently keep the old price.
CHAT_PHOTO_PEACH_COST = _peach_env("CHAT_PHOTO_PRICE_PEACHES", 3)
# V3.61.5: chat photos free per day (all girls together) before peaches are spent.
# V3.93.0: owner — «они бездарно сливают бюджет… нету према — всего одна фотка,
# с премиумом две в день, остальное за персики». Without Premium: ONE free chat
# photo a day, always a ready-made one (her pool or a photo already rendered of
# her), never a new render, and no peach route; Premium: two rendered, then 🍑.
CHAT_FREE_PHOTOS_PER_DAY = max(0, int(os.getenv("CHAT_FREE_PHOTOS_PER_DAY_FREE", "1")))
# V3.162.0: owner — «приветственное фото не должно сжирать лимит одного
# бесплатного фото в сутки». A picture already in her pool costs us $0, so it no
# longer spends his one free photo of the day; it gets a cap of its own instead,
# and it stays at one, otherwise a free user farms stock frames all day and
# never sees the wall (V3.93.0: без према — всего одна фотка).
CHAT_POOL_PHOTOS_PER_DAY = max(0, int(os.getenv("CHAT_POOL_PHOTOS_PER_DAY", "1")))
# V3.167.4 (владелец 16.11, ответ на ТЗ §4): «лимит 2 фото в сутки» — общий кап
# кадров за $0 на аккаунт, считает обе рельсы разом: кадр из пула в чате и кадр,
# который она сама приложила к своему дню. Рендеры за персики сюда не входят и
# своих правил не видят: покупка и цена кадра остаются как есть.
FREE_FRAMES_PER_DAY = max(0, int(os.getenv("FREE_FRAMES_PER_DAY", "2")))
# V3.166.4 (Блок 1, owner): how many frames one scenario may hold per heroine.
# Under the cap her tap renders a new picture and it is kept for everyone after
# her; at the cap the server draws one of the stored four at random — no
# provider call, no cost, instant. Owner: «на связку character_id + greeting_id
# может храниться максимум 4 фотографии».
STARTER_PHOTOS_PER_SCENARIO = max(1, int(os.getenv("STARTER_PHOTOS_PER_SCENARIO", "4")))
# V3.97.0: free «🔊 Озвучить» listens a day without Premium (then the wall).
SPEAK_FREE_PER_DAY = max(0, int(os.getenv("SPEAK_FREE_PER_DAY", "3")))
SPEAK_PEACH_COST = 20
CHAT_PREMIUM_PHOTOS_PER_DAY = max(0, int(os.getenv("CHAT_PREMIUM_PHOTOS_PER_DAY", "2")))
# V3.81.0: a daily ceiling on what the FREE chat photos may cost (all users
# together). Until it is spent every free photo is rendered for the moment, as
# before; after it, a free photo comes from her ready-made pool (ProactivePhoto,
# $0) until 03:00 MSK. Paid (peaches) and Premium photos are never affected.
# 0 turns the ceiling off.
FREE_PHOTO_DAILY_BUDGET_USD = max(0.0, float(os.getenv("FREE_PHOTO_DAILY_BUDGET_USD", "5")))
FREE_PHOTO_COST_USD = max(0.0, float(os.getenv("FREE_PHOTO_COST_USD", "0.035")))
# V3.61.7: «🔥 Раздеть» under a chat photo — free per day, then peaches.
UNDRESS_FREE_PER_DAY = max(0, int(os.getenv("UNDRESS_FREE_PER_DAY", "1")))
# V3.61.12: «Раздеть» for free — a new user gets UNDRESS_TRIAL_FREE tries once
# in a lifetime; Premium gets a daily allowance that grows with her level.
UNDRESS_TRIAL_FREE = max(0, int(os.getenv("UNDRESS_TRIAL_FREE", "1")))
UNDRESS_PREMIUM_FREE_L1_2 = max(0, int(os.getenv("UNDRESS_PREMIUM_FREE_L1_2", "1")))
UNDRESS_PREMIUM_FREE_L3_6 = max(0, int(os.getenv("UNDRESS_PREMIUM_FREE_L3_6", "2")))
UNDRESS_PREMIUM_FREE_L7_8 = max(0, int(os.getenv("UNDRESS_PREMIUM_FREE_L7_8", "3")))
# V3.138.0: owner — «Раздеть» only ever costs peaches, and cheaper: 250 🍑 ≈ 25 ₽
# (a render is ~$0.04, so it still pays for itself). The env keeps the old unit,
# so UNDRESS_PEACH_COST=2.5 means 250 🍑.
# V3.154.0: owner — «не 250 а 400 персиков» (40 ₽). Env unit unchanged: 4 = 400 🍑.
# V3.165.0: owner — «сделай одну цену 300 для обоих режимов»: раздевание,
# «Наедине», косплей и фото по фетишу стоят одного и того же, одна константа.
# Новое имя env (UNDRESS_PEACH_COST=4 на Railway вернул бы 400 🍑).
UNDRESS_PEACH_COST = _peaches("UNDRESS_PEACHES_V165", EXPLICIT_PHOTO_PEACH_COST)
COSPLAY_PHOTO_PEACH_COST = _peaches("COSPLAY_PHOTO_PEACHES_V165", EXPLICIT_PHOTO_PEACH_COST)
# V3.167.1: owner — «на одно фото можно заработать». Один «Раздеть» в сутки он
# вправе оплатить заработанными персиками (задания, серия, канал): так он пробует
# разблокировку кадра без кошелька. Ровно один в сутки — колонка users.
# bonus_photo_at хранит последний такой кадр. Флаг false возвращает прежнее
# «только купленные персики». Всё остальное (Наедине, фетиш, серия, видео)
# по-прежнему только с купленными: плодить бесплатные рендеры владелец запретил.
BONUS_PHOTO_ENABLED = os.getenv("BONUS_PHOTO_ENABLED", "true").strip().lower() in ("1", "true", "yes", "on")
# V3.167.3: ТЗ Фогеля §3 «вернуть первый ход» (владелец 16.11: всё это идёт
# в Mini App, в бот — только записка «вам написали»). false = открывашка гаснет
# и чат при первом открытии остаётся пустым, как до V3.165.0.
AUTO_OPENING_ENABLED = os.getenv("AUTO_OPENING_ENABLED", "true").strip().lower() not in ("0", "false", "no", "off")
# Молчание после её первой строки, через которое она пишет сама ещё раз, и
# сколько таких строк на одно открытие диалога. Кадр не рисуется, персики не
# списываются: это текст и те же чипы под ним.
OPENING_NUDGE_SECONDS = max(15, int(os.getenv("OPENING_NUDGE_SECONDS", "90")))
OPENING_NUDGE_MAX = max(0, min(3, int(os.getenv("OPENING_NUDGE_MAX", "2"))))
# V3.152.0: owner ТЗ (Фогель, Модуль 1) — «Стертый черновик». Sometimes she
# writes something bolder than she dares to send, deletes it and answers
# shortly; reading what she erased costs peaches. Pure text, no render, so the
# price is a curiosity price: 50 🍑 ≈ 5 ₽ (env keeps the old unit: 0.5).
DRAFT_PEACH_COST = max(1, int(float(os.getenv("DRAFT_PRICE_PEACHES", "0.1")) * PEACH_SCALE))
# How often the erased draft appears, from which level of closeness, and how
# many times a day per pair — the plate must stay an event, not wallpaper.
DRAFT_TRIGGER_PCT = max(0, min(60, int(os.getenv("DRAFT_TRIGGER_PCT", "18"))))
DRAFT_MIN_LEVEL = max(1, min(10, int(os.getenv("DRAFT_MIN_LEVEL", "2"))))
DRAFT_MAX_PER_DAY = max(0, min(10, int(os.getenv("DRAFT_MAX_PER_DAY", "4"))))
# V3.153.0: owner ТЗ (Фогель, Модуль 4) — «🎁 Подарки». Four cheap gifts whose
# whole point is that they stay visible: the last one she was given rides into
# every later photo prompt until the next gift replaces it. Env keeps the old
# peach unit (GIFT_LACE_PEACHES=1.5 means 150 🍑).
GIFT_LACE_PEACHES = max(1, int(float(os.getenv("GIFT_LACE_PEACHES", "1.5")) * PEACH_SCALE))
GIFT_LATEX_PEACHES = max(1, int(float(os.getenv("GIFT_LATEX_PEACHES", "2.5")) * PEACH_SCALE))
GIFT_COLLAR_PEACHES = max(1, int(float(os.getenv("GIFT_COLLAR_PEACHES", "4")) * PEACH_SCALE))
GIFT_WINE_PEACHES = max(1, int(float(os.getenv("GIFT_WINE_PEACHES", "1")) * PEACH_SCALE))
# The ТЗ pays «+20/+35/+60 очков к прогрессу уровня» for these gifts. Our levels
# run on five axes 0..100 and level 5+ is exactly what opens explicit content,
# so raw +20 for 150 🍑 would let a player buy a level outright. The scale turns
# the ТЗ numbers into a nudge: 20 → +1.0 relationship, 60 → +3.0.
GIFT_POINTS_SCALE = max(0.0, float(os.getenv("GIFT_POINTS_SCALE", "0.05")))
# How many of her replies the wine «снимает стеснение» and the БДСМ-сет держит
# ползунок связи на «Страсть»; below GIFT_WINE_MIN_LEVEL even the wine stays shy.
GIFT_WINE_TURNS = max(0, min(50, int(os.getenv("GIFT_WINE_TURNS", "10"))))
GIFT_WINE_MIN_LEVEL = max(1, min(10, int(os.getenv("GIFT_WINE_MIN_LEVEL", "3"))))
GIFT_PASSION_TURNS = max(0, min(50, int(os.getenv("GIFT_PASSION_TURNS", "10"))))
# Фогель: photo «автоматически при покупке дорогого подарка». A render is
# ~$0.04 ≈ 250 🍑, so only a gift at or above this price ships with its own
# picture; cheaper ones show up on the next photo he asks for. Set it to 150 to
# give every gift a photo.
GIFT_AUTO_PHOTO_MIN_PEACHES = max(0, int(os.getenv("GIFT_AUTO_PHOTO_MIN_PEACHES", "400")))
# V3.154.0: owner ТЗ (Фогель, Модуль 2) — «Перебивки» (QTE). Посреди живого
# диалога иногда случается внешнее событие (вернулся муж, видеозвонок, идёт
# отец), и у него есть секунды, чтобы выбрать, что делать. Это чистый
# адреналин, поэтому редкое: раз в INTERRUPT_EVERY_MIN..MAX его сообщений и не
# чаще INTERRUPT_MAX_PER_DAY раз в сутки на пару. Третий вариант ответа —
# смелый: он для Premium или за персики — в ТЗ это ровно 30 🍑 (env в старых
# единицах: 0.3 = 30 🍑).
INTERRUPTS_ENABLED = os.getenv("INTERRUPTS_ENABLED", "true").strip().lower() in {"1", "true", "yes", "on"}
INTERRUPT_EVERY_MIN = max(2, int(os.getenv("INTERRUPT_EVERY_MIN", "10")))
INTERRUPT_EVERY_MAX = max(INTERRUPT_EVERY_MIN, int(os.getenv("INTERRUPT_EVERY_MAX", "15")))
# V3.167.0 (owner): two a day — the перебивка is the cheapest adrenaline in the
# product and it only exists inside a dialog he is already in.
INTERRUPT_MAX_PER_DAY = max(0, min(5, int(os.getenv("INTERRUPT_MAX_PER_DAY", "2"))))
# Was «до третьего уровня секрет ещё нет». The 16.11 dump says the opposite:
# most men never reach level 3, so the rail was tuned for a reader who does not
# exist. The wait of INTERRUPT_EVERY_MIN (10) messages still keeps it off his
# first lines.
INTERRUPT_MIN_LEVEL = max(1, min(10, int(os.getenv("INTERRUPT_MIN_LEVEL", "2"))))
INTERRUPT_PEACH_COST = max(0, int(float(os.getenv("INTERRUPT_PEACH_COST", "0.3")) * PEACH_SCALE))
# V3.155.0: owner ТЗ (Фогель, Модуль 3) — «Эмоциональные якоря». Каждые
# ANCHOR_EVERY_MESSAGES его сообщений фоновый промпт выжимает из диалога ОДИН
# яркий общий момент и кладёт его в user_character_anchors; на пару хранится не
# больше ANCHOR_MAX последних. В системный промпт блок вставляется всегда,
# а вслух она вспоминает якорь раз в ANCHOR_ECHO_MIN..MAX реплик — иначе это
# выглядит как зачитывание базы, а не как живой человек, которого что-то цепануло.
ANCHORS_ENABLED = os.getenv("ANCHORS_ENABLED", "true").strip().lower() in {"1", "true", "yes", "on"}
ANCHOR_EVERY_MESSAGES = max(5, int(os.getenv("ANCHOR_EVERY_MESSAGES", "15")))
ANCHOR_MAX = max(1, min(10, int(os.getenv("ANCHOR_MAX", "5"))))
ANCHOR_ECHO_MIN = max(2, int(os.getenv("ANCHOR_ECHO_MIN", "4")))
ANCHOR_ECHO_MAX = max(ANCHOR_ECHO_MIN, int(os.getenv("ANCHOR_ECHO_MAX", "5")))
ANCHOR_WINDOW_MESSAGES = max(10, int(os.getenv("ANCHOR_WINDOW_MESSAGES", "30")))
# Hot Pass — безлимитная подписка на фото «наедине» и «косплей»
HOT_PASS_DAY_PEACHES = _peach_env("HOT_PASS_DAY_PEACHES", 5)
HOT_PASS_WEEK_PEACHES = _peach_env("HOT_PASS_WEEK_PEACHES", 25)
HOT_PASS_MONTH_PEACHES = _peach_env("HOT_PASS_MONTH_PEACHES", 80)
HOT_PASS_FREE_DAILY = max(0, int(os.getenv("HOT_PASS_FREE_DAILY", "2")))
# V3.165.0 (#104): the pass is sold as a bundle of explicit frames, not as a
# daily quota — 3 за сутки, 24 за неделю, 100 за месяц. The owner's numbers, so
# each one is env-overridable under its own new name.
HOT_PASS_DAY_FRAMES = max(1, int(os.getenv("HOT_PASS_DAY_FRAMES_V165", "3")))
HOT_PASS_WEEK_FRAMES = max(1, int(os.getenv("HOT_PASS_WEEK_FRAMES_V165", "24")))
HOT_PASS_MONTH_FRAMES = max(1, int(os.getenv("HOT_PASS_MONTH_FRAMES_V165", "100")))
# V3.165.0 (#104): one table for the pass — the bot's keyboard, the app's shop
# card and /webapp/api/me all read these three rows, so a price never drifts
# between the two surfaces.
HOT_PASS_PRODUCTS = {
    "day": {"peaches": HOT_PASS_DAY_PEACHES, "days": 1, "frames": HOT_PASS_DAY_FRAMES},
    "week": {"peaches": HOT_PASS_WEEK_PEACHES, "days": 7, "frames": HOT_PASS_WEEK_FRAMES},
    "month": {"peaches": HOT_PASS_MONTH_PEACHES, "days": 30, "frames": HOT_PASS_MONTH_FRAMES},
}
# Видео за персики — ЕДИНАЯ цена видео-продукта на персиковом рельсе:
# студия Mini App (webapp_service.WEBAPP_VIDEO_COST_CREDITS читает её).
# V3.55.5: 5 -> 20 🍑 — клип сжигает картинковый рендер + видео-движок.
# Звёздный/токеновый рельсы бота (VIDEO_COST_STARS/VIDEO_TOKEN_COST) — свои.
VIDEO_PEACH_COST = _peach_env("VIDEO_PEACH_COST", 20)
# V3.71.0: owner — «кошки (кружки) сделать платными»: a circle burns ~$0.2–0.3
# of SpicyAPI per render, so every circle is paid in peaches for everyone.
# V3.72.9: owner — «Записать кружочек» 400 🍑 (было 700). New env name on purpose: Railway may still hold CIRCLE_PEACH_COST=7.
CIRCLE_PEACH_COST = _peaches("CIRCLE_PEACHES_V3729", 400)
# V3.73.0: «🤫 тайное видео» (hot circle) — Seedance 2.5 Spicy, 5 s 480p,
# silent (owner: lip-sync looks crooked), ~$1.08 a render. Wan 2.6 was dropped
# after the owner's live test (face drift, plastic body).
# V3.165.0: owner — «цену кружка не 4000, сделай 2000». Рендер 1,08 $ ≈ 97 ₽
# по курсу 90 ₽/$, 2000 🍑 = 198 ₽ → плюс ≈ 101 ₽ с доставленного клипа.
# Новое имя env: HOT_CIRCLE_PEACH_COST=40 на Railway вернул бы 4000 🍑.
# V3.72.9: owner — «Тайное видео» 500 🍑 (было 2000); new env name again so an old value cannot bring 2000 back.
HOT_CIRCLE_PEACH_COST = _peaches("HOT_CIRCLE_PEACHES_V3729", 500)
HOT_CIRCLE_ENABLED = os.getenv("HOT_CIRCLE_ENABLED", "1").strip().lower() not in ("0", "false", "no", "off")
SPICYAPI_HOT_CIRCLE_MODEL = os.getenv("SPICYAPI_HOT_CIRCLE_MODEL", "bytedance/seedance-2.5-spicy/image-to-video").strip()
SPICYAPI_HOT_CIRCLE_RESOLUTION = os.getenv("SPICYAPI_HOT_CIRCLE_RESOLUTION", "480p").strip()
SPICYAPI_HOT_CIRCLE_SECONDS = max(4, min(10, int(os.getenv("SPICYAPI_HOT_CIRCLE_SECONDS", "5"))))
SPICYAPI_HOT_CIRCLE_COST_PER_SECOND_USD = float(os.getenv("SPICYAPI_HOT_CIRCLE_COST_PER_SECOND_USD", "0.216"))
SPICYAPI_HOT_CIRCLE_COST_USD = SPICYAPI_HOT_CIRCLE_COST_PER_SECOND_USD * SPICYAPI_HOT_CIRCLE_SECONDS
# Her voice for the hot circle: Grok TTS («eve» / «ara» — the owner liked both).
SPICYAPI_TTS_MODEL = os.getenv("SPICYAPI_TTS_MODEL", "xai/grok-tts/text-to-speech").strip()
SPICYAPI_TTS_VOICE = os.getenv("SPICYAPI_TTS_VOICE", "eve").strip()
SPICYAPI_TTS_COST_PER_1K_USD = float(os.getenv("SPICYAPI_TTS_COST_PER_1K_USD", "0.018"))
# V3.74.0: owner — «голос в обычных ответах на Грок». Grok TTS is the first
# voice for every reply (~$0.004 each); free Gemini TTS stays the fallback.
SPICY_TTS_ENABLED = os.getenv("SPICY_TTS_ENABLED", "1").strip().lower() not in ("0", "false", "no", "off")
# V3.106.0: owner — «гемини огонь». Gemini 3.8 Flash TTS through SpicyAPI is now
# the first voice (each girl keeps her own Gemini voice + manner); Grok is the
# fallback. ~$0.00032 per second of audio (~$0.003 for a 10 s note).
SPICY_GEMINI_TTS_ENABLED = os.getenv("SPICY_GEMINI_TTS_ENABLED", "1").strip().lower() not in ("0", "false", "no", "off")
SPICY_GEMINI_TTS_MODEL = os.getenv("SPICY_GEMINI_TTS_MODEL", "google/gemini-3.8-flash-tts/text-to-speech").strip()
SPICY_GEMINI_TTS_COST_PER_SEC_USD = float(os.getenv("SPICY_GEMINI_TTS_COST_PER_SEC_USD", "0.00032"))
# V3.75.0: scenario cards (services/scenario_cards.py) — the Come Closer push:
# a cover, a role-play setup and one button into the scene. Covers are rendered
# once per scene — a Seedream photo (≈ $0.035) by default, optionally animated
# (Seedance 2.5 Spicy, 4 s, 480p, silent ≈ $0.86) — and reused via file_id.
SCENARIO_CARDS_ENABLED = os.getenv("SCENARIO_CARDS_ENABLED", "1").strip().lower() not in ("0", "false", "no", "off")
SCENARIO_TAP_PEACHES = _peach_env("SCENARIO_TAP_PEACHES", 1)
SCENARIO_INTERVAL_HOURS = max(6, int(os.getenv("SCENARIO_INTERVAL_HOURS", "22")))
SCENARIO_MIN_SILENT_HOURS = max(1, int(os.getenv("SCENARIO_MIN_SILENT_HOURS", "3")))
SCENARIO_ACTIVE_DAYS = max(1, int(os.getenv("SCENARIO_ACTIVE_DAYS", "14")))
SCENARIO_LOCAL_START_HOUR = int(os.getenv("SCENARIO_LOCAL_START_HOUR", "19"))
SCENARIO_LOCAL_END_HOUR = int(os.getenv("SCENARIO_LOCAL_END_HOUR", "23"))
SCENARIO_COVER_MODEL = os.getenv("SCENARIO_COVER_MODEL", "bytedance/seedance-2.5-spicy/image-to-video").strip()
SCENARIO_COVER_SECONDS = max(4, min(10, int(os.getenv("SCENARIO_COVER_SECONDS", "4"))))
SCENARIO_COVER_COST_USD = SPICYAPI_HOT_CIRCLE_COST_PER_SECOND_USD * SCENARIO_COVER_SECONDS
# Голос + фото комбо
VOICE_PHOTO_PEACH_COST = _peach_env("VOICE_PHOTO_PEACH_COST", 3)
# Серия фото (несколько кадров одним тапом)
# V3.165.0: owner — «серия 4 кадра за 700». По одному откровенному кадру стоит
# 300 🍑, значит четыре = 1200 🍑; серия за 700 = экономия 500 🍑, и это та
# выгода, которую надо показывать в подписи. Рендер: 4 × 2,52 ₽ = 10 ₽ против
# 700 🍑 = 69 ₽.
PHOTO_SERIES_PEACH_COST = _peaches("PHOTO_SERIES_PEACHES_V165", 700)
PHOTO_SERIES_FRAMES = max(2, min(6, int(os.getenv("PHOTO_SERIES_FRAMES", "4"))))
# SpicyAPI модель для uncensored генерации
# V3.58.2: «seedream-5.0-lite» is gone from the SpicyAPI catalog — every job
# with the old id was refused (spicyapi 0 ✅ / 39 ❌ in «Отказы»). Pro ids are
# the ones on spicyapi.ai/models/seedream-5-0-pro (uncensored, no filter).
# V3.170 (владелец): Seedream 5.5 — $0.02 за кадр на 1k против $0.036 у 5.0 Pro, тоже без фильтра.
# Вернуть старую: SPICYAPI_IMAGE_MODEL=bytedance/seedream-5.0-pro/edit и SPICYAPI_T2I_MODEL=…/text-to-image.
SPICYAPI_IMAGE_MODEL = os.getenv("SPICYAPI_IMAGE_MODEL", "bytedance/seedream-5.5/edit").strip()
# V3.46.1: the nude «Наедине» categories must render text-to-image (no clothed
# reference — i2i keeps a clothed subject clothed, V3.45.23) on the UNCENSORED
# SpicyAPI engine, because the fal Seedream route is censored and refuses full
# nudity. The exact t2i model id is provider-specific, so it is env-overridable;
# if the default is wrong the admin toast now shows the real SpicyAPI error and
# this can be corrected from Railway without a redeploy.
# V3.76: Qwen Image Edit Spicy (uncensored, ONE source image + one instruction, $0.038 a frame). It edits the frame
# the user already has, so «Раздеть» tries it first and falls back to SPICYAPI_IMAGE_MODEL when it returns nothing.
# Empty value = off (the old Seedream-only path).
SPICYAPI_EDIT_MODEL = os.getenv("SPICYAPI_EDIT_MODEL", "alibaba/qwen-image-spicy-edit/edit").strip()
SPICYAPI_QWEN_EDIT_COST_USD = float(os.getenv("SPICYAPI_QWEN_EDIT_COST_USD", "0.038"))
SPICYAPI_T2I_MODEL = os.getenv("SPICYAPI_T2I_MODEL", "bytedance/seedream-5.5/text-to-image").strip()
# V3.64.4: 90s cut off live jobs. Logs 17–19.10: successful Seedream 5.0 Pro
# edits took 34–75s, and the failed one was still «running» at 91s while the
# provider allows 30 min. The job is billed once accepted, so waiting longer is
# cheaper than abandoning it for a fallback.
# V3.64.5: 19.10 two of four jobs were still «running» at 90s/150s; with fal
# gone there is no other engine to hand over to, so wait up to 4 minutes.
SPICYAPI_IMAGE_TIMEOUT = max(30, min(600, int(os.getenv("SPICYAPI_IMAGE_TIMEOUT", "240"))))
# V3.58.2: 1k = $0.036/job and faster than 2k; «thinking» adds latency, so it
# is off unless the owner turns it on from Railway.
# V3.59.4: owner tried 2k; V3.59.9: back to 1k — at 2k faces and figures
# drifted away from the references. Railway SPICYAPI_RESOLUTION=2k still works.
SPICYAPI_RESOLUTION = os.getenv("SPICYAPI_RESOLUTION", "1k").strip().lower()
SPICYAPI_ENABLE_THINKING = os.getenv("SPICYAPI_ENABLE_THINKING", "0") == "1"
# V3.56.0: the real per-job SpicyAPI bill (observed $0.0345 on the console).
# Every intimate render (Наедине/косплей/взрослая студия) is charged whether or
# not the image comes back, so this is ledgered on the createTask event — the
# old blind spot that made /stats report «картинки $0.080» while the balance
# actually drained ~$3-4/day.
# V3.170: Seedream 5.5 at 1k is $0.02 + a small per-reference charge.
SPICYAPI_ESTIMATED_COST_USD = float(os.getenv("SPICYAPI_ESTIMATED_COST_USD", "0.025"))
# V3.69.0: every video/circle renders on SpicyAPI (MiniMax H3 image-to-video,
# voice included). The «spicy» model is for her own frames; a frame the user
# uploaded (admin-only) goes to the regular model with a clothed prompt.
SPICYAPI_VIDEO_MODEL = os.getenv("SPICYAPI_VIDEO_MODEL", "minimax/h3-spicy/image-to-video").strip()
SPICYAPI_VIDEO_SAFE_MODEL = os.getenv("SPICYAPI_VIDEO_SAFE_MODEL", "minimax/h3/image-to-video").strip()
SPICYAPI_VIDEO_RESOLUTION = os.getenv("SPICYAPI_VIDEO_RESOLUTION", "480p").strip()
SPICYAPI_VIDEO_SECONDS = max(3, min(15, int(os.getenv("SPICYAPI_VIDEO_SECONDS", "5"))))
SPICYAPI_VIDEO_TIMEOUT = max(60, min(1800, int(os.getenv("SPICYAPI_VIDEO_TIMEOUT", "420"))))
SPICYAPI_VIDEO_COST_PER_SECOND_USD = float(os.getenv("SPICYAPI_VIDEO_COST_PER_SECOND_USD", "0.038"))

# V3.72.0: «✨ Фантазия» — три кнопки под карточкой. Только купленные персики
# (spend_peaches paid_only), никаких бонусных, Premium и бесплатных слотов.
FANTASY_PHOTO_PEACHES = _peaches("FANTASY_PHOTO_PEACHES_V372", 250)
FANTASY_VIDEO_5S_PEACHES = _peaches("FANTASY_VIDEO_5S_PEACHES_V372", 400)
FANTASY_VIDEO_10S_PEACHES = _peaches("FANTASY_VIDEO_10S_PEACHES_V372", 800)
# LTX 2.3 Spicy, без цензуры, image-to-video, 480p 9:16. Слаг модели на
# SpicyAPI не проверен вживую — при другом имени достаточно поменять env.
SPICYAPI_FANTASY_VIDEO_MODEL = os.getenv("SPICYAPI_FANTASY_VIDEO_MODEL", "lightricks/ltx-2.3-spicy/image-to-video").strip()
SPICYAPI_FANTASY_VIDEO_RESOLUTION = os.getenv("SPICYAPI_FANTASY_VIDEO_RESOLUTION", "480p").strip()
# SpicyAPI отвергает поле aspect_ratio для LTX (400 «not a supported field»): формат берётся из кадра.
# Пусто = поле не отправляется; задайте env, только если API его примет.
SPICYAPI_FANTASY_VIDEO_ASPECT = os.getenv("SPICYAPI_FANTASY_VIDEO_ASPECT", "").strip()
# Ориентир $0.095 за 5 с и $0.190 за 10 с при 480p (если API не вернул счёт).
SPICYAPI_FANTASY_COST_PER_SECOND_USD = float(os.getenv("SPICYAPI_FANTASY_COST_PER_SECOND_USD", "0.019"))
# Меньше прокси-лимита Railway (~300 с): запрос держится, пока идёт рендер.
SPICYAPI_FANTASY_VIDEO_TIMEOUT = max(60, min(900, int(os.getenv("SPICYAPI_FANTASY_VIDEO_TIMEOUT", "240"))))
# V3.56.1: owner's call — SpicyAPI renders EVERY photo scene (Наедине-качество
# выше, чем у fal, а джоб дешевле: $0.0345 vs $0.04). With this on the scene
# router picks spicyapi first for all chat/studio scenes; fal stays as the
# safety leg when SpicyAPI is down or returns nothing.
PHOTO_SPICY_FIRST = os.getenv("PHOTO_SPICY_FIRST", "1") == "1"

# Legacy OpenAI key — kept ONLY for optional TTS/Whisper/moderation.
# No longer required for chat or image generation.
AI_KEY = (os.getenv("OPENAI_API_KEY") or os.getenv("AI_KEY") or "").strip()
# V3.167.1: no OpenRouter behind this any more — with no explicit base URL the
# OpenAI SDK speaks to api.openai.com, which is what a legacy OpenAI key wants.
AI_BASE_URL = (os.getenv("AI_BASE_URL") or "").strip() or None

# Chat provider: services/llm_provider_service.py speaks to MiniMax directly and
# to nobody else (Gemini only lends eyes to the two photo calls below). Legacy
# provider-switching env vars were removed; the chain is hard-wired for stability.
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
# V3.19.3: a key pasted with non-ASCII characters (Cyrillic lookalikes, NBSP)
# or embedded whitespace breaks every Gemini call with an opaque auth error.
# Treat such a key as absent so photo/video engines fall back to the next
# provider instead of failing, and the owner sees a clear startup warning.
GEMINI_API_KEY_VALID = bool(GEMINI_API_KEY) and GEMINI_API_KEY.isascii() and not any(ch.isspace() for ch in GEMINI_API_KEY)
if GEMINI_API_KEY and not GEMINI_API_KEY_VALID:
    print(
        'CONFIG WARNING: GEMINI_API_KEY contains non-ASCII or whitespace characters - '
        'Gemini vision/image/video disabled until the key is re-pasted cleanly on Railway',
        flush=True,
    )
# V3.167.1: this model no longer writes a single word of dialogue — MiniMax does
# all of that. It stays because the two calls that have to LOOK at a photo (her
# reaction to his picture, the evening frame acceptance) still go to Gemini.
GEMINI_CHAT_MODEL = os.getenv("GEMINI_CHAT_MODEL", "gemini-3.5-flash").strip()
GEMINI_OPENAI_BASE_URL = os.getenv(
    "GEMINI_OPENAI_BASE_URL",
    "https://generativelanguage.googleapis.com/v1beta/openai/",
).strip()
GEMINI_THINKING_LEVEL = os.getenv("GEMINI_THINKING_LEVEL", "minimal").strip().lower()

# Gemini/Veo image-to-video — the PRIMARY video engine again (V3.19.5 owner
# decision; it was briefly removed in V3.19.4). "auto" (default) means: enabled
# whenever a VALID GEMINI_API_KEY is present (the V3.19.3 key gate keeps a
# dirty-pasted key from poisoning the chain — the job then falls back to
# Replicate). Set GEMINI_VIDEO_ENABLED=false to force the Replicate route only.
_GEMINI_VIDEO_FLAG = os.getenv("GEMINI_VIDEO_ENABLED", "auto").strip().lower()
GEMINI_VIDEO_ENABLED = bool(GEMINI_API_KEY_VALID) and _GEMINI_VIDEO_FLAG not in {"0", "false", "no", "off"}
GEMINI_VIDEO_MODEL = os.getenv("GEMINI_VIDEO_MODEL", "veo-3.1-lite-generate-preview").strip()
# V3.20.1: Gemini 2.5 TTS — natural human-like voices for voice messages
# (edge-tts stays as the free fallback). Same key/base URL as the video chain.
GEMINI_TTS_MODEL = os.getenv("GEMINI_TTS_MODEL", "gemini-2.5-flash-preview-tts").strip()
GEMINI_TTS_ENABLED = bool(GEMINI_API_KEY_VALID)
GEMINI_VIDEO_BASE_URL = os.getenv("GEMINI_VIDEO_BASE_URL", "https://generativelanguage.googleapis.com/v1beta").rstrip("/")
GEMINI_VIDEO_DURATION_SECONDS = max(4, min(8, int(os.getenv("GEMINI_VIDEO_DURATION_SECONDS", "8"))))
GEMINI_VIDEO_RESOLUTION = os.getenv("GEMINI_VIDEO_RESOLUTION", "720p").strip()
GEMINI_VIDEO_ASPECT_RATIO = os.getenv("GEMINI_VIDEO_ASPECT_RATIO", "9:16").strip()
GEMINI_VIDEO_TIMEOUT_SECONDS = max(60, min(420, int(os.getenv("GEMINI_VIDEO_TIMEOUT_SECONDS", "360"))))
VIDEO_COST_STARS = max(1, int(os.getenv("VIDEO_COST_STARS", "50")))
# Paid gallery download: the user re-sends their own uncompressed photo as a
# Telegram document (full resolution). Kept low to encourage repeat use.
GALLERY_DOWNLOAD_STARS = max(1, int(os.getenv("GALLERY_DOWNLOAD_STARS", "30")))
# Photo animations are paid: Stars in the bot and peaches in the Mini App.
VIDEO_PREMIUM_FREE_DAILY = max(0, int(os.getenv("VIDEO_PREMIUM_FREE_DAILY", "0")))
VIDEO_MIN_PLAN_DAYS = max(1, int(os.getenv("VIDEO_MIN_PLAN_DAYS", "28")))
# V3.53.0: «Собери галерею» — every GALLERY_SET_SIZE delivered photos of one
# character (bot chat + Mini App chat/private/circle/video) completes a gallery
# set («quest done»), then the next set begins. One rolling counter per character.
GALLERY_SET_SIZE = max(1, int(os.getenv("GALLERY_SET_SIZE", "50")))

# Community photo pool: AI-generated photos are shared between users requesting
# the same character+scene. New photos are generated only when the pool has no
# unseen content for that user. This saves API cost and gives every user a
# varied experience without redundant generations.
COMMUNITY_POOL_ENABLED = os.getenv("COMMUNITY_POOL_ENABLED", "true").strip().lower() in {"1", "true", "yes", "on"}

# When enabled, free/story photo sets are served from the community pool first
# (other users' AI generations for the same character+scene); fresh AI
# generation runs only when the pool has no full unseen set for this user.
# Paid credit sets always generate fresh AI photos regardless of this flag.
COMMUNITY_POOL_FIRST = os.getenv("COMMUNITY_POOL_FIRST", "true").strip().lower() in {"1", "true", "yes", "on"}

# Relationship pulse: every N-th user message the chat LLM scores the recent
# excerpt (warmth/trust/intimacy 0-3 + events) and applies a small extra
# delta, so quality conversations without keyword hits still grow the bond.
RELATIONSHIP_PULSE_ENABLED = os.getenv("RELATIONSHIP_PULSE_ENABLED", "true").strip().lower() in {"1", "true", "yes", "on"}

# Gemini native image generation / Nano Banana 2.
# Ordinary fully-clothed scenes can use the same GEMINI_API_KEY as chat.
# If the model/tier is unavailable, photo_service falls back to GPT Image 2.
GEMINI_IMAGE_ENABLED = (
    os.getenv("GEMINI_IMAGE_ENABLED", "true").strip().lower() in {"1", "true", "yes", "on"}
    and bool(GEMINI_API_KEY_VALID)
)
GEMINI_IMAGE_MODEL = os.getenv("GEMINI_IMAGE_MODEL", "gemini-3.1-flash-image").strip()
if "/" in GEMINI_IMAGE_MODEL:
    # V3.44.19: OpenRouter-style ids (google/gemini-…) are rejected by the
    # native Google endpoint with 404 — that is how the ordinary-scene leg died
    # silently while the bill landed on the chat account. The fal-only default
    # route ignores this leg, so this is a warning, not a refusal.
    print(
        f'CONFIG WARNING: GEMINI_IMAGE_MODEL="{GEMINI_IMAGE_MODEL}" contains "/" — '
        'the native Google endpoint needs a bare model name like gemini-3.1-flash-image. '
        'The fal-only photo route (V3.44.19) does not use this leg.',
        flush=True,
    )
GEMINI_IMAGE_TIMEOUT_SECONDS = max(30, min(240, int(os.getenv("GEMINI_IMAGE_TIMEOUT_SECONDS", "120"))))
GEMINI_IMAGE_ESTIMATED_COST_USD = float(os.getenv("GEMINI_IMAGE_ESTIMATED_COST_USD", "0.02"))
GEMINI_IMAGE_ASPECT_RATIO = os.getenv("GEMINI_IMAGE_ASPECT_RATIO", "3:4").strip()
GEMINI_IMAGE_SIZE = os.getenv("GEMINI_IMAGE_SIZE", "1K").strip()

CHARACTER_ID = os.getenv("CHARACTER_ID", "anna_01")
CHARACTER_DIR = Path(os.getenv("CHARACTER_DIR", str(BASE_DIR / "data" / "characters")))
CHARACTER_FILE = os.getenv("CHARACTER_FILE", str(CHARACTER_DIR / "anna.json"))

# ── Image generation: fal/Seedream only (V3.44.19); OpenAI leg optional ─────
# V3.44.19 owner rule: «фото через fal.ai, провайдер общения — только общение».
# IMAGE_BASE_URL used to fall back to AI_BASE_URL, which back then defaulted to
# a chat-aggregator URL — so a pasted OpenAI/IMAGE key silently billed images on
# the chat account (the google/gemini-…-image charges in his activity). The
# image leg no longer inherits that URL and refuses to start when one is set
# explicitly; V3.167.1 removed the aggregator itself, the guard stays as a net.
IMAGE_API_KEY = (os.getenv("IMAGE_API_KEY") or AI_KEY).strip()
_non_or_image_base = AI_BASE_URL if (AI_BASE_URL and "openrouter" not in AI_BASE_URL.lower()) else None
IMAGE_BASE_URL = os.getenv("IMAGE_BASE_URL") or _non_or_image_base
IMAGE_MODEL = os.getenv("IMAGE_MODEL", "gpt-image-2")
IMAGE_SIZE = os.getenv("IMAGE_SIZE", "1024x1536")
IMAGE_QUALITY = os.getenv("IMAGE_QUALITY", "medium")
OPENAI_IMAGE_ESTIMATED_COST_USD = float(os.getenv("OPENAI_IMAGE_ESTIMATED_COST_USD", "0"))
IMAGE_REFERENCE_MODE = os.getenv("IMAGE_REFERENCE_MODE", "edit").lower()
OPENAI_IMAGE_AVAILABLE = bool(AI_KEY) and os.getenv("OPENAI_IMAGE_AVAILABLE", "false").strip().lower() in {"1", "true", "yes", "on"}
if OPENAI_IMAGE_AVAILABLE and IMAGE_BASE_URL and "openrouter" in IMAGE_BASE_URL.lower():
    OPENAI_IMAGE_AVAILABLE = False
    print(
        'CONFIG WARNING: IMAGE_BASE_URL points at OpenRouter — the OpenAI image leg is '
        'DISABLED (photos must never bill the chat account; V3.44.19 owner decision). '
        'Point IMAGE_BASE_URL at the official OpenAI endpoint or unset it.',
        flush=True,
    )

# fal.ai / Seedream is the ONLY photo engine by default (V3.44.19). Keep the
# key server-side in Railway.
FAL_KEY = os.getenv("FAL_KEY", "").strip()
# V3.44.20: the default is the PROVEN partner route bytedance/seedream/v5/pro/edit
# (fal.run answers 401 "exists, needs auth" for it). The fal.ai SANDBOX id
# d96lp9cregjb2a5jepag (fal.ai/sandbox?models=d96lp9cregjb2a5jepag&op=
# image.edit_image) is a playground-internal id — fal.run answers 404 for it,
# so it CANNOT be the API route (that 404/reset is what killed every photo
# right after V3.44.19 shipped it as the default). When the owner finds the
# real registry id behind that sandbox model (the "API" tab on its model
# page), it can be set here via the FAL_MODEL env var; the request chain walks
# v5/pro -> v5/lite -> v4.5 on 404s and transport failures either way.
FAL_MODEL = os.getenv("FAL_MODEL", "bytedance/seedream/v5/pro/edit").strip()
# V3.43.1: the edit endpoint rejects empty image_urls (HTTP 422), so freeform
# studio prompts go to the dedicated text-to-image endpoint instead.
# V3.44.3: the "/v5.0/" route does not exist on fal (HTTP 404) and v5 Pro is a
# Partner model that may need separate API access — the proven t2i default
# stays on v4.5; adult scenes go through the edit endpoint above.
FAL_MODEL_T2I = os.getenv("FAL_MODEL_T2I", "fal-ai/bytedance/seedream/v4.5/text-to-image").strip()
FAL_IMAGE_SIZE = os.getenv("FAL_IMAGE_SIZE", "portrait_4_3").strip()
FAL_TIMEOUT_SECONDS = int(os.getenv("FAL_TIMEOUT_SECONDS", "210"))
FAL_CONNECT_TIMEOUT_SECONDS = int(os.getenv("FAL_CONNECT_TIMEOUT_SECONDS", "20"))
FAL_WRITE_TIMEOUT_SECONDS = int(os.getenv("FAL_WRITE_TIMEOUT_SECONDS", "60"))
FAL_POOL_TIMEOUT_SECONDS = int(os.getenv("FAL_POOL_TIMEOUT_SECONDS", "30"))
FAL_RETRIES = max(0, min(3, int(os.getenv("FAL_RETRIES", "2"))))
FAL_RETRY_BACKOFF_SECONDS = float(os.getenv("FAL_RETRY_BACKOFF_SECONDS", "2"))
FAL_ESTIMATED_COST_USD = float(os.getenv("FAL_ESTIMATED_COST_USD", "0.04"))
# V3.44.19: default 'fal' — every photo (ordinary and intimate alike) renders
# on fal.ai, the account the owner actually watches; a fal failure refunds
# instead of quietly spending on someone else's engine. 'hybrid' (Gemini
# native for ordinary scenes + cross-engine fallbacks) and 'gemini'/'openai'
# remain available via env for anyone who wants them back.
PHOTO_ROUTER_MODE = os.getenv("PHOTO_ROUTER_MODE", "fal").strip().lower()
SEEDREAM_RELATIONSHIP_LEVEL = int(os.getenv("SEEDREAM_RELATIONSHIP_LEVEL", "5"))
PHOTO_SET_SIZE = max(1, min(3, int(os.getenv("PHOTO_SET_SIZE", "1"))))
# V3.44.15: hard cap for one whole photo delivery (all engines + fallbacks).
# fal's worst-case silent chain (3 routes x 3 retries x 210s read timeout)
# could grind ~30 minutes — she said «смотри на меня» and nothing arrived.
# The cap lands in the failure branch: refund + honest retry message.
PHOTO_TOTAL_BUDGET_SECONDS = max(60, int(os.getenv("PHOTO_TOTAL_BUDGET_SECONDS", "300")))

# ── V3.44.18: money telemetry and daily brakes ──────────────────────────────
# The owner billed $14 in five days with only 46 chat messages a day, and the
# bot could not say where a single cent went: generate_text discarded the
# provider usage block, photo cost existed only for DELIVERED images, and the
# main photo engine (Gemini image) carried a unit price of 0 — so «себестоимость
# фото: $0.00» in /stats was structurally blind, not true.
# Per-million-token prices used to estimate cost when the provider does not
# return a bill of its own in the usage block.
LLM_USD_PER_M_INPUT = float(os.getenv("LLM_USD_PER_M_INPUT", "0.23"))
LLM_USD_PER_M_OUTPUT = float(os.getenv("LLM_USD_PER_M_OUTPUT", "0.96"))
GEMINI_LLM_USD_PER_M_INPUT = float(os.getenv("GEMINI_LLM_USD_PER_M_INPUT", "0.10"))
GEMINI_LLM_USD_PER_M_OUTPUT = float(os.getenv("GEMINI_LLM_USD_PER_M_OUTPUT", "0.40"))
# Daily brakes, 0 = brake off. Only AUXILIARY LLM work is throttled (memory
# extraction, style adaptation, relationship pulse, photo ideas/reactions and
# the humanizer rewrite) — the visible chat reply is never blocked. When the
# image brake trips, generation is refused BEFORE any provider call and the
# existing refund path returns the money the user already paid.
# V3.56.2: the owner removed the photo brake — SpicyAPI renders every scene
# now, so the image brake ships OFF (SPEND_IMAGE_DAILY_BUDGET_USD>0 on Railway
# turns it back on). The ledger keeps counting either way.
# V3.57.6: the owner removed the LLM brake too. It never touched the visible
# reply anyway (AUX_PURPOSES only), and at $0.007/day against a $1.00 ceiling it
# had never tripped — it was a number in /stats, nothing more. Both brakes now
# default to off; any value > 0 on Railway puts either one back in force.
SPEND_LLM_DAILY_BUDGET_USD = max(0.0, float(os.getenv("SPEND_LLM_DAILY_BUDGET_USD", "0")))
SPEND_IMAGE_DAILY_BUDGET_USD = max(0.0, float(os.getenv("SPEND_IMAGE_DAILY_BUDGET_USD", "0")))

# V3.141.0: owner ТЗ (Фаза 2, Задача 3) — ROI per traffic source. Revenue is
# counted in rubles, API costs in USD; this rate converts the cost side so the
# admin block can show «доход − API = прибыль» per src_tag.
ROI_USD_RUB = max(1.0, float(os.getenv("ROI_USD_RUB", "90")))

# V3.19.9: Pollinations.ai was removed (repeated http_500 + wrong-subject
# renders). Photo providers are now Gemini Image -> OpenAI -> fal/Seedream.

# Photo idea engine: curated bank (data/photo_ideas.json) + optional LLM variations.
# Fills underspecified ordinary photo requests with fresh location/camera ideas.
PHOTO_IDEAS_ENABLED = os.getenv("PHOTO_IDEAS_ENABLED", "true").strip().lower() in {"1", "true", "yes", "on"}
PHOTO_IDEA_LLM_CHANCE = max(0.0, min(1.0, float(os.getenv("PHOTO_IDEA_LLM_CHANCE", "0.25"))))

# Paid video generation via a public Hugging Face Gradio space.
# The backend itself is free, but the feature is sold for VIDEO_COST_STARS;
# requests queue on public GPU servers, so generation typically takes 1–3 minutes.
# Gemini/Veo stays the paid premium route when enabled.
HF_VIDEO_ENABLED = os.getenv("HF_VIDEO_ENABLED", "true").strip().lower() in {"1", "true", "yes", "on"}
HF_VIDEO_SPACE = os.getenv("HF_VIDEO_SPACE", "Wan-AI/Wan2.2-I2V-A14B").strip()
# Public spaces die or overload often, so the video job walks this list in
# order until one space actually returns a video (main space goes first).
# Only image-to-video spaces belong here; the client probes each space API
# schema for an endpoint that accepts an image parameter.
HF_VIDEO_FALLBACK_SPACES = tuple(
    s.strip() for s in os.getenv(
        "HF_VIDEO_FALLBACK_SPACES",
        "fffiloni/lumalabs-dream-machine, hysts/LTX-Video, Wan-AI/Wan2.1",
    ).split(",") if s.strip()
)
HF_VIDEO_TIMEOUT_SECONDS = max(120, min(1800, int(os.getenv("HF_VIDEO_TIMEOUT_SECONDS", "600"))))

# Public cloud image-to-video alternatives for when HF spaces die.
# Both offer a free tier / free credits after sign-up and expose a stable API,
# unlike the constantly-breaking Gradio spaces. The key is the only required
# config — when present, the engine is used; without it, it is skipped.
REPLICATE_API_TOKEN = os.getenv("REPLICATE_API_TOKEN", "").strip()
# V3.19.4: primary video model. Hailuo 2.3 Fast (MiniMax) is tuned for
# realistic human motion + expressive faces, which fits the kiss/hug/dance
# animation presets, and accepts the same first_frame_image input the code
# already sends. Override via env to any other Replicate image-to-video model.
REPLICATE_VIDEO_MODEL = os.getenv(
    "REPLICATE_VIDEO_MODEL",
    "minimax/hailuo-2.3-fast",
).strip()
REPLICATE_VIDEO_TIMEOUT_SECONDS = max(120, min(900, int(os.getenv("REPLICATE_VIDEO_TIMEOUT_SECONDS", "600"))))

# V3.44.21: Platega card/SBP payments (platega.io) — the external (non-Telegram)
# scenario; Stars stay the in-Telegram method per Telegram policy. Platega
# replaced FreeKassa end to end. The MerchantId + API key come from the cabinet
# (my.platega.io → Настройки → Интеграция и API); both are required, otherwise
# the card button and the webhook endpoints stay off.
PLATEGA_MERCHANT_ID = os.getenv("PLATEGA_MERCHANT_ID", "").strip()
PLATEGA_API_KEY = os.getenv("PLATEGA_API_KEY", "").strip()
PLATEGA_ENABLED = bool(PLATEGA_MERCHANT_ID and PLATEGA_API_KEY)
# V3.58.0: secret for the owner-only /diagnostics and /platega/check pages
# (open them as /platega/check?key=<this value>). Empty = only admins coming
# from the Mini App can open them.
DIAGNOSTICS_KEY = os.getenv("DIAGNOSTICS_KEY", "").strip()
# docs.platega.io «Начало работы»: базовый URL — https://app.platega.io/
# (verified live: POST /v2/transaction/process returns the payment link,
# GET /transaction/{id} the status). Override only if Platega moves.
PLATEGA_API_BASE = os.getenv("PLATEGA_API_BASE", "https://app.platega.io").strip().rstrip("/")
# V3.55.0: owner repriced the monthly plan 899 → 699 ₽ (Come Closer benchmark
# was 899; the cut is a conversion bet for the RU audience).
PLATEGA_PREMIUM_PRICE_RUB = max(1, int(os.getenv("PLATEGA_PREMIUM_PRICE_RUB", "699")))
# V3.34.1: card/SBP price of the weekly plan (rub next to the Stars price).
# V3.43.0: owner benchmarked Come Closer and asked to take their prices —
# week 299₽ / month 899₽ / 3 months 1799₽.
# V3.55.0: weekly repriced 299 → 199 ₽.
PLATEGA_PREMIUM_WEEKLY_PRICE_RUB = max(1, int(os.getenv("PLATEGA_PREMIUM_WEEKLY_PRICE_RUB", "199")))
# V3.43.0: the 3-month plan the competitor card shows (−50% vs buying monthly).
PLATEGA_PREMIUM_QUARTERLY_PRICE_RUB = max(1, int(os.getenv("PLATEGA_PREMIUM_QUARTERLY_PRICE_RUB", "1799")))
# V3.88.0: the first-purchase trial — 3 days of Premium for 99 ₽ (once per
# user, only before any Premium purchase). Competitors take the first money
# for pennies; whoever paid once pays again.
PREMIUM_TRIAL_DAYS = max(1, int(os.getenv("PREMIUM_TRIAL_DAYS", "3")))
PLATEGA_PREMIUM_TRIAL_PRICE_RUB = max(1, int(os.getenv("PLATEGA_PREMIUM_TRIAL_PRICE_RUB", "99")))
# V3.132.0: owner — «раздеть можно и за 50 руб»: one «Раздеть» bought on its
# own, without Premium (an impulse buy for men not ready for a plan).
# Cost per render ≈ 3.6 ₽, so 50 ₽ (≈ 45 ₽ after fees) never loses money.
# V3.169: «Без цензуры» (the 18+ mode) is a one-time purchase per account; Premium has it
# included. Romance stays free. The ruble price goes through Platega, the other is Stars.
UNCENSORED_UNLOCK_ENABLED = os.getenv("UNCENSORED_UNLOCK_ENABLED", "true").strip().lower() not in ("0", "false", "no", "off")
UNCENSORED_UNLOCK_RUB = max(1, int(os.getenv("UNCENSORED_UNLOCK_RUB", "50")))   # V3.104.0: owner — 50 ₽ everywhere
UNCENSORED_UNLOCK_STARS = max(1, int(os.getenv("UNCENSORED_UNLOCK_STARS", "75")))
# V3.170: the same unlock paid in crypto — a flat dollar price.
UNCENSORED_UNLOCK_USD = max(0.5, float(os.getenv("UNCENSORED_UNLOCK_USD", "1")))
UNDRESS_ONE_ENABLED = os.getenv("UNDRESS_ONE_ENABLED", "true").strip().lower() not in ("0", "false", "no", "off")
UNDRESS_ONE_PRICE_RUB = max(1, int(os.getenv("UNDRESS_ONE_PRICE_RUB", "50")))
UNDRESS_ONE_STARS = max(1, int(os.getenv("UNDRESS_ONE_STARS", "40")))
PREMIUM_TRIAL_STARS = max(1, int(os.getenv("PREMIUM_TRIAL_STARS", "75")))
PREMIUM_TRIAL_PRICE_USD = float(os.getenv("PREMIUM_TRIAL_PRICE_USD", "1"))
# Display-only dollar equivalent of the monthly plan. V3.20.1 charged it for
# real through the FreeKassa multi-currency kassa; Platega invoices in rubles
# (the payer picks SBP/card/crypto on its page), so this is now just a price tag.
# V3.55.0: price tag raised $5 → $8 (round marketing number, not an FX quote).
PREMIUM_PRICE_USD = max(1, int(os.getenv("PREMIUM_PRICE_USD", "8")))
# Public base URL of this Railway service (generated domain). Used in the
# Platega payment redirects (return/failedUrl) and every Mini App entry
# point (menu button, /app command, inline buttons).
# V3.35.0: when the variable is not set explicitly, fall back to Railway's
# generated public domain so the «Открыть приложение» button cannot silently
# disappear just because PUBLIC_BASE_URL was forgotten in a fresh deploy.
_PUBLIC_BASE_URL_RAW = os.getenv("PUBLIC_BASE_URL", "").strip().rstrip("/")
if not _PUBLIC_BASE_URL_RAW:
    _railway_domain = os.getenv("RAILWAY_PUBLIC_DOMAIN", "").strip().rstrip("/")
    if _railway_domain:
        _PUBLIC_BASE_URL_RAW = (
            _railway_domain if _railway_domain.startswith("http")
            else f"https://{_railway_domain}"
        )
PUBLIC_BASE_URL = _PUBLIC_BASE_URL_RAW
WEB_PORT = int(os.getenv("PORT", "8080"))

# V3.45.27: «чат только в Mini App». When true a plain conversational message
# typed at the BOT no longer calls the LLM — the bot shows the menu and points
# to the app instead (structured buttons/photo/constructor keep working). It is
# auto-disabled if PUBLIC_BASE_URL is missing so the bot never dead-ends.
BOT_CHAT_REDIRECT = os.getenv("BOT_CHAT_REDIRECT", "1").strip() not in ("0", "false", "no", "off")

FAL_KEY = os.getenv("FAL_KEY", "").strip()
FAL_VIDEO_ENDPOINT = os.getenv("FAL_VIDEO_ENDPOINT", "fal-ai/wan2.2/image-to-video").strip()
FAL_VIDEO_TIMEOUT_SECONDS = max(120, min(900, int(os.getenv("FAL_VIDEO_TIMEOUT_SECONDS", "600"))))

# Per-user adaptive communication profile. The model never rewrites its own code/prompt;
# it only learns bounded style signals and recurring expressions into PostgreSQL.
ADAPTATION_ENABLED = os.getenv("ADAPTATION_ENABLED", "true").strip().lower() not in {"0", "false", "no", "off"}
# V3.168 (ТЗ блок 6): the style analysis ran every 5 messages; once per 10 is enough.
ADAPTATION_ANALYZE_EVERY = max(3, min(30, int(os.getenv("ADAPTATION_ANALYZE_EVERY", "10"))))
# V3.168 (ТЗ блок 6): memory extraction was one LLM call per user message (189 of
# 497 calls/day). Now one per N messages over the batch, plus the tail of a
# session when he comes back after MEMORY_SESSION_GAP_MINUTES of silence.
MEMORY_EVERY_N_MESSAGES = max(1, min(10, int(os.getenv("MEMORY_EVERY_N_MESSAGES", "3"))))
MEMORY_SESSION_GAP_MINUTES = max(5, int(os.getenv("MEMORY_SESSION_GAP_MINUTES", "30")))
# Turns of raw history in the dialogue prompt (the old cap was 30 for Premium).
HISTORY_TURNS_IN_PROMPT = max(6, min(60, int(os.getenv("HISTORY_TURNS_IN_PROMPT", "40"))))
ADAPTATION_MAX_EXPRESSIONS = max(3, min(20, int(os.getenv("ADAPTATION_MAX_EXPRESSIONS", "12"))))

# V3.166.2: the published ceiling of the free tier — the legal card, the shop
# and the honest card all read it here, so none of them can drift from what
# the wall really enforces. 0 (``CHAT_MSGS_PER_DAY`` off) keeps the old
# «unlimited» wording.
FREE_MESSAGES_PER_DAY = CHAT_MSGS_PER_DAY
FREE_PHOTOS_LEVEL_1_2 = int(os.getenv("FREE_PHOTOS_LEVEL_1_2", "1"))
FREE_PHOTOS_LEVEL_3_6 = int(os.getenv("FREE_PHOTOS_LEVEL_3_6", "2"))
PREMIUM_MONTHLY_STARS = int(os.getenv("PREMIUM_MONTHLY_STARS", "500"))
PREMIUM_MONTHLY_PHOTO_CREDITS = _peach_env("PREMIUM_MONTHLY_PHOTO_CREDITS", 12, 0)
# V3.34.1: the short Premium plan — a week for the undecided. Priced per day
# slightly above the monthly plan so the month stays the better deal.
PREMIUM_WEEKLY_STARS = int(os.getenv("PREMIUM_WEEKLY_STARS", "150"))
PREMIUM_WEEKLY_PHOTO_CREDITS = _peach_env("PREMIUM_WEEKLY_PHOTO_CREDITS", 3, 0)
# V3.43.0: the 3-month plan (three monthly credit shares, priced below 3×month).
PREMIUM_QUARTERLY_STARS = int(os.getenv("PREMIUM_QUARTERLY_STARS", "1200"))
PREMIUM_QUARTERLY_PHOTO_CREDITS = _peach_env("PREMIUM_QUARTERLY_PHOTO_CREDITS", 36, 0)
PHOTO_COST_STARS = int(os.getenv("PHOTO_COST_STARS", "25"))
# V3.43.1 → V3.44.22: the peach pack ladder. The star prices used to inherit
# PHOTO_COST_STARS * N (250/675/1875 ★ — the 100-pack cost more Stars than
# three months of Premium) and the ruble side was a ladder guess. Now every
# pack carries explicit round ₽ + ★ prices that read as one story with the
# Premium plans: 50★/99₽ · 125★/249₽ · 350★/699₽ next to Premium 500★ (699₽
# after the V3.55.0 repricing — the 100-pack and a Premium month now cost the
# same in rubles, which pushes regulars toward Premium: perks on top).
# One peach lands at ~9.9/8.3/7.0 ₽ — a studio picture (10 🍑) costs about a
# custom chat photo, not a month of Premium.
PEACH_PACK_10_STARS = int(os.getenv("PEACH_PACK_10_STARS", "50"))
PEACH_PACK_30_STARS = int(os.getenv("PEACH_PACK_30_STARS", "125"))
PEACH_PACK_100_STARS = int(os.getenv("PEACH_PACK_100_STARS", "350"))
PEACH_PACK_STARS = {"peach_pack_10": PEACH_PACK_10_STARS, "peach_pack_30": PEACH_PACK_30_STARS, "peach_pack_100": PEACH_PACK_100_STARS}
# V3.44.22: the REAL Platega charge for each pack (was a ladder guess).
PEACH_PACK_10_RUB = max(1, int(os.getenv("PEACH_PACK_10_RUB", "99")))
PEACH_PACK_30_RUB = max(1, int(os.getenv("PEACH_PACK_30_RUB", "249")))
PEACH_PACK_100_RUB = max(1, int(os.getenv("PEACH_PACK_100_RUB", "699")))
PEACH_PACK_RUB = {"peach_pack_10": PEACH_PACK_10_RUB, "peach_pack_30": PEACH_PACK_30_RUB, "peach_pack_100": PEACH_PACK_100_RUB}
# V3.65.0: ×100 — 1000 / 3000 / 10000 🍑. The product keys keep their old
# names (payment payloads and Platega orders already in flight use them).
PEACH_PACK_CREDITS = {"peach_pack_10": 10 * PEACH_SCALE, "peach_pack_30": 30 * PEACH_SCALE, "peach_pack_100": 100 * PEACH_SCALE}
# V3.65.0: the bulk discount told as a gift — the part of a pack above what its
# Stars would buy at the small-pack rate (125⭐ → 2500 + 500, 350⭐ → 7000 + 3000).
PEACH_PACK_BONUS = {
    key: max(0, credits - (PEACH_PACK_STARS[key] * PEACH_PACK_CREDITS["peach_pack_10"]) // max(1, PEACH_PACK_10_STARS))
    for key, credits in PEACH_PACK_CREDITS.items()
}
# V3.168.1 (owner 21.11): «Стартовый пак 15 ⭐» — the first purchase at the
# moment of desire (blurred photo, locked voice): 15 ⭐ / 30 ₽ for 500 🍑, once
# per account. It rides the peach-pack payment paths (invoice, pre_checkout,
# Platega, record_payment) under its own key; the shop grid does not list it.
STARTER_PACK_ENABLED = os.getenv("STARTER_PACK_ENABLED", "true").strip().lower() not in ("0", "false", "no", "off")
STARTER_PACK_STARS = max(1, int(os.getenv("STARTER_PACK_STARS", "15")))
STARTER_PACK_RUB = max(1, int(os.getenv("STARTER_PACK_RUB", "30")))
STARTER_PACK_PEACHES = max(1, int(os.getenv("STARTER_PACK_PEACHES", "5"))) * PEACH_SCALE
PEACH_PACK_STARS["starter_pack"] = STARTER_PACK_STARS
PEACH_PACK_RUB["starter_pack"] = STARTER_PACK_RUB
PEACH_PACK_CREDITS["starter_pack"] = STARTER_PACK_PEACHES
# V3.44.23: the custom-peach tile — the user types how many peaches they want,
# and pays at the small-pack per-unit rate (no bulk discount).
# V3.65.0: one unit is PEACH_CUSTOM_UNIT (100) peaches. The order key
# ``peach_custom_<units>`` counts units, so orders created before the rescale
# (1 unit = 1 old peach) still grant the same value.
PEACH_CUSTOM_UNIT = PEACH_SCALE
PEACH_CUSTOM_STARS_PER_UNIT = max(1, PEACH_PACK_10_STARS // 10)
PEACH_CUSTOM_RUB_PER_UNIT = max(1, PEACH_PACK_10_RUB // 10)
CHAT_PHOTO_OFFER_STARS = int(os.getenv("CHAT_PHOTO_OFFER_STARS", "5"))
CUSTOM_PHOTO_COST_STARS = int(os.getenv("CUSTOM_PHOTO_COST_STARS", "40"))
QUEST_REPLAY_STARS = int(os.getenv("QUEST_REPLAY_STARS", "10"))
PREMIUM_MONTHLY_QUEST_REPLAYS = int(os.getenv("PREMIUM_MONTHLY_QUEST_REPLAYS", "2"))

# V3.20.0 retention & monetization pack.
# V3.166.2 (owner): the free demo premium is gone — the wall sells Premium
# only, so there is no DEMO_PREMIUM_HOURS to hand out.
# One-time 24h premium discount. V3.166.2: nothing opens a window any more;
# the constants stay so a window opened before this release and an in-flight
# `premium_month_discount` order still resolve to the price it was shown.
PREMIUM_DISCOUNT_PERCENT = max(0, min(90, int(os.getenv("PREMIUM_DISCOUNT_PERCENT", "30"))))
PREMIUM_DISCOUNT_STARS = max(1, int(PREMIUM_MONTHLY_STARS * (100 - PREMIUM_DISCOUNT_PERCENT) // 100))
PREMIUM_DISCOUNT_HOURS = max(1, int(os.getenv("PREMIUM_DISCOUNT_HOURS", "24")))
# Proactive emotional pushes: static miss/jealousy texts fire after this many
# hours of silence (cheap, no LLM), the LLM-crafted nudge still fires after
# PROACTIVE_MIN_HOURS.
RETENTION_REMINDER_HOURS = max(6, min(48, int(os.getenv("RETENTION_REMINDER_HOURS", "24"))))
# V3.44.16: recurring retention nudges. The old guard allowed exactly ONE
# push per user lifetime (last_nudge_at >= last_active_at skipped forever),
# so D7 collapsed to 1% — now nudges repeat while the user stays away.
RETENTION_NUDGE_INTERVAL_HOURS = max(6, min(48, int(os.getenv("RETENTION_NUDGE_INTERVAL_HOURS", "24"))))
# V3.167.4 #173: пять одинаковых «скучаю» подряд не работают — после третьего он
# перестаёт открывать. Лестница (SILENCE_LADDER_HOURS) даёт ровно четыре срока,
# у каждого свой разговор, пятый — это уже спам.
RETENTION_MAX_NUDGES = max(1, min(10, int(os.getenv("RETENTION_MAX_NUDGES", "4"))))
# V3.55.9: ghost window — a user silent longer than this is churned: no more
# retention/LLM pushes at all (a real return re-arms the ladder). Before this,
# every failed send (user blocked the bot) left the user eligible again the
# next hour, so the hourly scan re-burned the proactive LLM budget on ghosts.
# V3.167.0: 10 days threw away every man who came back on day 11-20 — the dump
# shows the return ladder was already dead for them. The ghost window stays
# (blocked users and true ghosts still cost nothing), it only sits further out.
PROACTIVE_MAX_INACTIVE_DAYS = max(3, min(30, int(os.getenv("PROACTIVE_MAX_INACTIVE_DAYS", "21"))))
# The day-1 hook: a special "your bonus wheel is waiting" push for YOUNG
# accounts that went silent — D1 was 5%, the wheel gives a concrete reason
# to open the app on day 2.
DAY1_HOOK_MAX_ACCOUNT_HOURS = max(24, int(os.getenv("DAY1_HOOK_MAX_ACCOUNT_HOURS", "72")))
DAY1_HOOK_MIN_INACTIVE_HOURS = max(6, int(os.getenv("DAY1_HOOK_MIN_INACTIVE_HOURS", "18")))
# Morning/evening rituals: she writes first in the user's local time windows.
RITUALS_ENABLED = os.getenv("RITUALS_ENABLED", "true").strip().lower() in {"1", "true", "yes", "on"}
# V3.110.0: owner — morning voice at 9:00, evening voice + photo at 20:00 (MSK for
# Russians: users without a real timezone count as Moscow, see scheduler).
RITUAL_MORNING_START_HOUR = max(0, min(23, int(os.getenv("RITUAL_MORNING_START_HOUR", "9"))))
RITUAL_MORNING_END_HOUR = max(0, min(23, int(os.getenv("RITUAL_MORNING_END_HOUR", "10"))))
RITUAL_EVENING_START_HOUR = max(0, min(23, int(os.getenv("RITUAL_EVENING_START_HOUR", "20"))))
RITUAL_EVENING_END_HOUR = max(0, min(23, int(os.getenv("RITUAL_EVENING_END_HOUR", "21"))))
RITUAL_MAX_INACTIVE_DAYS = max(1, int(os.getenv("RITUAL_MAX_INACTIVE_DAYS", "14")))

# V3.52.0: «Жизнь без тебя» — proactive, personality-grounded life moments she
# sends on her own (a slice of her day, a memory callback, an open loop), for the
# character the user actually selected. This is a curiosity hook, NOT a guilt
# nudge: it only targets recently-active, opted-in users. Photos come from the
# existing media pool only (never a fresh provider render) → near-zero extra cost.
LIFE_EVENTS_ENABLED = os.getenv("LIFE_EVENTS_ENABLED", "true").strip().lower() in {"1", "true", "yes", "on"}
# V3.167.0 (owner 16.11 «разрешаю по пушам»): life moments get their own budget
# of three a day instead of eating the two ritual lines that used to be all she
# was allowed to write.
LIFE_EVENTS_MAX_PER_DAY = max(0, min(4, int(os.getenv("LIFE_EVENTS_MAX_PER_DAY", "4"))))
LIFE_EVENTS_SCAN_MINUTES = max(10, min(120, int(os.getenv("LIFE_EVENTS_SCAN_MINUTES", "20"))))
# Only users active within this window get life events (reward showing up, not
# chasing the churned — that path is _proactive/retention).
# V3.167.0: 7 days cut off every man who came back on day 8-30; the window now
# matches the month the funnel is measured on.
LIFE_EVENTS_ACTIVE_WINDOW_DAYS = max(1, int(os.getenv("LIFE_EVENTS_ACTIVE_WINDOW_DAYS", "30")))
# V3.151.0: owner ТЗ (Часть 1, п.1) — «жёлтый цветок» must never cut into a live
# dialog. A life event is a return push, so it waits for this many hours of HIS
# own silence first. V3.167.0 (owner «возвращаем»): 4–12 hours was a second
# visit, not a follow-up — two hours of silence is enough to be alone.
LIFE_EVENTS_SILENCE_HOURS = max(1, min(24, int(os.getenv("LIFE_EVENTS_SILENCE_HOURS", "2"))))
# V3.167.0: a man younger than 72 hours is the one the funnel is actually about
# — for him the rail runs hotter: 1.5 hours of silence, up to four moments a
# day. Older accounts keep the calm profile above.
LIFE_EVENTS_YOUNG_ACCOUNT_HOURS = max(1, int(os.getenv("LIFE_EVENTS_YOUNG_ACCOUNT_HOURS", "72")))
LIFE_EVENTS_YOUNG_SILENCE_HOURS = max(0.5, min(24, float(os.getenv("LIFE_EVENTS_YOUNG_SILENCE_HOURS", "1.5"))))
LIFE_EVENTS_YOUNG_MAX_PER_DAY = max(1, min(4, int(os.getenv("LIFE_EVENTS_YOUNG_MAX_PER_DAY", "4"))))
# Never write during the user's local quiet hours [start, end) (wrap-aware).
# V3.168 (ТЗ блок 2): 248 of 385 holds were «ночь» on a 23→7 window read from the
# DB-default UTC. The window is now 01→08 on HIS clock (Moscow when he never set one).
LIFE_EVENTS_QUIET_START_HOUR = max(0, min(23, int(os.getenv("LIFE_EVENTS_QUIET_START_HOUR", "1"))))
LIFE_EVENTS_QUIET_END_HOUR = max(0, min(23, int(os.getenv("LIFE_EVENTS_QUIET_END_HOUR", "8"))))
# Accounts that never set a timezone carry the DB default 'UTC'; read them on
# this clock instead (empty string = keep UTC).
PUSH_TZ_FALLBACK = os.getenv("PUSH_TZ_FALLBACK", "Europe/Moscow").strip()
# A man younger than this gets ONE night push on the life rail (flag NEW_USER_NIGHT_PUSH).
NEW_USER_NIGHT_PUSH = os.getenv("NEW_USER_NIGHT_PUSH", "1").strip().lower() in {"1", "true", "yes", "on"}
NEW_USER_NIGHT_PASS_HOURS = max(1, int(os.getenv("NEW_USER_NIGHT_PASS_HOURS", "72")))
# Accounts under this age: life budget 4 and no burst-window spacing (first day is the funnel).
NEW_USER_PRIORITY_HOURS = max(0, int(os.getenv("NEW_USER_PRIORITY_HOURS", "24")))
NEW_USER_FIRST_EVENT_HOURS = max(1, int(os.getenv("NEW_USER_FIRST_EVENT_HOURS", "6")))
# Per-rail ignore mute: 3 unanswered pushes in a row mute THAT rail; his reply unmutes all.
RAIL_MUTE_HOURS = max(1, int(os.getenv("RAIL_MUTE_HOURS", "48")))
# V3.168 (блок 8): ceiling of the src_tagio_b share of new traffic (config only;
# the landing redirect is not wired in this release).
TAGIO_SHARE_CAP = max(0.0, min(1.0, float(os.getenv("TAGIO_SHARE_CAP", "0.35"))))
RAIL_MUTE_AFTER = max(1, int(os.getenv("RAIL_MUTE_AFTER", "3")))
RAIL_MUTE_ENABLED = os.getenv("RAIL_MUTE_ENABLED", "1").strip().lower() in {"1", "true", "yes", "on"}
# V3.167.4 #173 (владелец ТЗ §6): сколько её «жёлтых цветов» он ещё готов
# накопить, не ответив. Четвёртый неотвеченный читается как рассылка, и после
# него он перестаёт открывать пуши вообще — рельса встаёт и ждёт его реплики.
LIFE_EVENTS_UNANSWERED_MAX = max(1, min(5, int(os.getenv("LIFE_EVENTS_UNANSWERED_MAX", "3"))))
# А старше трёх суток его прошлые строки уже не догоняются по одной: при
# возврате он получает одну сводку вместо трёх смс задним числом.
LIFE_EVENTS_DIGEST_AFTER_HOURS = max(24, int(os.getenv("LIFE_EVENTS_DIGEST_AFTER_HOURS", "72")))
# V3.167.4 #173: лестница замолкания — сутки мягко, двое «сцена остывает» +
# чипсы, трое эмоциональная реакция, семеро подарок и факт. Ступени в часах,
# их можно переставить одним env: шаг считается по его молчанию, а не по тому,
# сколько раз мы уже написали.
SILENCE_LADDER_HOURS = tuple(int(h) for h in os.getenv("SILENCE_LADDER_HOURS", "24,48,72,168").split(",") if h.strip())
# Probability of attaching a pool photo to a life moment (0 disables).
# V3.167.4 (владелец ТЗ §4): «её день» без кадра выглядит пересказом — кадров
# стало больше (0.35), но ровно на столько, сколько выдерживает общий кап
# бесплатных кадров ниже: кадр из пула это $0, а не новая генерация.
LIFE_EVENTS_PHOTO_CHANCE = max(0.0, min(1.0, float(os.getenv("LIFE_EVENTS_PHOTO_CHANCE", "0.35"))))
# V3.167.4: «факт из памяти почти всегда» — её момент дня цепляется за то, что
# он уже рассказывал, а не за анкету. 0.9 оставляет немного места для совсем
# свежих аккаунтов, где вспоминать ещё нечего.
LIFE_EVENTS_MEMORY_CHANCE = max(0.0, min(1.0, float(os.getenv("LIFE_EVENTS_MEMORY_CHANCE", "0.9"))))

# V3.159.0: диета пушей (дамп 13.11). Ночное окно берём то же, что и у «жизни
# без тебя», — PUSH не плодим константами; считается только пауза между
# первыми сообщениями: сколько их влезло в одно окно и сколько всего в сутки.
PUSH_SPACING_WINDOW_MINUTES = max(0, min(360, int(os.getenv("PUSH_SPACING_WINDOW_MINUTES", "90"))))
PUSH_MAX_IN_WINDOW = max(0, min(5, int(os.getenv("PUSH_MAX_IN_WINDOW", "3"))))
# V3.162.0: owner — «два пуша всего в день, не надо вот эти остальные херачить».
# V3.167.0 (owner 16.11 «разрешаю по пушам»): the day stops being ONE bucket.
# Counting everything together is what made «жизнь без тебя» eat the budget and
# strangle her morning and evening line — so every rail family now spends its
# own money: PUSH_MAX_PER_DAY is the marketing rails, the rituals and the
# scenario card have their own caps, and the life budget stays
# LIFE_EVENTS_MAX_PER_DAY (one knob, not a second copy of it).
PUSH_MAX_PER_DAY = max(0, min(5, int(os.getenv("PUSH_MAX_PER_DAY", "2"))))
# V3.168 (ТЗ блок 1): one env line for every rail's daily money.
_RAIL_BUDGET_DEFAULT = {"life": 4, "silence": 2, "ritual": 3, "scenario": 1, "marketing": 2, "default": 1}
def _parse_rail_budget(raw: str) -> dict:
    out = dict(_RAIL_BUDGET_DEFAULT)
    for part in (raw or "").split(","):
        name, _, val = part.partition(":")
        name = name.strip().lower()
        if name in out and val.strip().isdigit():
            out[name] = max(0, min(9, int(val.strip())))
    return out
PUSH_RAIL_BUDGET = _parse_rail_budget(os.getenv("PUSH_RAIL_BUDGET", ""))
# Rails that never spend the burst window (clock-anchored lines).
PUSH_RAIL_SPACING_EXEMPT = tuple(x.strip().lower() for x in os.getenv("PUSH_RAIL_SPACING_EXEMPT", "ritual").split(",") if x.strip())
RITUAL_BUDGET_PER_DAY = max(0, min(5, int(os.getenv("RITUAL_BUDGET_PER_DAY", "2"))))
SCENARIO_BUDGET_PER_DAY = max(0, min(5, int(os.getenv("SCENARIO_BUDGET_PER_DAY", "1"))))
# V3.162.0: the marketing rails went dark (owner review of the 13.11 dump).
# V3.167.0 (owner 16.11 «разрешаю по пушам»): they come back, but one by one —
# the 13.11 dump only condemned the noise rails (compatibility forecast «это
# бред», «что нового», random gifts, «останешься?»), and switching the master
# flag alone would have dragged those in with the retention rails that were
# never given a chance. PUSH_RAILS names what may start a conversation;
# MARKETING_PUSH_ENABLED stays as the kill switch: false = nothing but her two
# ritual lines, whatever the list says.
MARKETING_PUSH_ENABLED = os.getenv("MARKETING_PUSH_ENABLED", "true").strip().lower() in ("1", "true", "yes", "on")
# V3.167.12 (владелец 16.11: «пусть чаще всем пользователям приходит предложение
# оплаты»): обе очереди офферов были темны не потому, что их осудил дамп, а
# потому, что их ни разу не включали. first_offer = карточка в первые 72 часа,
# heavy_offer = честное предложение тем, кто уже переписывается. Обе теперь
# проходят через её же диету пушей (services/push_governor), поэтому «два пуша
# в сутки» и тишина с 23 до 7 на них действуют так же, как на остальное.
PUSH_RAILS_DEFAULT = ('life_events,rituals,proactive,day1_hook,daily_gift,scenario_cards,first_minutes,'
                      'first_offer,heavy_offer,renewal_care,paid_day1,trial_followup,d1_return')
PUSH_RAILS = {r.strip().lower() for r in os.getenv("PUSH_RAILS", PUSH_RAILS_DEFAULT).split(',') if r.strip()}


def push_rail_on(name: str) -> bool:
    """Is this scheduler rail named in PUSH_RAILS? Rituals are gated by the
    list alone; MARKETING_PUSH_ENABLED stays the master switch of everything
    that was dark since V3.162.0, so flipping it off never silences her morning
    and evening line — that one is his, not the marketings'."""
    return str(name or '').strip().lower() in PUSH_RAILS

# V3.156.0: owner ТЗ (Фогель) — «Живые ситуации» + спон-фото. Her day keeps the
# life-event rail, but now and then the moment ends on a photo she is about to
# send from where she actually is. The picture is rendered ONLY after he pays:
# V3.116.14: owner cut it to 200 🍑 (2 = 200 🍑); was 400 🍑. Earlier owner override
# of the ТЗ figure (the paper said 100 🍑): «спон фото за 400 персиков».
LIVE_SITUATION_PEACH_COST = max(1, int(float(os.getenv("LIVE_SITUATION_PEACH_COST", "2")) * PEACH_SCALE))
LIVE_SITUATIONS_ENABLED = os.getenv("LIVE_SITUATIONS_ENABLED", "true").strip().lower() in {"1", "true", "yes", "on"}
# Teasers per pair per day, and the closeness from which she dares to offer a
# live photo at all (below that he would get a striptease from a stranger).
LIVE_SITUATION_MAX_PER_DAY = max(0, min(4, int(os.getenv("LIVE_SITUATION_MAX_PER_DAY", "2"))))
LIVE_SITUATION_MIN_LEVEL = max(1, min(10, int(os.getenv("LIVE_SITUATION_MIN_LEVEL", "4"))))

# V3.157.0: owner ТЗ (Фогель, Модуль 6) — «Трофеи Страсти». Six fantasies the
# two of them have actually lived through, shown as a row of open/locked slots
# on her card. Nothing here costs a token until he taps an open slot, so the
# whole album rides on one switch.
TROPHIES_ENABLED = os.getenv("TROPHIES_ENABLED", "true").strip().lower() in {"1", "true", "yes", "on"}

# V3.19.0: personal character constructor — one-time Stars payment that builds
# a private chat persona (appearance + personality + relationship role) with a
# generated avatar. Optional user face photo enables face-swap identity.
CONSTRUCTOR_COST_STARS = max(1, int(os.getenv("CONSTRUCTOR_COST_STARS", "50")))
# V3.44.2 → V3.44.22 → V3.45.28: creating a character always costs peaches.
# The «public is free» perk is retired — every avatar is drawn on our GPU bill,
# so a flat peach price funds it and throttles spam. Publishing to the
# «Сообщество» витрина is a separate step (moderation comes next release).
CONSTRUCTOR_COST_PEACHES = _peach_env("CONSTRUCTOR_COST_PEACHES", 3)
# V3.61.0: the owner dropped creation to 3 🍑 to grow the community catalogue.
# V3.59.6: changing a girl's relationship status on her page (owner: «за персики»).
# V3.116.10: «🎭 Роль · 100 🍑» — one price for a status or character change in the role sheet
MARITAL_CHANGE_PEACHES = _peach_env("MARITAL_CHANGE_PEACHES", 1, 0)
ROLE_CHANGE_PEACHES = MARITAL_CHANGE_PEACHES
# V3.27.0: ruble side of the shop (FreeKassa): character constructor price,
# token price/pack (1 token = TOKEN_PRICE_RUB) and the animation token cost.
CONSTRUCTOR_COST_RUB = max(1, int(os.getenv("CONSTRUCTOR_COST_RUB", "200")))
TOKEN_PRICE_RUB = max(1, int(os.getenv("TOKEN_PRICE_RUB", "10")))
TOKEN_PACK_SIZE = max(1, int(os.getenv("TOKEN_PACK_SIZE", "5")))
VIDEO_TOKEN_COST = max(1, int(os.getenv("VIDEO_TOKEN_COST", "5")))
# V3.30.0: cosplay photoshoot price in tokens (costume picker in photo menu).
COSPLAY_TOKEN_COST = max(1, int(os.getenv("COSPLAY_TOKEN_COST", "10")))

# V3.36.0: fiat equivalents next to every Stars price (owner request:
# «напротив каждой цены звездочек добавь цену в рублях и долларах»).
# Premium and the constructor reuse their REAL charges — the card prices
# FreeKassa actually bills (rub + the $8 price tag since V3.55.0); every
# other product shows the ladder below, which is roughly what the Stars
# themselves cost to top up inside Telegram. Dollars are round marketing
# numbers, not FX quotes.
STARS_FIAT_RUB: dict[int, int] = {
    5: 15, 10: 25, 15: 39, 20: 49, 25: 59, 30: 69, 40: 89, 50: 99,
}
STARS_FIAT_USD: dict[int, float] = {
    5: 0.2, 10: 0.3, 15: 0.5, 20: 0.6, 25: 0.75, 30: 0.85, 40: 1.0, 50: 1.2,
}
# The monthly plan's dollars are PREMIUM_PRICE_USD (display-only since the
# FreeKassa multi-currency kassa retired); the week has no USD price tag.
PREMIUM_WEEKLY_PRICE_USD = float(os.getenv("PREMIUM_WEEKLY_PRICE_USD", "1.5"))
CONSTRUCTOR_PRICE_USD = float(os.getenv("CONSTRUCTOR_PRICE_USD", "2.5"))


def usd_str(value: float) -> str:
    """'$6' / '$1.5' / '$0.75' — dollars without trailing zeros."""
    return '$' + f'{value:g}'


def fiat_values(stars: int) -> tuple[int | None, float | None]:
    """Ladder (rub, usd) for a star count — None when no pretty number exists."""
    return STARS_FIAT_RUB.get(stars), STARS_FIAT_USD.get(stars)


def fiat_suffix(stars: int, rub: int | None = None, usd: float | None = None,
                rub_enabled: bool = True) -> str:
    """' · 59 ₽ · $0.75' — the fiat line shown next to a Stars price.

    Explicit ``rub``/``usd`` override the ladder (premium and the constructor
    pass their real card prices); ``rub_enabled=False`` hides only the rub
    part — a real charge that is currently off; the dollar equivalent still
    shows. Star counts outside the ladder fall back to ~2 ₽ / ~$0.024 per Star.
    """
    if rub is None:
        rub = STARS_FIAT_RUB.get(stars)
        if rub is None:
            rub = max(1, stars * 2)
    if usd is None:
        usd = STARS_FIAT_USD.get(stars)
        if usd is None:
            usd = round(stars * 0.024, 2)
    parts = []
    if rub_enabled:
        parts.append(f'{rub} ₽')
    parts.append(usd_str(usd))
    return ' · ' + ' · '.join(parts)

# V3.19.0: vision reactions — the character comments on photos users send in
# chat (selfies, pets, food, gym...) via the multimodal chat provider.
# V3.57.4: the owner removed the ability to send a photo to the character, so the
# whole reaction path is off by default — it gates BOTH the bot chat and the Mini
# App endpoint (/webapp/api/chat/photo). Set PHOTO_REACTION_ENABLED=true to revive.
# V3.96.0: the owner asked for the 📎 back — on by default again. She only SEES
# the photo (Gemini vision) and answers in text; his photo is never edited,
# animated or sent to any image engine.
PHOTO_REACTION_ENABLED = os.getenv("PHOTO_REACTION_ENABLED", "true").strip().lower() in {"1", "true", "yes", "on"}
PHOTO_REACTION_COOLDOWN_SECONDS = max(0, int(os.getenv("PHOTO_REACTION_COOLDOWN_SECONDS", "15")))

# Referral & first-start "wow" bonuses. Both sides receive photo credits.
# 0 disables a bonus.
# V3.80.0: owner — 1 000 🍑 to both sides (env stays in old peaches: 10 × 100),
# paid only once the friend has written REFERRAL_QUALIFY_MESSAGES real messages
# (the daily-missions rule: two words, six letters, no repeats), so a fake
# account opened for the bonus earns nothing.
REFERRAL_REFERRER_CREDITS = _peach_env("REFERRAL_REFERRER_CREDITS", 10, 0)
REFERRAL_INVITEE_CREDITS = _peach_env("REFERRAL_INVITEE_CREDITS", 10, 0)
# V3.116.84: owner — «пригласившему одно фото»: the bonus peaches do not pay renders, so the inviter also gets
# one chat photo in the bought wallet per friend who qualifies (0 = off).
REFERRAL_REFERRER_PHOTOS = max(0, int(os.getenv("REFERRAL_REFERRER_PHOTOS", "1")))
# Owner: no more than 5 invite photos a calendar month (fake friends writing five lines cost real renders).
REFERRAL_PHOTO_MONTHLY_CAP = max(0, int(os.getenv("REFERRAL_PHOTO_MONTHLY_CAP", "5")))
if not REFERRAL_PHOTO_MONTHLY_CAP:
    REFERRAL_REFERRER_PHOTOS = 0
# V3.84.0: owner — a friend counts after 5 real messages (was 10).
REFERRAL_QUALIFY_MESSAGES = max(1, int(os.getenv("REFERRAL_QUALIFY_MESSAGES", "5")))
FIRST_START_BONUS_CREDITS = _peach_env("FIRST_START_BONUS_CREDITS", 2, 0)
# A short Premium taste granted to brand-new users so they can sample premium
# photo routes on day one. 0 disables. Days, not stars.
FIRST_START_PREMIUM_TRIAL_DAYS = int(os.getenv("FIRST_START_PREMIUM_TRIAL_DAYS", "0"))

# V3.55.5: daily streak gift — days 1..6 pay DAY_AMOUNT, every JACKPOT_DAY-th
# day pays JACKPOT_AMOUNT (cycle restarts after it). A missed day resets the
# streak to 1. If the balance is at or above BALANCE_CAP the grant is skipped
# WITHOUT consuming the day (the user spends, then claims). Day boundary is
# 03:00 MSK == 00:00 UTC (no DST), so key = now_utc.date().
# PROMO_MAX_CREDITS caps the nominal
# of an admin-created promo code (no Premium-day grants on this rail).
DAILY_GIFT_ENABLED = os.getenv("DAILY_GIFT_ENABLED", "0") == "1"
DAILY_GIFT_DAY_AMOUNT = _peach_env("DAILY_GIFT_DAY_AMOUNT", 1, 0)
DAILY_GIFT_JACKPOT_DAY = int(os.getenv("DAILY_GIFT_JACKPOT_DAY", "7"))
DAILY_GIFT_JACKPOT_AMOUNT = _peach_env("DAILY_GIFT_JACKPOT_AMOUNT", 3, 0)
DAILY_GIFT_BALANCE_CAP = _peach_env("DAILY_GIFT_BALANCE_CAP", 15, 0)
# V3.167.4: owner 16.11 — «включи награду за серию… пусть будет серия по 50
# персиков в сутки. Он зашёл, написал пять сообщений и получил 50 персиков».
# Одно правило без кнопки: пять его сообщений за московские сутки (счётчик
# services/daily_limit + services/series_reward) = SERIES_REWARD_PEACHES в
# тот же кошелёк, что у заданий. Старая рельса 🎁 выше остаётся выключенной:
# две награды за один и тот же день владельцу не нужны.
SERIES_REWARD_ENABLED = os.getenv("SERIES_REWARD_ENABLED", "1") == "1"
SERIES_REWARD_PEACHES = max(1, int(float(os.getenv("SERIES_REWARD_PEACHES", "50"))))
SERIES_REWARD_MIN_MESSAGES = max(1, int(os.getenv("SERIES_REWARD_MIN_MESSAGES", "5")))
# Владелец ТЗ §5: пропущенный день не должен убивать серию в ноль — раз в
# неделю день сам собой «замораживается», серия продолжает расти. 0 выключает
# заморозку: пропуск, как раньше, начинает серию заново.
SERIES_FREEZE_PER_WEEK = max(0, int(os.getenv("SERIES_FREEZE_PER_WEEK", "1")))
# V3.167.5 §9 (владелец ТЗ): «D1/D7 считать по когорте „дошёл до 12+“, отдельно
# от бленда». Порог активации — не награда, а измерение: у владельца 354 аккаунта
# из 711 не написали ни разу, и в общем знаменателе её день тонет в тех, кто
# ничего не начал. На награду за серию это не влияет — там свои 5 (SERIES_REWARD_MIN_MESSAGES).
ACTIVATION_MIN_MESSAGES = max(1, int(os.getenv("ACTIVATION_MIN_MESSAGES", "12")))
PROMO_MAX_CREDITS = _peach_env("PROMO_MAX_CREDITS", 20, 0)
# V3.55.5: полка welcome — сеется на старте, чтобы новых юзеров хватало на
# самое дешёвое платное действие: копилка стрика 15 🍑 + 5 🍑 за код = 20 🍑
# студийного видео. Отключается PROMO_WELCOME_ENABLED=0.
PROMO_WELCOME_ENABLED = os.getenv("PROMO_WELCOME_ENABLED", "1") == "1"
PROMO_WELCOME_CODE = (os.getenv("PROMO_WELCOME_CODE", "ANNA5").strip().upper() or "ANNA5")
PROMO_WELCOME_CREDITS = max(PEACH_SCALE, min(PROMO_MAX_CREDITS, _peach_env("PROMO_WELCOME_CREDITS", 5)))
PROMO_WELCOME_CAP = max(0, int(os.getenv("PROMO_WELCOME_CAP", "1000")))

# V3.37.0: the affiliate (partner) program — money commission with every
# purchase a referred user ever makes, paid out on request. The percent and
# the payout threshold are env-tunable so the owner can run promos.
PARTNER_ENABLED = os.getenv("PARTNER_ENABLED", "1") == "1"
REFERRAL_COMMISSION_PCT = float(os.getenv("REFERRAL_COMMISSION_PCT", "30"))
PARTNER_MIN_PAYOUT_RUB = int(os.getenv("PARTNER_MIN_PAYOUT_RUB", "500"))
# V3.47.0: referral bonus tiers — a one-time reward the moment a referrer
# crosses an invite count. Format "count:credits:premium_days,..." So 3 invites
# → +10 🍑; 10 → +30 🍑 and 7 days Premium; 25 → +100 🍑 and 30 days Premium.
# Each tier is granted at most once per user (guarded by a marker event). Empty
# string disables the whole ladder.
# V3.84.0: owner — 5 friends who each wrote 5 real messages → 1 day Premium.
REFERRAL_BONUS_TIERS_RAW = os.getenv(
    "REFERRAL_BONUS_TIERS", "3:10:0,5:0:1,10:30:7,25:100:30").strip()


def _parse_referral_tiers(raw: str) -> list[tuple[int, int, int]]:
    tiers: list[tuple[int, int, int]] = []
    for chunk in raw.split(","):
        parts = chunk.strip().split(":")
        if len(parts) != 3:
            continue
        try:
            # V3.65.0: the credits field stays in old peaches in the env.
            tiers.append((int(parts[0]), int(parts[1]) * PEACH_SCALE, int(parts[2])))
        except (TypeError, ValueError):
            continue
    return sorted(tiers, key=lambda t: t[0])


REFERRAL_BONUS_TIERS = _parse_referral_tiers(REFERRAL_BONUS_TIERS_RAW)
# V3.43.0: support moved to a DEDICATED bot the owner reads personally
# (@Anna67901support_bot). Only the public username is configured here — the
# support bot's token never belongs in this service. «Поддержка» buttons hand
# the user a t.me link to it instead of arming an in-bot ticket.
SUPPORT_BOT_USERNAME = os.getenv("SUPPORT_BOT_USERNAME", "Anna67901support_bot").strip().lstrip('@')
# V3.44.21: THIS bot's own public @username (optional). /diagnostics shows it,
# and the Platega payment redirects fall back to a t.me deep link when
# PUBLIC_BASE_URL is not set. Empty default keeps every consumer optional.
# V3.116.37: the owner made the collectible @Anna_AI_Chat_app the active username (the old @Anna67901_bot still
# resolves, so every link already out there keeps working); new links use the pretty one.
BOT_USERNAME = os.getenv("BOT_USERNAME", "Anna_AI_Chat_app").strip().lstrip('@')
# V3.43.3: the support bot lives in this process too — when the (rotated)
# token is set in the host env, a second aiogram bot polls it, answers /start
# with SUPPORT_WELCOME_TEXT and forwards every appeal to the admins. The
# token stays in env only, exactly like TELEGRAM_TOKEN — never in the repo.
SUPPORT_BOT_TOKEN = os.getenv("SUPPORT_BOT_TOKEN", "").strip()
SUPPORT_WELCOME_TEXT = os.getenv(
    "SUPPORT_WELCOME_TEXT",
    # V3.90.0: the welcome sits above a menu of ready answers now.
    "Привет! Это поддержка Анны 💌\n\n"
    "Выбери вопрос ниже — на частые отвечаем сразу. Если твоего вопроса нет, "
    "просто напиши сообщение (можно со скриншотом), и менеджер ответит прямо здесь.",
).strip()
# V3.43.0: «Бесплатные 🍑 за подписку на канал» — the owner's channel and the
# one-time peach bonus for being a member (checked via getChatMember).
# V3.55.0: owner repriced the funnel hook 30 → 20 🍑 (a 10🍑 picture/video is
# now exactly two subscriptions deep, so the free taste stays generous without
# giving away a full render per sign-up).
CHANNEL_SUBSCRIBE_USERNAME = os.getenv("CHANNEL_SUBSCRIBE_USERNAME", "Anna634212").strip().lstrip('@')
CHANNEL_SUBSCRIBE_BONUS_CREDITS = _peach_env("CHANNEL_SUBSCRIBE_BONUS_CREDITS", 20, 0)
# V3.68.0: the bonus lands only after the user stayed subscribed this many days.
CHANNEL_BONUS_HOLD_DAYS = max(0, int(os.getenv("CHANNEL_BONUS_HOLD_DAYS", "3")))
# V3.43.0: how long a Telegram WebApp initData stays acceptable. The 24h
# default broke users who reopen the Mini App from the client's recents —
# the hash is still verified, only the replay window is wider now.
WEBAPP_INIT_DATA_MAX_AGE = int(os.getenv("WEBAPP_INIT_DATA_MAX_AGE", "604800"))
# Shown in the partner FAQ — the payout rails the owner actually supports.
PARTNER_PAYOUT_METHODS = os.getenv("PARTNER_PAYOUT_METHODS", "карта РФ, СБП, крипта (USDT)")

# Video animation guardrails.
VIDEO_PROGRESS_NOTIFY_SECONDS = float(os.getenv("VIDEO_PROGRESS_NOTIFY_SECONDS", "45"))
VIDEO_STATUS_TEXT = os.getenv("VIDEO_STATUS_TEXT", "🎬 видео создаётся, обычно это занимает 1–3 минуты. я напишу, как будет готово — или верну Stars, если что-то пойдёт не так.")

# Commercial guardrails. 0 disables a guard; set real values in Railway for beta.
DAILY_IMAGE_BUDGET_USD = float(os.getenv("DAILY_IMAGE_BUDGET_USD", "0"))
MONTHLY_IMAGE_BUDGET_USD = float(os.getenv("MONTHLY_IMAGE_BUDGET_USD", "0"))
PHOTO_PROGRESS_MESSAGE_DELAY_SECONDS = float(os.getenv("PHOTO_PROGRESS_MESSAGE_DELAY_SECONDS", "18"))

# Free multimodal moderation guard for pre-generated library uploads.
# It blocks photos flagged as sexual before their Telegram file_id is saved.
# Moderation: disabled by default when OpenAI key is absent.
LIBRARY_MODERATION_ENABLED = (
    os.getenv("LIBRARY_MODERATION_ENABLED", "true").strip().lower() not in {"0", "false", "no", "off"}
    and bool(AI_KEY)
)
LIBRARY_MODERATION_MODEL = os.getenv("LIBRARY_MODERATION_MODEL", "omni-moderation-latest").strip()

# Streak reward credits granted once when a streak reaches a milestone.
# Keys are the streak day count; values are bonus photo credits.
STREAK_REWARDS = {
    3: _peach_env('STREAK_REWARD_3', 1, 0),
    7: _peach_env('STREAK_REWARD_7', 2, 0),
    14: _peach_env('STREAK_REWARD_14', 3, 0),
    30: _peach_env('STREAK_REWARD_30', 5, 0),
}

# Voice: use OpenAI TTS/Whisper only if key is present; otherwise edge-tts + Gemini STT.
TTS_API_KEY = (os.getenv("TTS_API_KEY") or AI_KEY).strip()
TTS_MODEL = os.getenv("TTS_MODEL", "tts-1")
TTS_VOICE = os.getenv("TTS_VOICE", "nova")
OPENAI_VOICE_AVAILABLE = bool(TTS_API_KEY)

PROACTIVE_MIN_HOURS = int(os.getenv("PROACTIVE_MIN_HOURS", "48"))
DEFAULT_TIMEZONE = os.getenv("DEFAULT_TIMEZONE", "UTC")

# Language → timezone defaults for users who haven't set /timezone explicitly.
# Prevents Russian speakers from getting UTC-based greetings and late alarms.
LANG_TZ_DEFAULTS = {
    'ru': 'Europe/Moscow',
    'uk': 'Europe/Kyiv',
    'be': 'Europe/Moscow',
    'kk': 'Asia/Almaty',
    'en': 'America/New_York',
    'es': 'Europe/Madrid',
    'de': 'Europe/Berlin',
    'fr': 'Europe/Paris',
    'it': 'Europe/Rome',
    'pt': 'Europe/Lisbon',
    'zh': 'Asia/Shanghai',
    'ja': 'Asia/Tokyo',
    'ko': 'Asia/Seoul',
}
# ── Telegram Wallet Pay (crypto + card on-ramp through Wallet) ────────────
WALLET_PAY_TOKEN = os.getenv("WALLET_PAY_TOKEN", "").strip()
WALLET_PAY_ENABLED = bool(WALLET_PAY_TOKEN)
WALLET_PAY_API_URL = os.getenv("WALLET_PAY_API_URL", "https://pay.wallet.tg/wpay").strip().rstrip("/")
WALLET_PAY_WEBHOOK_URL = os.getenv("WALLET_PAY_WEBHOOK_URL", "").strip()
WALLET_PAY_TIMEOUT_SECONDS = max(10, min(120, int(os.getenv("WALLET_PAY_TIMEOUT_SECONDS", "30"))))
# Fallback conversion: 1 Star ≈ 0.02 USD, used to show fiat price in Wallet Pay invoices.
STARS_TO_USD = float(os.getenv("STARS_TO_USD", "0.02"))

# ── Support-the-project donation (CloudTips) ────────────────────────────
# V3.31.3: an optional donation link shown to every new user right after the
# welcome, then reminded to active users about once a week. The owner can
# change the link or switch the weekly reminder off via Railway env vars.
DONATION_LINK = os.getenv("DONATION_LINK", "https://pay.cloudtips.ru/p/7afc7b16").strip()
# V3.44.22: the «Поддержать проект» button opens an in-bot amount chooser and
# pays through Platega; the CloudTips link stays as the fallback button shown
# while Platega is disabled.
DONATION_AMOUNTS_RUB = tuple(
    max(1, int(x)) for x in os.getenv("DONATION_AMOUNTS_RUB", "50,100,500").replace(" ", "").split(",")
    if x.strip().isdigit()
) or (50, 100, 500)
DONATION_REMINDER_ENABLED = os.getenv("DONATION_REMINDER_ENABLED", "true").strip().lower() in {"1", "true", "yes", "on"}
DONATION_REMINDER_INTERVAL_DAYS = max(1, int(os.getenv("DONATION_REMINDER_INTERVAL_DAYS", "7")))
DONATION_REMINDER_ACTIVE_DAYS = max(1, int(os.getenv("DONATION_REMINDER_ACTIVE_DAYS", "30")))

ADMIN_TELEGRAM_IDS = {int(x.strip()) for x in os.getenv("ADMIN_TELEGRAM_IDS", "").split(",") if x.strip().isdigit()}
# V3.72.8: the master TZ calls the same set ADMIN_IDS (limits, peach costs, wall checks are bypassed for it).
ADMIN_IDS = ADMIN_TELEGRAM_IDS

if not TELEGRAM_TOKEN:
    raise RuntimeError("TELEGRAM_TOKEN is not configured")
_has_llm = bool(MINIMAX_API_KEY or GEMINI_API_KEY or AI_KEY)
if not _has_llm:
    raise RuntimeError(
        "No LLM provider configured. Set MINIMAX_API_KEY."
    )
if not MINIMAX_API_KEY:
    print(
        'CONFIG WARNING: MINIMAX_API_KEY is empty - she has nobody to answer with, '
        'every chat turn falls back to the neutral «связь подвисла» line',
        flush=True,
    )

# V3.71.6: blurred in-chat photo (29 ₽ / 1 peach) and the 15-minute 149 ₽ offer
# right after «Без цензуры».
BLUR_TEASE_ENABLED = os.getenv("BLUR_TEASE_ENABLED", "true").strip().lower() not in ("0", "false", "no", "off")
BLUR_TEASE_RUB = int(os.getenv("BLUR_TEASE_RUB", "29"))
# V3.116.84: owner — abroad the frame is paid in Stars or crypto (the same money as the 29 ₽ card / SBP link).
BLUR_TEASE_STARS = max(1, int(os.getenv("BLUR_TEASE_STARS", "15")))
# displayed peaches (photo_credits units). V3.80.0: owner — «цена строго 200 🍑».
BLUR_TEASE_PEACHES = int(os.getenv("BLUR_TEASE_PEACHES", "200"))
BLUR_TEASE_MIN_MESSAGES = int(os.getenv("BLUR_TEASE_MIN_MESSAGES", "6"))
BLUR_TEASE_COOLDOWN_HOURS = int(os.getenv("BLUR_TEASE_COOLDOWN_HOURS", "24"))
BLUR_TEASE_RADIUS = int(os.getenv("BLUR_TEASE_RADIUS", "28"))
UNCENSORED_OTO_ENABLED = os.getenv("UNCENSORED_OTO_ENABLED", "true").strip().lower() not in ("0", "false", "no", "off")
UNCENSORED_OTO_RUB = int(os.getenv("UNCENSORED_OTO_RUB", "149"))
UNCENSORED_OTO_DAYS = int(os.getenv("UNCENSORED_OTO_DAYS", "7"))
UNCENSORED_OTO_PHOTOS = int(os.getenv("UNCENSORED_OTO_PHOTOS", "5"))
UNCENSORED_OTO_MINUTES = int(os.getenv("UNCENSORED_OTO_MINUTES", "15"))
# V3.116.58 (owner): abroad the same 15-minute package is paid in Stars or crypto.
UNCENSORED_OTO_STARS = max(1, int(os.getenv("UNCENSORED_OTO_STARS", "100")))
# V3.114.0: offended/angry no longer refuses hot frames — she does it with a grumpy face (owner ТЗ). 1 = old refusal.
MOOD_BLOCKS_PHOTOS = os.getenv("MOOD_BLOCKS_PHOTOS", "0").strip().lower() in ("1", "true", "yes", "on")
# V3.116.67: + Адель, Николь. V3.116.0: heroines tagged NEW in the catalog (shown first under the girl of the day); V3.116.20: + Жанна; V3.116.43: + Стася; V3.116.45: + Мирра
NEW_HEROINE_IDS = frozenset(x.strip() for x in os.getenv("NEW_HEROINE_IDS", "adel_01,nicole_01,mirra_01,stasya_01,zhanna_01,esenia_01,dilara_01,olesya_01").split(",") if x.strip())

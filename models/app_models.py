from datetime import datetime, timezone, date
from sqlalchemy import BigInteger, Boolean, Date, DateTime, Float, Integer, LargeBinary, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from .waifu_models import Base

def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    telegram_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    # V3.31.0: last seen @username so the owner can grant premium/tokens
    # manually by username (alternative off-bot payment flow). Auto-migrated.
    username: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    # V3.47.0: acquisition source captured from a ?start=src_<tag> deep link on
    # the user's first-ever /start (empty = organic). 'share:<uid>' when they
    # arrived from a friend's shared photo. Auto-migrated by services/db.py.
    source_tag: Mapped[str] = mapped_column(String(48), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    last_active_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, index=True)
    memory_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    timezone: Mapped[str] = mapped_column(String(64), default="UTC")
    voice_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    voice_style: Mapped[str] = mapped_column(String(32), default="nova")
    voice_anon_mode: Mapped[bool] = mapped_column(Boolean, default=False)
    proactive_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    appearance_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    photo_credits: Mapped[int] = mapped_column(Integer, default=0)
    # V3.123.0: free peaches (missions, channel, referrals) — wardrobe/dates only, never renders.
    bonus_peaches: Mapped[int] = mapped_column(Integer, default=0)
    # V3.167.1: owner — «на одно фото можно заработать»: когда купленных не
    # хватает, один «Раздеть» в сутки оплачивается заработанными персиками.
    # Хранит момент последнего такого кадра (nullable = ни разу). Auto-migrated
    # by services/db.py.
    bonus_photo_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    attention_points: Mapped[int] = mapped_column(Integer, default=0)
    streak_count: Mapped[int] = mapped_column(Integer, default=0)
    streak_last_date: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    # V3.167.4: владелец ТЗ §5 — «серия видна, пропуск её обнуляет, но не
    # уровень». Один пропущенный день в неделю закрывает заморозка (колонка
    # хранит неделю, в которой её уже потратили), со второго пропуска серия
    # начинается с единицы; близость пары и её незакрытая тема живут в других
    # таблицах и обнуления не видят. streak_reward_day — сутки, за которые
    # 50 🍑 уже выданы (services/series_reward). Auto-migrated by services/db.py.
    streak_freeze_week: Mapped[str | None] = mapped_column(String(16), nullable=True)
    streak_freeze_used_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    # V3.169: «Без цензуры» bought once (Stars or Platega); Premium has it without this
    uncensored_unlocked_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    # V3.116.10: «Без цензуры 18+» test drive — messages spent in the mode without the unlock / Premium (max 10)
    uncensored_trial_used: Mapped[int | None] = mapped_column(Integer, default=0, nullable=True)
    # V3.168 (блок 5/10): when her day first reached him (set once, by new_user_first_event)
    first_life_event_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    streak_reward_day: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    video_free_date: Mapped[str] = mapped_column(String(10), default="")
    video_free_used: Mapped[int] = mapped_column(Integer, default=0)
    # V3.20.0: the moment the one-time 24h premium discount window was opened
    # (nullable = never offered). Auto-migrated by services/db.py.
    discount_offered_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    # V3.44.16: when the day-1 "bonus wheel is waiting" hook was sent
    # (nullable = never). Auto-migrated by services/db.py.
    day1_hook_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    # V3.167.3: ТЗ §3 «вернуть первый ход» — момент, когда Mini App показал ему
    # её первую строку. Ставится один раз и больше не перезаписывается: сама
    # открывашка не приходит повторно. Auto-migrated by services/db.py.
    opening_shown_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    adult_confirmed: Mapped[bool] = mapped_column(Boolean, default=False)
    # V3.21.0: couple-layer UI pack (pet name, daily quest, rituals toggle,
    # celebrated anniversaries, onboarding tour). Auto-migrated by services/db.py.
    pet_name: Mapped[str | None] = mapped_column(String(64), nullable=True)
    quest_claimed_date: Mapped[str] = mapped_column(String(10), default="")
    tour_done: Mapped[bool] = mapped_column(Boolean, default=False)
    notify_rituals: Mapped[bool] = mapped_column(Boolean, default=True)
    anniversaries: Mapped[str] = mapped_column(String(64), default="")
    # V3.49.0: daily-task retention loop. ``quests_completed`` is the lifetime
    # count of claimed daily tasks — the currency that unlocks story quests on
    # the 5/10/15... ladder. ``quest_claims`` is a small JSON map
    # {"YYYY-MM-DD": ["key", ...]} of which of today's 2-3 tasks are already
    # done (the legacy single ``quest_claimed_date`` stays for old clients).
    # ``bonus_media_date`` throttles the ~20% spontaneous free-photo drop to
    # at most one per day. All auto-migrated by services/db.py.
    quests_completed: Mapped[int] = mapped_column(Integer, default=0)
    # V3.55.8: the 5-day claims map outgrew varchar(64) in Postgres
    # (StringDataRightTruncation killed every later quest claim of the day) —
    # the JSON needs Text. Type widened by services/db.py.
    quest_claims: Mapped[str] = mapped_column(Text, default="")
    bonus_media_date: Mapped[str] = mapped_column(String(10), default="")
    # V3.22.0: the chosen character survives restarts/redeploys. Empty = Anna.
    selected_character: Mapped[str] = mapped_column(String(64), default="")
    # V3.22.0: interface language ('ru'/'en'); empty = Russian (legacy).
    ui_lang: Mapped[str] = mapped_column(String(8), default="")
    # V3.117.0: the language she talks to him in ('' = not known yet, then
    # Russian): the last language he wrote in, or the one he picked in the
    # app settings. Auto-migrated by services/db.py.
    chat_lang: Mapped[str] = mapped_column(String(8), default="")
    # V3.27.0: ruble-shop balances — tokens for video animation (1 token =
    # TOKEN_PRICE_RUB) and one-time constructor credits bought via FreeKassa.
    token_balance: Mapped[int] = mapped_column(Integer, default=0)
    constructor_credit: Mapped[int] = mapped_column(Integer, default=0)
    # V3.31.3: last weekly "support the project" donation ping (nullable =
    # never pinged). Auto-migrated by services/db.py.
    last_donation_ping_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    # V3.37.0: the mode flag of the dialog. Auto-migrated.
    # Stays True when Premium lapses — the chat gate re-checks is_premium per
    # message, so the flag simply waits for the next subscription.
    spicy_mode: Mapped[bool] = mapped_column(Boolean, default=False)
    # V3.77.6: «Твой образ» — looks he bought for peaches (JSON list of ids) and the one he wears.
    # Auto-migrated by services/db.py; the active look rides in the passive-background block of the prompt.
    owned_looks: Mapped[str | None] = mapped_column(Text, nullable=True)
    active_look: Mapped[str | None] = mapped_column(String(32), nullable=True)
    # V3.166.2: the daily ceiling of ANY message (both modes, both platforms)
    # sits on the ACCOUNT, not on the dialog (the owner ruled the per-girl
    # counter out on 13 ноя). The day key is Moscow, so it rolls at midnight
    # MSK like the gift streak. Premium never reads it: his cap is off.
    # ``explicit_day``/``explicit_used`` of V3.165 counted explicit turns only —
    # nothing reads them any more, and a per-day counter is safe to leave
    # behind, so no destructive migration was run over them. Auto-migrated.
    chat_day: Mapped[date | None] = mapped_column(Date, nullable=True)
    chat_used: Mapped[int] = mapped_column(Integer, default=0)
    # V3.165.0: when the entry screen last rewrote the mode. A dialog with no
    # message newer than this shows one thin «режим изменён» line, and only until
    # he writes again. The history itself is never touched or reset.
    mode_set_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    # V3.45.0: фото «наедине» и «косплей» — лимиты и Hot Pass. Auto-migrated.
    private_photo_used: Mapped[int] = mapped_column(Integer, default=0)
    private_photo_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    cosplay_photo_used: Mapped[int] = mapped_column(Integer, default=0)
    cosplay_photo_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    hot_pass_expires: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    # V3.165.0 (#104): the pass is sold as a bundle of explicit frames (сутки 3,
    # неделя 24, месяц 100), not as «2 free shots a day». NULL is a pass bought
    # before this release — it keeps the old daily quota until it expires.
    # Auto-migrated by services/db.py.
    hot_pass_frames: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # V3.45.0: достижения и ежедневный подарок. Auto-migrated.
    achievements: Mapped[str] = mapped_column(String(512), default="")
    last_daily_gift_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    total_private_photos: Mapped[int] = mapped_column(Integer, default=0)
    # V3.55.5: daily streak gift (1/1/1/1/1/1/3 🍑, cap 15). Own columns so
    # the gift streak never mixes with the chat streak_count/streak_last_date
    # gamification rail or the V3.45 free-photo last_daily_gift_date push.
    # ``gift_last_day`` = which 03:00-MSK day key was already consumed.
    # Auto-migrated by services/db.py.
    gift_last_day: Mapped[date | None] = mapped_column(Date, nullable=True)
    gift_streak: Mapped[int] = mapped_column(Integer, default=0)
    # V3.146.0: the FIRST «💍 Семейное положение» change is free for everyone,
    # existing users included (False = still waiting). Burned only on a real
    # change, in the same commit as the new status. Auto-migrated by db.py.
    marital_change_free_used: Mapped[bool] = mapped_column(Boolean, default=False)


# V3.37.0: money affiliate program. One row per converted referral — the
# permanent link between the invitee and the referrer that the commission
# ledger reads on every purchase the invitee makes.
class Referral(Base):
    __tablename__ = "referrals"
    __table_args__ = (UniqueConstraint("invitee_user_id", name="uq_referral_invitee"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    referrer_user_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    invitee_user_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


# V3.55.5: promo codes table — one row per code. Redemption is one-per-user
# (idempotent via grant_photo_credits reason `promo_<CODE>`), the global cap is
# enforced by an atomic `UPDATE ... WHERE activated_count < max_activations`.
# max_activations=0 means unlimited; expires_at is naive UTC (nullable = never);
# source_tag feeds the growth attribution events.
class PromoCode(Base):
    __tablename__ = "promo_codes"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(24), unique=True, index=True)
    credits: Mapped[int] = mapped_column(Integer, default=0)
    max_activations: Mapped[int] = mapped_column(Integer, default=0)
    activated_count: Mapped[int] = mapped_column(Integer, default=0)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    source_tag: Mapped[str | None] = mapped_column(String(48), nullable=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


# V3.37.0: partner balance ledger. kind='commission' credits a percent of a
# referred user's payment; kind='payout' (status pending -> paid/cancelled)
# is the withdrawal request. source_charge_id is unique so a retried payment
# webhook can never double-credit a commission.
class PartnerTransaction(Base):
    __tablename__ = "partner_transactions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    kind: Mapped[str] = mapped_column(String(16), nullable=False)
    amount_rub: Mapped[float] = mapped_column(Float, nullable=False)
    # commission / pending / paid / cancelled
    status: Mapped[str] = mapped_column(String(16), default="done")
    product: Mapped[str] = mapped_column(String(64), default="")
    source_charge_id: Mapped[str | None] = mapped_column(String(255), unique=True, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, index=True)


# V3.21.0: one milestone photo per relationship level — the couple album.
class CoupleAlbum(Base):
    __tablename__ = "couple_album"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    level: Mapped[int] = mapped_column(Integer, nullable=False)
    delivery_id: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


# V3.45.0: приватная галерея фото «наедине» и «косплей». Кэш + пересмотр.
class PrivateGallery(Base):
    __tablename__ = "private_gallery"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    character_id: Mapped[str] = mapped_column(String(64), default="")
    category: Mapped[str] = mapped_column(String(32), nullable=False)  # lingerie/nude_art/roleplay/suggestive/cosplay
    type_id: Mapped[str] = mapped_column(String(64), nullable=False)
    prompt_hash: Mapped[str] = mapped_column(String(64), index=True)  # для кэша
    image_bytes: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    telegram_file_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


# V3.19.0: personal characters built through the in-chat constructor. One row
# per user; character_id is stable ('custom_<telegram_id>') so chat history,
# memory and relationship rows attach to it like to any built-in character.
class CustomCharacter(Base):
    __tablename__ = "custom_characters"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # V3.44.6: allow multiple characters per user — removed unique constraint.
    telegram_id: Mapped[str] = mapped_column(String(64), index=True)
    character_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    display_name: Mapped[str] = mapped_column(String(80), default="")
    params_json: Mapped[str] = mapped_column(Text, default="{}")
    avatar_file_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    face_file_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    # V3.44.4: extended constructor fields — backstory, personality, community publishing.
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    personality: Mapped[str | None] = mapped_column(Text, nullable=True)
    backstory: Mapped[str | None] = mapped_column(Text, nullable=True)
    community_published: Mapped[bool] = mapped_column(Boolean, default=False)
    # V3.45.28: human moderation gate for the «Сообщество» витрина. Only the
    # submit-to-community action routes a persona through admin review — a
    # private creation stays 'none'. Existing rows default to 'none' and keep
    # their current storefront visibility untouched.
    moderation_status: Mapped[str] = mapped_column(String(16), default="none")
    photo_reference_file_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    # V3.45.28: free-text tags typed at creation (normalized server-side), stored
    # as a comma-joined string. Drives the storefront «tags» chips + community
    # filter. Nullable so legacy rows simply render without tags.
    tags: Mapped[str | None] = mapped_column(String(500), nullable=True)
    # V3.44.6: author revenue sharing — creator earns % from spending on this character.
    author_telegram_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    author_revenue_percent: Mapped[float] = mapped_column(Float, default=5.0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class ConstructorDraft(Base):
    """V3.44.13: a constructor draft persisted in Postgres.

    The wizard session used to live only in memory, so a Railway redeploy
    between payment and ``save_custom_character`` silently ate the paid
    persona (owner: «в итоге отображается только один персонаж»). The draft
    survives restarts; the startup scan resumes paid-but-unfinished ones.
    """
    __tablename__ = "constructor_drafts"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    telegram_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    params_json: Mapped[str] = mapped_column(Text, default="{}")
    # Mini App face-swap reference arrives as a base64 data URL; kept here so a
    # resumed creation can still anchor her identity.
    photo_reference_base64: Mapped[str | None] = mapped_column(Text, nullable=True)
    # 'peaches' / 'stars' / 'webapp_admin' / 'webapp_credit' — how she was paid,
    # so a resumed run refunds through the right branch when the avatar fails.
    source: Mapped[str] = mapped_column(String(16), default="")
    paid: Mapped[bool] = mapped_column(Boolean, default=False)
    # Set while a _finish_constructor run works on her; a fresh claim means a
    # live run owns the draft, a stale one means the deploy killed it.
    claimed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    done: Mapped[bool] = mapped_column(Boolean, default=False)
    # V3.44.15: how many runs already tried her. The sweep gives up after
    # MAX_CONSTRUCTOR_ATTEMPTS and refunds instead of looping forever
    # (owner: «он рисует персонажа всё» — a failing save retried every 12 min).
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class AuthorRevenue(Base):
    """V3.44.6: tracks author earnings from spending on their custom characters."""
    __tablename__ = "author_revenue"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    author_telegram_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    character_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    spender_telegram_id: Mapped[str] = mapped_column(String(64), nullable=False)
    amount_stars: Mapped[float] = mapped_column(Float, nullable=False)
    author_earnings_stars: Mapped[float] = mapped_column(Float, nullable=False)
    revenue_percent: Mapped[float] = mapped_column(Float, default=5.0)
    source: Mapped[str] = mapped_column(String(32), nullable=False)  # 'photo', 'video', 'constructor', etc.
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class ChatMedia(Base):
    """V3.44.8: persistent storage for in-app chat media (photos/circles/voice).

    Railway's ephemeral disk wipes data/app_media on every redeploy, so photo
    messages in the chat history 404'd afterwards («висят как сообщения»).
    The bytes live in PostgreSQL; the disk file is only a re-materializable
    cache served by chat_media_file_path().
    """
    __tablename__ = "chat_media"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    telegram_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    filename: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    content_type: Mapped[str] = mapped_column(String(32), default="application/octet-stream")
    data: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class AchievementBadge(Base):
    """V3.47.1: admin-uploaded art attached to an achievement/mission. The bytes
    live in PostgreSQL (Railway's disk is ephemeral, like ChatMedia) so a badge
    survives redeploys. One image per achievement ``key``."""
    __tablename__ = "achievement_badges"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    key: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    image_bytes: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    content_type: Mapped[str] = mapped_column(String(32), default="image/jpeg")
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class ProactivePhoto(Base):
    """V3.47.2: the owner's pool of media the bot attaches at random to the
    morning/evening ritual messages, so a proactive ping reads as a real photo
    from the character. V3.47.3: the pool also holds GIFs and short videos —
    'kind' is 'photo' | 'gif' | 'video'. Bytes live in PostgreSQL
    (ephemeral disk safe)."""
    __tablename__ = "proactive_photos"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    image_bytes: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    content_type: Mapped[str] = mapped_column(String(32), default="image/jpeg")
    kind: Mapped[str] = mapped_column(String(8), default="photo")
    # V3.56.7: every pool shot belongs to ONE character — a proactive photo is
    # her face or it is nobody's. NULL = legacy untagged row: never sent, the
    # owner re-tags or deletes it in the admin pool screen.
    character_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class PageGalleryShot(Base):
    """V3.47.4: admin-set visuals for the character-page carousel ONLY — pure
    storefront art that never touches the canonical references, so generated
    photos keep the locked appearance. Bytes live in PostgreSQL (ephemeral
    disk safe); URLs carry the row id, so a swap is instantly cache-busted."""
    __tablename__ = "page_gallery_shots"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    character_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    image_bytes: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    content_type: Mapped[str] = mapped_column(String(32), default="image/jpeg")
    position: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class CardOverride(Base):
    """V3.48.1: the admin-set storefront media (photo/gif/webp/mp4) of one
    character. V3.43.3 kept it ONLY as a file under ``data/card_media/<id>/``,
    which lives on Railway's ephemeral disk — so the owner had to re-upload every
    card after every redeploy. The bytes now live in PostgreSQL; the disk file is
    a re-materializable cache served by ``character_card_override()``. One active
    override per ``character_id`` (mirrors the single ``card_override.<ext>``)."""
    __tablename__ = "card_overrides"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    character_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    ext: Mapped[str] = mapped_column(String(8), nullable=False)
    content_type: Mapped[str] = mapped_column(String(32), default="image/jpeg")
    image_bytes: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class Message(Base):
    __tablename__ = "messages"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    character_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    role: Mapped[str] = mapped_column(String(16), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    # V3.39.0: in-app chat media (photo / circle / voice) rides on the same
    # messages table so the Mini App history renders it like the bot dialog.
    media_kind: Mapped[str | None] = mapped_column(String(16), nullable=True)
    media_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    # V3.116.87: her emoji reaction on his line (user rows only)
    reaction: Mapped[str | None] = mapped_column(String(16), nullable=True)
    # V3.152.0: owner ТЗ (Фогель, Модуль 1) — «Стертый черновик». What she typed
    # and erased lives on its own column, NEVER inside `content`: the history
    # endpoint and the prompt both read `content`, so an unpaid draft cannot leak
    # to the client or back into the model. `_auto_migrate_all_tables` adds it.
    draft_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    draft_unlocked: Mapped[bool | None] = mapped_column(Boolean, nullable=True, default=False)
    # V3.101.0: who spoke — 'user' | 'girl' | 'npc' (a side character of the scene: дед Коля, таксист).
    # NULL on old rows reads as the role. `_auto_migrate_all_tables` adds both columns.
    sender_type: Mapped[str | None] = mapped_column(String(8), nullable=True, default=None)
    sender_name: Mapped[str | None] = mapped_column(String(40), nullable=True)
    # V3.156.0: owner ТЗ (Фогель) — «Живые ситуации». Her line about where she is
    # right now rides in `content` as usual; the ENGLISH picture prompt of the
    # photo she is about to send lives here, so the app can offer the plate
    # without ever shipping the scene, and the picture is drawn only after the
    # peaches are spent. `_auto_migrate_all_tables` adds both columns.
    image_prompt: Mapped[str | None] = mapped_column(Text, nullable=True)
    image_unlocked: Mapped[bool | None] = mapped_column(Boolean, nullable=True, default=False)
    # V3.167.5 (владелец ТЗ §9, 16.11): «её день» и его ответ на него нельзя
    # измерить, не отличив её реплику от ответа на его сообщение. Строка, которую
    # она написала первой, несёт свой рельс ('push' / 'life' / 'digest');
    # обыкновенный ответ остаётся NULL. `_auto_migrate_all_tables` добавляет
    # колонку, старые строки читаются как обычный ответ — кап накопления и
    # дайджест считаются по ней, а не по всему хвосту диалога.
    origin: Mapped[str | None] = mapped_column(String(16), nullable=True)
    # V3.167.17 (владелец, по скриншотам Mini App): под уже голым кадром кнопка
    # «🔥 Раздеть» снимала персики за то, что с неё уже снято. Отличить голый
    # кадр от одетого знает только тот, кто его прислал: «Раздеть» ставит флаг,
    # мягкий заход с бельём — нет. `_auto_migrate_all_tables` добавляет колонку,
    # старые строки читаются как обычный кадр.
    media_nude: Mapped[bool | None] = mapped_column(Boolean, nullable=True, default=False)
    # V3.74.5: two-stage «Раздеть»: 0 plain frame, 1 partly undressed (same place, same clothes), 2 nude.
    # `undress_ctx` is a JSON {location, outfit, variant}, English only, so stage 2 repeats stage 1's place.
    undress_stage: Mapped[int | None] = mapped_column(Integer, nullable=True, default=0)
    undress_ctx: Mapped[str | None] = mapped_column(Text, nullable=True)
    actions_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, index=True)

class MessageVoice(Base):
    """One replayable entitlement per owned assistant message/visible part.

    A pending attempt owns its wallet split and quota event until ready or
    refunded. A retry replaces the attempt token, never the entitlement id.
    """
    __tablename__ = "message_voices"
    __table_args__ = (UniqueConstraint("user_id", "message_id", "part", name="uq_message_voice_part"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    message_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    part: Mapped[int] = mapped_column(Integer, default=0)
    character_id: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="pending", index=True)
    attempt: Mapped[str] = mapped_column(String(36), nullable=False)
    bonus_spent: Mapped[int] = mapped_column(Integer, default=0)
    bought_spent: Mapped[int] = mapped_column(Integer, default=0)
    quota_event_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    filename: Mapped[str | None] = mapped_column(String(64), nullable=True)
    url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    played_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, index=True)


class SceneMemory(Base):
    """V3.77.5: long-term story digest (<=300 words) per (user, character).

    Holds what scrolled out of the 40-line working window: who is in the scene, key
    events, promises, where they are, where the relationship stands. `upto_message_id`
    is the last message already folded into the digest."""
    __tablename__ = "scene_memories"
    __table_args__ = (UniqueConstraint("user_id", "character_id", name="uq_scene_memory_pair"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    character_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    summary: Mapped[str] = mapped_column(Text, default="")
    upto_message_id: Mapped[int] = mapped_column(Integer, default=0)
    # V3.116.9: active_scene_state — the last [SCENE: …] the heroine wrote (where, who, what she wears)
    scene_state: Mapped[str] = mapped_column(Text, default="")
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class Memory(Base):
    __tablename__ = "memories"
    __table_args__ = (UniqueConstraint("user_id", "character_id", "memory_key", name="uq_memory_key"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    character_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    memory_type: Mapped[str] = mapped_column(String(32), default="fact")
    memory_key: Mapped[str] = mapped_column(String(128), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, default=0.7)
    importance: Mapped[float] = mapped_column(Float, default=0.5)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class CommunicationProfile(Base):
    __tablename__ = "communication_profiles"
    __table_args__ = (UniqueConstraint("user_id", "character_id", name="uq_communication_profile"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    character_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    preferred_language: Mapped[str] = mapped_column(String(16), default="auto")
    language_confidence: Mapped[float] = mapped_column(Float, default=0.0)
    message_count: Mapped[int] = mapped_column(Integer, default=0)
    avg_message_length: Mapped[float] = mapped_column(Float, default=0.0)
    emoji_rate: Mapped[float] = mapped_column(Float, default=0.0)
    question_rate: Mapped[float] = mapped_column(Float, default=0.0)
    uppercase_rate: Mapped[float] = mapped_column(Float, default=0.0)
    slang_level: Mapped[float] = mapped_column(Float, default=0.0)
    style_json: Mapped[str] = mapped_column(Text, default="{}")
    slang_json: Mapped[str] = mapped_column(Text, default="[]")
    token_counts_json: Mapped[str] = mapped_column(Text, default="{}")
    visual_json: Mapped[str] = mapped_column(Text, default="{}")
    last_analyzed_count: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)

class CharacterState(Base):
    __tablename__ = "character_states"
    __table_args__ = (UniqueConstraint("user_id", "character_id", name="uq_character_state"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    character_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    mood: Mapped[str] = mapped_column(String(32), default="neutral")
    energy: Mapped[float] = mapped_column(Float, default=0.65)
    affection: Mapped[float] = mapped_column(Float, default=0.45)
    playfulness: Mapped[float] = mapped_column(Float, default=0.55)
    irritation: Mapped[float] = mapped_column(Float, default=0.0)
    attention_points: Mapped[int] = mapped_column(Integer, default=0)
    activity: Mapped[str | None] = mapped_column(String(255), nullable=True)
    location: Mapped[str | None] = mapped_column(String(255), nullable=True)
    outfit: Mapped[str | None] = mapped_column(String(255), nullable=True)
    hairstyle: Mapped[str | None] = mapped_column(String(255), nullable=True)
    recent_outfits_json: Mapped[str] = mapped_column(Text, default='[]')
    recent_hairstyles_json: Mapped[str] = mapped_column(Text, default='[]')
    pending_hook: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_nudge_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    # V3.44.16: how many retention nudges this silence cycle already used —
    # the scheduler repeats nudges (RETENTION_MAX_NUDGES) instead of the old
    # one-per-lifetime guard. Reset when the user comes back. Auto-migrated.
    nudge_count: Mapped[int] = mapped_column(Integer, default=0)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class CharacterCard(Base):
    __tablename__ = "character_cards"
    character_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    display_name: Mapped[str] = mapped_column(String(80), nullable=False)
    gender: Mapped[str] = mapped_column(String(16), default="female")
    age: Mapped[int] = mapped_column(Integer, default=18)
    short_bio: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(24), default="soon")
    button_emoji: Mapped[str] = mapped_column(String(16), default="👩")
    is_visible: Mapped[bool] = mapped_column(Boolean, default=True)
    card_photo_file_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class PaymentMethod(Base):
    __tablename__ = "payment_methods"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    method_key: Mapped[str] = mapped_column(String(80), unique=True, index=True, nullable=False)
    display_name: Mapped[str] = mapped_column(String(120), nullable=False)
    method_type: Mapped[str] = mapped_column(String(24), default="qr")
    status: Mapped[str] = mapped_column(String(24), default="disabled")
    scope: Mapped[str] = mapped_column(String(32), default="external_only")
    is_system: Mapped[bool] = mapped_column(Boolean, default=False)
    qr_photo_file_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    external_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    instructions: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class PlategaOrder(Base):
    """V3.44.21: card/SBP orders paid on the Platega page (platega.io).

    Replaced the retired FreeKassa orders. ``transaction_id`` is the Platega
    UUID returned by POST /v2/transaction/process — the status callback
    carries it back, so the grant lands on exactly this row.
    """
    __tablename__ = "platega_orders"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # V3.26.2 lesson: BigInteger — Telegram IDs above 2^31-1 overflowed the
    # 32-bit INTEGER and the order INSERT crashed.
    telegram_id: Mapped[int] = mapped_column(BigInteger, index=True, nullable=False)
    product: Mapped[str] = mapped_column(String(64), nullable=False)
    amount: Mapped[str] = mapped_column(String(24), nullable=False)
    # pending / paid / canceled / chargedback
    status: Mapped[str] = mapped_column(String(24), default="pending", index=True)
    transaction_id: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    paid_payload: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)

# V3.28.0: persistent registry of long-running generation jobs (photo /
# video / circle / constructor). In-memory asyncio.Task dicts die with the
# process; these rows survive redeploys and are visible to future workers.
class BackgroundJob(Base):
    __tablename__ = "background_jobs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, index=True, nullable=False)
    kind: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    # running / done / failed / recovered (restart sweep) / superseded
    status: Mapped[str] = mapped_column(String(16), default="running", index=True)
    # premium users get 1 — a future worker orders by priority desc.
    priority: Mapped[int] = mapped_column(Integer, default=0)
    payload_json: Mapped[str] = mapped_column(Text, default="{}")
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class UserGeneration(Base):
    """V3.51.1: an audit row for every media a user asks the Mini App to render
    (picture studio, chat photo-on-request, private/cosplay/video). The owner
    browses these in the app's admin feed. The prompt/scene is stored so review
    survives even after the ephemeral image file is gone on a Railway redeploy.
    Auto-created by services/db.py."""
    __tablename__ = "user_generations"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, index=True, nullable=False)
    # picture | photo | circle | video | hot | cosplay
    kind: Mapped[str] = mapped_column(String(16), index=True, nullable=False)
    character_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    prompt: Mapped[str] = mapped_column(Text, default="")
    filename: Mapped[str | None] = mapped_column(String(255), nullable=True)
    # V3.56.0: which engine actually rendered this and what it cost the owner,
    # so the admin feed shows the money trail (spicyapi/fal/gemini/pool) instead
    # of just the picture. Auto-added by services/db.py for existing rows.
    engine: Mapped[str | None] = mapped_column(String(48), nullable=True)
    cost_usd: Mapped[float] = mapped_column(default=0.0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, index=True)


# V3.29.0: persistent multi-step dialog wizards (character constructor, paid
# fantasy input, photo offers...). In-memory dicts died with the process;
# these rows let a redeploy keep the conversation mid-wizard.
class DialogSession(Base):
    __tablename__ = "dialog_sessions"
    __table_args__ = (UniqueConstraint('telegram_id', 'session_key', name='uq_dialog_session'),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, index=True, nullable=False)
    session_key: Mapped[str] = mapped_column(String(32), nullable=False)
    payload_json: Mapped[str] = mapped_column(Text, default='{}')
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class Reminder(Base):
    __tablename__ = "reminders"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    reminder_type: Mapped[str] = mapped_column(String(32), default="reminder")
    text: Mapped[str] = mapped_column(Text)
    due_at_utc: Mapped[datetime] = mapped_column(DateTime, index=True)
    timezone: Mapped[str] = mapped_column(String(64), default="UTC")
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    max_attempts: Mapped[int] = mapped_column(Integer, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

class AutoRenewal(Base):
    """V3.120.0: Premium auto-renewal the user switched on himself.

    ``provider`` is ``stars`` (Telegram Stars subscription, 30 days, the
    first ``telegram_payment_charge_id`` is the handle for cancelling) or
    ``platega`` (SBP recurring subscription, ``external_id`` is the Platega
    subscription / transaction UUID). Statuses: pending (link handed out,
    not paid yet) / active / canceled / past_due / failed.
    ``reminded_for`` is the next_charge_at the honest pre-charge reminder was
    already sent for, so the scan never repeats it.
    """
    __tablename__ = "auto_renewals"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, index=True, nullable=False)
    provider: Mapped[str] = mapped_column(String(16), nullable=False)
    plan: Mapped[str] = mapped_column(String(32), nullable=False)
    amount: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(16), default="pending", index=True)
    external_id: Mapped[str | None] = mapped_column(String(255), index=True, nullable=True)
    next_charge_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    reminded_for: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    charges: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)
    canceled_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class Subscription(Base):
    __tablename__ = "subscriptions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    plan: Mapped[str] = mapped_column(String(32), default="premium")
    status: Mapped[str] = mapped_column(String(32), default="active")
    stars_amount: Mapped[int] = mapped_column(Integer, default=0)
    started_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    telegram_charge_id: Mapped[str | None] = mapped_column(String(255), nullable=True)

class StarTransaction(Base):
    __tablename__ = "star_transactions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    transaction_type: Mapped[str] = mapped_column(String(32), nullable=False)
    product: Mapped[str] = mapped_column(String(64), nullable=False)
    stars: Mapped[int] = mapped_column(Integer, nullable=False)
    telegram_charge_id: Mapped[str | None] = mapped_column(String(255), unique=True, nullable=True)
    provider: Mapped[str] = mapped_column(String(32), default="stars")
    provider_payload: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class WalletPayTransaction(Base):
    __tablename__ = "wallet_pay_transactions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    invoice_id: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    product: Mapped[str] = mapped_column(String(64), nullable=False)
    amount_usd: Mapped[float] = mapped_column(Float, nullable=False)
    stars_equivalent: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="pending")
    payload: Mapped[str | None] = mapped_column(Text, nullable=True)
    metadata_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    paid_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class Achievement(Base):
    __tablename__ = "achievements"
    __table_args__ = (UniqueConstraint("user_id", "achievement_key", name="uq_user_achievement"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    achievement_key: Mapped[str] = mapped_column(String(64), nullable=False)
    display_name: Mapped[str] = mapped_column(String(120), nullable=False)
    unlocked_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class ProductEvent(Base):
    __tablename__ = "product_events"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int | None] = mapped_column(Integer, index=True, nullable=True)
    character_id: Mapped[str] = mapped_column(String(64), index=True, default="anna_01")
    event_name: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    value: Mapped[float] = mapped_column(Float, default=0.0)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, index=True)

class CharacterStat(Base):
    # V3.40.0: per-character storefront view counter — the «👁 427k» badge on
    # the Come Closer cards the owner benchmarked. Auto-migrated by db.py.
    __tablename__ = "character_stats"
    character_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    views: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    # V3.43.0: the «♡ 189» like counter from the benchmarked character page.
    likes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class CharacterLike(Base):
    # V3.43.0: one row per (girl, user) — the like marker behind the counter;
    # the composite PK makes double-likes impossible and unlikes exact.
    __tablename__ = "character_likes"
    character_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

class ProviderStat(Base):
    # V3.40.0: per-provider success/failure counters for the admin «Отказы»
    # screen, so a flaky engine is visible in one tap instead of in logs.
    __tablename__ = "provider_stats"
    provider: Mapped[str] = mapped_column(String(64), primary_key=True)
    ok: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    fail: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_error: Mapped[str | None] = mapped_column(String(256), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

class UserConsent(Base):
    __tablename__ = 'user_consents'
    __table_args__ = (UniqueConstraint('user_id', name='uq_user_consent'),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    terms_version: Mapped[str] = mapped_column(String(32), default='2026-08-14')
    privacy_version: Mapped[str] = mapped_column(String(32), default='2026-08-14')
    accepted: Mapped[bool] = mapped_column(Boolean, default=False)
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


# V3.44.0: public comments under character cards — the social layer.
class CharacterComment(Base):
    __tablename__ = "character_comments"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    character_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    telegram_id: Mapped[int] = mapped_column(BigInteger, index=True, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, index=True)


# V3.44.0: push notification preferences per user.
class NotificationPref(Base):
    __tablename__ = "notification_prefs"
    __table_args__ = (UniqueConstraint("telegram_id", name="uq_notification_pref"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True, nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    daily_bonus: Mapped[bool] = mapped_column(Boolean, default=True)
    new_messages: Mapped[bool] = mapped_column(Boolean, default=True)
    character_updates: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


# V3.44.0: daily bonus wheel — one spin per calendar day per user.
class DailyBonus(Base):
    __tablename__ = "daily_bonuses"
    __table_args__ = (UniqueConstraint("telegram_id", "date", name="uq_daily_bonus"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, index=True, nullable=False)
    date: Mapped[str] = mapped_column(String(10), nullable=False)  # YYYY-MM-DD
    reward_peaches: Mapped[int] = mapped_column(Integer, default=0)
    reward_stars: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


# V3.44.0: simulated incoming messages — "she messages first" feature.
class SimulatedMessage(Base):
    __tablename__ = "simulated_messages"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, index=True, nullable=False)
    character_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    delivered: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)      


# V3.44.18: LLM spend ledger — one row per completion. Before this the usage
# block came back from the provider and was thrown away, so the only answer to
# «куда уходят деньги» was the OpenRouter dashboard. Rows are ~a few hundred a
# day at current traffic; `day` exists so the daily brake sums without scanning.
class LlmUsage(Base):
    __tablename__ = "llm_usage"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    day: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, index=True)
    # dialogue | rewrite | proactive | memory_extraction | adaptation_analysis
    # | relationship_pulse | photo_idea | photo_reaction
    purpose: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    provider: Mapped[str] = mapped_column(String(16), nullable=False)
    model: Mapped[str] = mapped_column(String(64), nullable=False)
    prompt_tokens: Mapped[int] = mapped_column(Integer, default=0)
    completion_tokens: Mapped[int] = mapped_column(Integer, default=0)
    # reasoning tokens are billed as output; this is what makes MiniMax M3
    # reasoning mode expensive, so it must be separable from the reply itself.
    reasoning_tokens: Mapped[int] = mapped_column(Integer, default=0)
    cost_usd: Mapped[float] = mapped_column(Float, default=0.0)
    # True when the provider reported the real bill, False when we estimated it
    # from the configured per-million prices.
    billed_cost: Mapped[bool] = mapped_column(Boolean, default=False)
    # V3.141.0: whose turn burned this money (0 = unattributed / legacy rows).
    # The per-source ROI block sums costs by this column.
    telegram_id: Mapped[int] = mapped_column(BigInteger, default=0, index=True)


# V3.44.18: image spend ledger — one row per billed provider call, INCLUDING
# calls whose picture was later thrown away. photo_deliveries.estimated_cost_usd
# only exists for successful deliveries and priced the main (Gemini) engine at
# $0, so failed studio renders — half of all attempts — were pure invisible fire.
class ImageSpend(Base):
    __tablename__ = "image_spend"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    day: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, index=True)
    # seedream45 / gemini_image / openai, plus the concrete fal route when known
    engine: Mapped[str] = mapped_column(String(48), index=True, nullable=False)
    scene: Mapped[str] = mapped_column(String(48), nullable=False)
    # the provider answered 2xx (a billed call) — a later local rejection of the
    # image does not un-bill it
    billed: Mapped[bool] = mapped_column(Boolean, default=True)
    # and the frame actually reached the user
    success: Mapped[bool] = mapped_column(Boolean, default=True)
    cost_usd: Mapped[float] = mapped_column(Float, default=0.0)
    # V3.141.0: whose render burned this money (0 = unattributed / legacy rows).
    telegram_id: Mapped[int] = mapped_column(BigInteger, default=0, index=True)
    # V3.168 (ТЗ блок 7): who asked for the render, as its own column. A missing
    # label is 'unlabeled' (never 'other'); `caller` names the module that wrote it.
    source: Mapped[str] = mapped_column(String(24), default='unlabeled', index=True)
    caller: Mapped[str] = mapped_column(String(64), default='')


class ChatGuest(Base):
    """V3.61.2: «позвать в чат» — a second girl the user invited into one
    girl's chat. One guest per (user, host chat). Auto-created."""
    __tablename__ = "chat_guests"
    user_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    character_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    guest_id: Mapped[str] = mapped_column(String(64), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class AdminTestStage(Base):
    """V3.60.9: the owner's «test level» override. It lived only in memory and
    reset on every Railway redeploy; now it is a row per admin. Auto-created."""
    __tablename__ = "admin_test_stages"
    user_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    stage: Mapped[str] = mapped_column(String(32), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class WardrobeOwned(Base):
    """V3.114.0: «👗 Гардероб» — one row per thing he gave one girl (clothes,
    jewellery, 18+ sets, room things). Owned forever. Auto-created."""
    __tablename__ = "wardrobe_owned"
    telegram_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    character_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    item_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class WardrobeState(Base):
    """V3.114.0: what she wears today (MSK day), her mood meter and the kitten's
    name, per (user, girl). Auto-created."""
    __tablename__ = "wardrobe_state"
    telegram_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    character_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    worn_item: Mapped[str | None] = mapped_column(String(32), nullable=True)
    worn_day: Mapped[str | None] = mapped_column(String(10), nullable=True)
    mood: Mapped[int] = mapped_column(Integer, default=50)
    mood_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    pet_name: Mapped[str | None] = mapped_column(String(32), nullable=True)
    # V3.116.0: «🏠 Дом» — her room style, the latest room picture (chat media
    # file name) and the active thing per place as JSON {slot: item_id}.
    room_style: Mapped[str | None] = mapped_column(String(16), nullable=True)
    room_image: Mapped[str | None] = mapped_column(String(128), nullable=True)
    room_slots_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    # V3.116.23: the 180-outfit wardrobe (data/wardrobe_catalog.py) — what she wears
    # now, when it was put on (ordinary photos follow it for that MSK day) and the
    # «📸 Фото → сцена» switch: 'scene_auto' (default) or 'keep_current'. Auto-migrated.
    current_outfit_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    current_outfit_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    photo_outfit_mode: Mapped[str | None] = mapped_column(String(16), nullable=True)
    # V3.116.91: «💎 Украшения» — {"off": [jewel ids he took off], "lip": lipstick id or ""}. Auto-migrated.
    looks_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class UserUnlockedOutfit(Base):
    """V3.116.23: outfits of the 180-item wardrobe he owns for good — bought in the
    shop for PAID peaches, or opened by a world's story (chapter / place). Global per
    user (every heroine can wear it); the primary key (telegram_id, outfit_id) is the
    unique guard against a double charge. Auto-created."""
    __tablename__ = "user_unlocked_outfits"
    telegram_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    outfit_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    character_id: Mapped[str] = mapped_column(String(64), default='')
    source: Mapped[str] = mapped_column(String(16), default='purchase')   # purchase | chapter | location
    paid_amount: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class UserOutfitPersonal(Base):
    """V3.116.75: «Ей» — an outfit bought for ONE heroine (inventory option 2). A row in
    ``user_unlocked_outfits`` still means «Всем» (and every purchase made before .75, story
    grants and legacy looks). The primary key is the double-charge guard. Auto-created."""
    __tablename__ = "user_outfit_personal"
    telegram_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    outfit_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    character_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    paid_amount: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class UserBodyItem(Base):
    """V3.116.25: «🎒 Рюкзак / ✨ Фигура» — body items he owns (global per user, like the wardrobe).
    Consumables keep a count; underwear/clinic/course items are bought once. The PK is the
    double-charge guard for one-time items. Auto-created."""
    __tablename__ = "user_body_items"
    telegram_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    item_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    qty: Mapped[int] = mapped_column(Integer, default=0)
    paid_total: Mapped[int] = mapped_column(Integer, default=0)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class BodyEffect(Base):
    """V3.116.25: an effect on her figure, per (user, girl): worn underwear, a 24h world item, a 7-day
    course, a salon visit or a clinic change. Auto-created."""
    __tablename__ = "body_effects"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, index=True)
    character_id: Mapped[str] = mapped_column(String(64), index=True)
    item_id: Mapped[str] = mapped_column(String(32))
    world_id: Mapped[str] = mapped_column(String(32), default='')
    kind: Mapped[str] = mapped_column(String(12), default='temp')   # worn | temp | course | salon | perm
    started_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class BodyShot(Base):
    """V3.116.38: the rear-shot rhythm per (user, girl) while a butt effect acts — ``sig`` is «level:newest effect id»
    (a new purchase changes it and the next photo is a rear view), ``since`` counts photos after the last rear one,
    ``gap`` is how many ordinary photos come before the next. Auto-created."""
    __tablename__ = "body_shots"
    telegram_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    character_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    sig: Mapped[str] = mapped_column(String(48), default='')
    since: Mapped[int] = mapped_column(Integer, default=0)
    gap: Mapped[int] = mapped_column(Integer, default=3)
    rear_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class HairPick(Base):
    """V3.116.33: «💇 Причёска» on top of «📸 Фото» — the hairstyle / haircut he picked for this girl; it holds 24 h
    from set_at, then her usual rotation is back. Auto-created."""
    __tablename__ = "hair_picks"
    telegram_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    character_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    hair_id: Mapped[str] = mapped_column(String(24), default='')
    set_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class BodyRaid(Base):
    """V3.116.25: «🔦 Вылазка» — the free daily search in a world (one per MSK day) and the chapters
    whose guaranteed find was already given, per (user, girl, world). Auto-created."""
    __tablename__ = "body_raids"
    telegram_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    character_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    world_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    last_day: Mapped[str] = mapped_column(String(10), default='')
    chapters: Mapped[str] = mapped_column(String(64), default='')
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class GiftOwned(Base):
    """V3.153.0: owner ТЗ (Фогель, Модуль 4) — «🎁 Подарки». One row per gift he
    bought this girl. Like the wardrobe she keeps it forever, but the four gift
    positions are the cheap impulse tier whose point is the effect, not the look."""
    __tablename__ = "gift_owned"
    telegram_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    character_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    gift_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class GiftState(Base):
    """V3.153.0: the gift she wears right now (current_outfit) and how many of
    her replies the temporary gifts still last, per (user, girl). Auto-created.
    Unlike wardrobe_state this outfit never expires by day: he paid once and it
    stays in her photos until the next gift replaces it."""
    __tablename__ = "gift_state"
    telegram_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    character_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    current_gift: Mapped[str | None] = mapped_column(String(32), nullable=True)
    wine_left: Mapped[int] = mapped_column(Integer, default=0)
    passion_left: Mapped[int] = mapped_column(Integer, default=0)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class UserCharacterAnchor(Base):
    """V3.155.0: owner ТЗ (Фогель, Модуль 3) — «Эмоциональные якоря». One row per
    bright shared moment of a pair: the first confession, the night she almost
    got caught, his joke only the two of them get. Deliberately NOT the
    `memories` table — that one stores stable facts about HIM and its prompt
    forbids the intimate history; an anchor is about the two of them and is
    exactly that moment. Table is auto-created by create_all."""
    __tablename__ = "user_character_anchors"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    character_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, index=True)


class CharacterTrophy(Base):
    """V3.157.0: owner ТЗ (Фогель, Модуль 6) — «Трофеи Страсти». One row per
    fantasy this pair has actually lived through, so the album on her card is
    history and not a counter: `unlocked_at` is when the moment really happened
    and never moves back. The confession is spoken once and the audio file is
    kept (voice_url) precisely so it stays replayable from her profile.
    Table is auto-created."""
    __tablename__ = "character_trophies"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    character_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    key: Mapped[str] = mapped_column(String(48), nullable=False)
    unlocked_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    confession: Mapped[str | None] = mapped_column(Text, nullable=True)
    voice_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    __table_args__ = (UniqueConstraint("user_id", "character_id", "key"),)


class TrophyAlbum(Base):
    """The one photo the album gives when all six fantasies are open. A separate
    row, not a column of the last trophy: the sixth slot can be opened before
    the fifth was ever seen, and a re-render after a failed one must not have to
    hunt for which row held the picture."""
    __tablename__ = "trophy_album"
    telegram_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    character_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    photo_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class CharacterGreeting(Base):
    """V3.166.4 (Блоки 1 и 4, owner): the opening line of a chat is a written-once
    card, not a generation. One row = one heroine (or ``all`` for the universal
    scenarios), one mode (``normal`` / ``spicy`` / ``both``), her own first line
    and the chips under it, plus the hidden English frame those chips promise.
    The two photo columns are what V3.166.0 used to hand the Mini App a picture
    straight from the card; the teaser mechanic retired them — the first startup
    after this release nulls them (``greeting_service.sync_universal_seed``) and
    nothing writes them again. They stay in the schema because auto-migrate never
    drops a column, and dropping one would take the owner's uploads with it.
    ``translations_json`` caches each language after a single paid translation, so
    a non-Russian newcomer costs that call only once per scenario. Table is
    auto-created."""
    __tablename__ = "character_greetings"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    character_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False, default='all')
    mode: Mapped[str] = mapped_column(String(16), nullable=False, default='both', index=True)
    photo_file_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    photo_bytes: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    message_text: Mapped[str] = mapped_column(Text, nullable=False, default='')
    buttons_json: Mapped[str] = mapped_column(Text, nullable=False, default='[]')
    translations_json: Mapped[str] = mapped_column(Text, nullable=False, default='{}')
    # V3.166.4 (Блок 1, owner): the hidden English frame behind the chips. The
    # card text is what he reads; this is what the generator gets when he taps
    # «Покажи» — never shown to him, never sent anywhere else.
    image_prompt: Mapped[str] = mapped_column(Text, nullable=False, default='')
    # V3.166.5 (owner, «немота»): the words she sends right before the frame his
    # chip promised — «Смотри... как тебе?». Empty means she speaks with the LLM
    # only, and the LLM is fed this line as what she wanted to say.
    reply_text: Mapped[str] = mapped_column(Text, nullable=False, default='')
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class StarterPhotoCache(Base):
    """V3.166.4 (Блок 1, owner): the four frames one scenario is allowed.

    Keyed by the pair ``character_id`` + ``greeting_id``: every heroine gets her
    own four pictures of every universal scenario, so a newcomer never waits for
    a render that someone two chats ago already paid for with his attention.
    Under the cap the tap renders a new frame and stores it here; at the cap the
    row is drawn at random and costs nothing — no provider call at all. The
    bytes ride in the row because Railway's disk is ephemeral and the frame must
    load for the next stranger, not only for the user whose chat made it;
    ``file_id`` is Telegram's copy of the same shot, empty until a frame is ever
    uploaded there. Table is auto-created, ``image_prompt`` is auto-added."""
    __tablename__ = "starter_photo_cache"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    character_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    greeting_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    file_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    photo_bytes: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


# Measurement stores identifiers and timestamps, never a second copy of chat text.
from sqlalchemy import CheckConstraint, Index


class LifeExperiment(Base):
    __tablename__ = "life_experiments"
    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    # NULL only for a durable manual stop before the first eligible attempt.
    started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    status: Mapped[str] = mapped_column(String(16), default="running")
    stopped_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    stop_reason: Mapped[str | None] = mapped_column(String(128), nullable=True)
    review_sent_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class LifeParticipant(Base):
    __tablename__ = "life_participants"
    __table_args__ = (
        UniqueConstraint("experiment_key", "user_id", name="uq_life_participant"),
        CheckConstraint("variant IN ('control', 'treatment')", name="ck_life_participant_variant"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True)
    experiment_key: Mapped[str] = mapped_column(String(64), index=True)
    variant: Mapped[str] = mapped_column(String(16))
    assigned_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    first_event_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    first_mode: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    returned_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class LifeEvent(Base):
    __tablename__ = "life_events"
    __table_args__ = (
        Index("ix_life_event_pair_delivery", "user_id", "character_id", "delivered_at"),
        CheckConstraint("kind IN ('moment', 'live_photo')", name="ck_life_event_kind"),
        CheckConstraint("variant IN ('control', 'treatment', 'outside')", name="ck_life_event_variant"),
        CheckConstraint("scene_status IN ('pending', 'active', 'paused', 'closed')", name="ck_life_scene_status"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True)
    character_id: Mapped[str] = mapped_column(String(64))
    # Deliberately not an FK: existing Message retention/deletion stays valid.
    message_id: Mapped[int] = mapped_column(Integer, unique=True, index=True)
    kind: Mapped[str] = mapped_column(String(16))
    experiment_key: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    variant: Mapped[str] = mapped_column(String(16), default="outside")
    mode_on: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    delivered_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    opened_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    first_reply_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    engaged_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    reply_count: Mapped[int] = mapped_column(Integer, default=0)
    scene_status: Mapped[str] = mapped_column(String(16), default="pending")
    choice_message_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    reply_message_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    offered_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    closed_reason: Mapped[str | None] = mapped_column(String(64), nullable=True)


class LifeEventReply(Base):
    __tablename__ = "life_event_replies"
    message_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    event_id: Mapped[int] = mapped_column(Integer, index=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class LifeExperimentIssue(Base):
    __tablename__ = "life_experiment_issues"
    __table_args__ = (
        UniqueConstraint("event_id", "message_id", "kind", name="uq_life_experiment_issue"),
        CheckConstraint("kind IN ('memory', 'intrusive')", name="ck_life_issue_kind"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    event_id: Mapped[int] = mapped_column(Integer, index=True)
    message_id: Mapped[int] = mapped_column(Integer, index=True)
    kind: Mapped[str] = mapped_column(String(16))
    confirmed: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class GameSceneCache(Base):
    """V3.72.7: ready strip-game frames, up to 5 per (character, stage, time bucket, outfit tier)."""
    __tablename__ = "game_scene_cache"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    character_id: Mapped[str] = mapped_column(String(64), index=True)
    stage: Mapped[int] = mapped_column(Integer, index=True)
    time_bucket: Mapped[str] = mapped_column(String(16), index=True)
    outfit_tier: Mapped[str] = mapped_column(String(16), index=True)
    room_idx: Mapped[int] = mapped_column(Integer, default=0)
    outfit_idx: Mapped[int] = mapped_column(Integer, default=0)
    lingerie_idx: Mapped[int] = mapped_column(Integer, default=0)
    image_url: Mapped[str] = mapped_column(String(512))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class UserSeenGameScene(Base):
    __tablename__ = "user_seen_game_scenes"
    __table_args__ = (UniqueConstraint("user_id", "scene_cache_id", name="uq_user_seen_game_scene"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True)
    scene_cache_id: Mapped[int] = mapped_column(Integer, index=True)
    seen_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class UserCharacterMood(Base):
    """V3.72.8: live mood of one heroine toward one user (-10..+10)."""
    __tablename__ = "user_character_moods"
    __table_args__ = (UniqueConstraint("user_id", "character_id", name="uq_user_character_mood"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True)
    character_id: Mapped[str] = mapped_column(String(64), index=True)
    mood_score: Mapped[int] = mapped_column(Integer, default=0)
    mood_state: Mapped[str] = mapped_column(String(16), default="calm")
    history_json: Mapped[str] = mapped_column(Text, default="[]")
    quiet_msgs: Mapped[int] = mapped_column(Integer, default=0)
    pending_change: Mapped[str] = mapped_column(String(40), default="")
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class UserWorld(Base):
    """V3.75.0: «🌍 Мой мир» — the story world one user lives in with one heroine (a Duo shares one world_id)."""
    __tablename__ = "user_worlds"
    __table_args__ = (UniqueConstraint("telegram_id", "character_id", name="uq_user_world"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    telegram_id: Mapped[str] = mapped_column(String(32), index=True)
    character_id: Mapped[str] = mapped_column(String(64), index=True)
    world_id: Mapped[str] = mapped_column(String(24), default="default")
    world_custom_prompt: Mapped[str] = mapped_column(Text, default="")
    roles: Mapped[str] = mapped_column(Text, default="")
    custom_config_json: Mapped[str] = mapped_column(Text, default="")
    world_memory: Mapped[str] = mapped_column(Text, default="")
    msg_count: Mapped[int] = mapped_column(Integer, default=0)
    lang: Mapped[str] = mapped_column(String(4), default="ru")
    started_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class CustomOutfit(Base):
    """V3.102.0: an outfit the admin built in the chat constructor (top + bottom, category, level 1–5).
    character_id NULL = every heroine. Auto-created by create_all."""
    __tablename__ = "custom_outfits"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    character_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    world_id: Mapped[str] = mapped_column(String(32), nullable=False, default='default', index=True)
    category: Mapped[str] = mapped_column(String(16), nullable=False, default='casual')
    title: Mapped[str] = mapped_column(String(80), nullable=False)
    top_item: Mapped[str] = mapped_column(String(200), nullable=False, default='')
    bottom_item: Mapped[str] = mapped_column(String(200), nullable=False, default='')
    prompt_description: Mapped[str] = mapped_column(Text, nullable=False, default='')
    required_level: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    enforce_underwear: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class CharacterPersonalityOverride(Base):
    """V3.75.6: admin-edited personality of a heroine. scope 'global' = every user, 'admin_only' = admin chats only
    (a test before the roll-out). One row per (character, scope). Table is auto-created by create_all."""
    __tablename__ = "character_personality_overrides"
    __table_args__ = (UniqueConstraint("character_id", "scope", name="uq_personality_override"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    character_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    scope: Mapped[str] = mapped_column(String(12), nullable=False)
    custom_personality: Mapped[str] = mapped_column(Text, nullable=False, default="")
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class AdminSetting(Base):
    """V3.77.9: owner-level switches that must survive a redeploy (Arli AI test route: key and on/off).
    Auto-created by create_all."""
    __tablename__ = "admin_settings"
    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[str] = mapped_column(Text, nullable=False, default="")
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class UserMemory(Base):
    """V3.111.0: long memory about HIM, per (user, girl) — never shared between heroines.
    profile / life / preference / bond live until replaced; event expires (3–7 days)."""
    __tablename__ = "user_memories"
    __table_args__ = (UniqueConstraint("user_id", "character_id", "fact_key", name="uq_user_memory_key"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    character_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    category: Mapped[str] = mapped_column(String(16), default="life")
    fact_key: Mapped[str] = mapped_column(String(64), nullable=False)
    fact_text: Mapped[str] = mapped_column(String(160), nullable=False)
    importance: Mapped[int] = mapped_column(Integer, default=2)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    last_mentioned_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class WorldEvent(Base):
    """V3.116.46 (ТЗ ①, «📖 Память → События»): world_event_log — what happened in one run (забег) of a world for a
    (user, girl) pair: places, outfits, chapters, chat promises / secrets, photo moments; later choices, bribes and
    crises. ``pinned`` rows (choice / bribe / crisis / chapter) are never deleted — the ending stands on them."""
    __tablename__ = "world_events"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    telegram_id: Mapped[str] = mapped_column(String(32), index=True)
    character_id: Mapped[str] = mapped_column(String(64), index=True)
    world_id: Mapped[str] = mapped_column(String(24), default="")
    run: Mapped[int] = mapped_column(Integer, default=1)
    chapter: Mapped[int] = mapped_column(Integer, default=0)
    kind: Mapped[str] = mapped_column(String(16), default="event")
    text: Mapped[str] = mapped_column(String(240), default="")
    photo: Mapped[str] = mapped_column(String(255), default="")
    src: Mapped[str] = mapped_column(String(8), default="sys")
    pinned: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class NpcMemory(Base):
    """V3.116.46 (ТЗ ①, «📖 Память → Персонажи»): npc_memory_state — what one side character of a world run knows
    about the two of them: status no / sus / know, suspicion 0–100, bribes taken, a short quote about him."""
    __tablename__ = "npc_memory"
    __table_args__ = (UniqueConstraint("telegram_id", "character_id", "world_id", "run", "npc_key", name="uq_npc_memory"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    telegram_id: Mapped[str] = mapped_column(String(32), index=True)
    character_id: Mapped[str] = mapped_column(String(64), index=True)
    world_id: Mapped[str] = mapped_column(String(24), default="")
    run: Mapped[int] = mapped_column(Integer, default=1)
    npc_key: Mapped[str] = mapped_column(String(40), default="")
    name: Mapped[str] = mapped_column(String(40), default="")
    emoji: Mapped[str] = mapped_column(String(8), default="")
    role: Mapped[str] = mapped_column(String(80), default="")
    status: Mapped[str] = mapped_column(String(8), default="no")
    suspicion: Mapped[int] = mapped_column(Integer, default=0)
    bribes: Mapped[int] = mapped_column(Integer, default=0)
    seen: Mapped[int] = mapped_column(Integer, default=0)
    quote: Mapped[str] = mapped_column(String(200), default="")
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class ChapterSummary(Base):
    """V3.116.46 (ТЗ ①, «📖 Память → Главы»): chapter_summaries — a short retelling written when a chapter of a world
    run ends; the chat prompt reads them so she remembers the plot."""
    __tablename__ = "chapter_summaries"
    __table_args__ = (UniqueConstraint("telegram_id", "character_id", "world_id", "run", "n", name="uq_chapter_summary"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    telegram_id: Mapped[str] = mapped_column(String(32), index=True)
    character_id: Mapped[str] = mapped_column(String(64), index=True)
    world_id: Mapped[str] = mapped_column(String(24), default="")
    run: Mapped[int] = mapped_column(Integer, default=1)
    n: Mapped[int] = mapped_column(Integer, default=1)
    title: Mapped[str] = mapped_column(String(80), default="")
    tone: Mapped[str] = mapped_column(String(24), default="")
    summary: Mapped[str] = mapped_column(String(600), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class WorldEnding(Base):
    """V3.116.48 (ТЗ ③, «🏆 Концовки»): an ending of a world he opened — kept for good across runs and heroines
    (the album); the first opening of each one pays its reward once."""
    __tablename__ = "world_endings"
    __table_args__ = (UniqueConstraint("telegram_id", "world_id", "ending", name="uq_world_ending"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    telegram_id: Mapped[str] = mapped_column(String(32), index=True)
    world_id: Mapped[str] = mapped_column(String(24), default="")
    ending: Mapped[str] = mapped_column(String(8), default="")
    character_id: Mapped[str] = mapped_column(String(64), default="")
    run: Mapped[int] = mapped_column(Integer, default=1)
    title: Mapped[str] = mapped_column(String(80), default="")
    epilogue: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class AnimeArt(Base):
    """V3.116.61: the anime version of a heroine's storefront card (drawn once on NanoGPT from her card photo).
    Bytes live in PostgreSQL; data/anime_art/<id>.<ext> is only a disk cache (web has no volume)."""
    __tablename__ = "anime_art"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    character_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    ext: Mapped[str] = mapped_column(String(8), default=".jpg")
    image_bytes: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    model: Mapped[str] = mapped_column(String(96), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class AnimeMode(Base):
    """V3.116.61: he opened this heroine from the «Аниме» tab — her photos are drawn as anime for him."""
    __tablename__ = "anime_mode"
    __table_args__ = (UniqueConstraint("telegram_id", "character_id", name="uq_anime_mode"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, index=True, nullable=False)
    character_id: Mapped[str] = mapped_column(String(64), nullable=False)
    on: Mapped[bool] = mapped_column(Boolean, default=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class ContentTranslation(Base):
    """V3.116.70: one server text (a card bio, a world line, a mission…) translated into an app language —
    the runtime cache behind services/content_i18n (the shipped data/i18n/<lang>.json covers the known texts)."""
    __tablename__ = "content_translations"
    __table_args__ = (UniqueConstraint("lang", "h", name="uq_content_translation"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    lang: Mapped[str] = mapped_column(String(8), index=True, default="")
    h: Mapped[str] = mapped_column(String(40), default="")
    src: Mapped[str] = mapped_column(Text, default="")
    dst: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

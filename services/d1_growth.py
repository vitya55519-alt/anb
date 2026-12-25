"""V3.71.7: D1/D7 retention bundle: daily streak, the sleep hook promise and
the auto-assigned first heroine.

State is durable and lives in ProductEvent rows (DialogStore rows are swept
within a day). Calendar days are Moscow days.
"""
from __future__ import annotations

import json
import logging
import threading
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from models.app_models import ProductEvent, Subscription, User
from services.db import SessionLocal

logger = logging.getLogger(__name__)

MSK = timedelta(hours=3)
STREAK_REWARDS = {2: 100, 3: 150, 7: 300}
STREAK_TEXTS = {
    2: '🔥 2 дня подряд вместе! Держи 100 🍑 на моё фото',
    3: '🔥 3 дня подряд! Ты мне уже не чужой — забирай бонус 150 🍑',
    7: '👑 Неделя вместе без перерывов! Подарок от меня: 300 🍑 на любую твою фантазию',
}
SLEEP_HOOK_PEACHES = 100
SLEEP_HOOK_WINDOW_H = 36
SLEEP_HOOK_TEXT = ('Я уже засыпаю... Но я подготовила для тебя кое-что личное. '
                   'Зайди ко мне завтра утром — подарю тебе 100 🍑 на личное фото '
                   'и расскажу, что мне приснилось 💋')
SLEEP_HOOK_CLAIM_TEXT = ('Ты вернулся! Как и обещала — закинула тебе 100 🍑 на фото. '
                         'Заказывай, какой меня хочешь увидеть 😉')
AUTO_POOL = ('amira_01', 'agata_01', 'jina_01')
CLIENT_EVENTS = ('onboarding_auto_chat_opened', 'onboarding_quick_reply_used')

_lock = threading.Lock()


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def msk_date(at: datetime):
    """Moscow calendar date of a naive-UTC datetime."""
    return (at + MSK).date()


def _meta(row) -> dict:
    try:
        return json.loads(row.metadata_json or '{}') or {}
    except Exception:
        return {}


def _uid(s, telegram_id):
    return s.scalar(select(User.id).where(User.telegram_id == str(telegram_id)))


def _track(uid, name, meta):
    from services.analytics_service import track_event
    track_event(uid, name, metadata=meta)


def _last_event(s, uid, name):
    return s.scalar(select(ProductEvent).where(
        ProductEvent.user_id == uid, ProductEvent.event_name == name,
    ).order_by(ProductEvent.id.desc()).limit(1))


# ---------------------------------------------------------------- streak
def next_streak(last_date, last_day: int, today) -> int:
    """Pure rule: written yesterday +1, a gap resets to 1, today unchanged."""
    if last_date is None:
        return 1
    delta = (today - last_date).days
    if delta <= 0:
        return max(1, int(last_day or 1))
    if delta == 1:
        return int(last_day or 0) + 1
    return 1


def streak_days(telegram_id, now: datetime | None = None) -> int:
    """Current streak for the header (0 when it already broke)."""
    now = now or _now()
    try:
        with SessionLocal() as s:
            uid = _uid(s, telegram_id)
            row = _last_event(s, uid, 'daily_streak_tick') if uid else None
            if not row:
                return 0
            if (msk_date(now) - msk_date(row.created_at)).days > 1:
                return 0
            return int(_meta(row).get('day') or 0)
    except Exception:
        logger.debug('streak_days failed', exc_info=True)
        return 0


def tick_streak(telegram_id, now: datetime | None = None) -> dict | None:
    """Call on the user's message. The first message of a Moscow day moves the
    streak; days 2/3/7 pay once per cycle. Returns {'day','peaches','text'}
    when a reward was granted, else None."""
    now = now or _now()
    with _lock:
        try:
            with SessionLocal() as s:
                uid = _uid(s, telegram_id)
                if not uid:
                    return None
                row = _last_event(s, uid, 'daily_streak_tick')
                last_date = msk_date(row.created_at) if row else None
                last_day = int(_meta(row).get('day') or 0) if row else 0
                today = msk_date(now)
                if last_date == today:
                    return None
                day = next_streak(last_date, last_day, today)
                cycle_start = today - timedelta(days=day - 1)
                s.add(ProductEvent(user_id=uid, event_name='daily_streak_tick', value=float(day),
                                   metadata_json=json.dumps({'day': day, 'date': today.isoformat()}),
                                   created_at=now))
                s.commit()
        except Exception:
            logger.warning('streak tick failed user=%s', telegram_id, exc_info=True)
            return None
    peaches = STREAK_REWARDS.get(day, 0)
    if not peaches:
        return None
    try:
        from services.payments import grant_photo_credits
        res = grant_photo_credits(int(telegram_id), peaches,
                                  f'dstreak:{day}:{cycle_start.isoformat()}', bonus=False)
    except Exception:
        logger.warning('streak grant failed user=%s', telegram_id, exc_info=True)
        return None
    if res is None or res < 0:
        return None
    _track(uid, 'daily_streak_reward', {'day': day, 'peaches': peaches})
    return {'day': day, 'peaches': peaches, 'text': STREAK_TEXTS[day]}


# ------------------------------------------------------------ sleep hook
def _has_premium(s, uid) -> bool:
    return bool(s.scalar(select(Subscription.id).where(
        Subscription.user_id == uid, Subscription.status == 'active',
        Subscription.expires_at > _now()).limit(1)))


def offer_sleep_hook(telegram_id, character_id: str, now: datetime | None = None) -> str | None:
    """At the «уснула» stub: once per Moscow day, never for Premium. Records
    the promise and returns her text, or None."""
    now = now or _now()
    try:
        with SessionLocal() as s:
            uid = _uid(s, telegram_id)
            if not uid or _has_premium(s, uid):
                return None
            row = _last_event(s, uid, 'sleep_hook_shown')
            if row and msk_date(row.created_at) == msk_date(now):
                return None
            s.add(ProductEvent(user_id=uid, character_id=character_id or 'anna_01',
                               event_name='sleep_hook_shown',
                               metadata_json=json.dumps({'character_id': character_id}),
                               created_at=now))
            s.commit()
        return SLEEP_HOOK_TEXT
    except Exception:
        logger.warning('sleep hook offer failed user=%s', telegram_id, exc_info=True)
        return None


def window_for(shown_at: datetime) -> tuple[datetime, datetime]:
    """(start, end) in naive UTC: the next Moscow midnight, then 36 hours."""
    local_midnight = datetime.combine(msk_date(shown_at) + timedelta(days=1), datetime.min.time())
    start = local_midnight - MSK
    return start, start + timedelta(hours=SLEEP_HOOK_WINDOW_H)


def claim_sleep_hook(telegram_id, now: datetime | None = None) -> dict | None:
    """Return {'peaches','character_id','text'} once when the promise is due."""
    now = now or _now()
    with _lock:
        try:
            with SessionLocal() as s:
                uid = _uid(s, telegram_id)
                if not uid:
                    return None
                shown = _last_event(s, uid, 'sleep_hook_shown')
                if not shown:
                    return None
                start, end = window_for(shown.created_at)
                if not (start <= now < end):
                    return None
                done = _last_event(s, uid, 'sleep_hook_claimed')
                if done and done.created_at >= shown.created_at:
                    return None
                cid = _meta(shown).get('character_id') or shown.character_id
                reason = f'sleep_hook:{msk_date(shown.created_at).isoformat()}'
        except Exception:
            logger.warning('sleep hook claim failed user=%s', telegram_id, exc_info=True)
            return None
        try:
            from services.payments import grant_photo_credits
            res = grant_photo_credits(int(telegram_id), SLEEP_HOOK_PEACHES, reason, bonus=False)
        except Exception:
            logger.warning('sleep hook grant failed user=%s', telegram_id, exc_info=True)
            return None
        if res is None or res < 0:
            return None
        _track(uid, 'sleep_hook_claimed', {'character_id': cid, 'peaches': SLEEP_HOOK_PEACHES})
        return {'peaches': SLEEP_HOOK_PEACHES, 'character_id': cid, 'text': SLEEP_HOOK_CLAIM_TEXT}


# ----------------------------------------------------------- first heroine
def pinned_girl(payload: str | None, valid=None) -> str | None:
    """The girl a deep link names: char_<id>, src_char_<id>, src_girlday_<id>, or an ad link
    src_<площадка>__<id> (V3.116.82: the channel stays in the source stats, her chat opens)."""
    p = (payload or '').strip().lower()
    cand = ''
    for pre in ('char_', 'src_girlday_', 'src_char_'):
        if p.startswith(pre):
            cand = p[len(pre):]
            break
    else:
        if p.startswith('src_') and '__' in p:
            cand = p.rsplit('__', 1)[1]
    return cand if cand and (valid is None or valid(cand)) else None


def pick_auto_character(telegram_id, payload: str | None = None, valid=None) -> str:
    """Pinned girl from a deep link (see pinned_girl), else a rotation through the three
    top converters by telegram id."""
    cand = pinned_girl(payload, valid)
    if cand:
        return cand
    try:
        n = int(telegram_id)
    except Exception:
        n = 0
    return AUTO_POOL[n % len(AUTO_POOL)]

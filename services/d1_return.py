"""V3.171.4 (ТЗ «удержание D1»): up to two return touches on Day 1 for a fresh account.

Who: registered 12-48 h ago, wrote at least one message on Day 0 and has not come
back on Day 1 (no message and no activity event after registration + 24 h).
Touch 1 (08:00-11:30 local): her morning line about yesterday's talk.
Touch 2 (19:00-21:30 local, only if touch 1 went out and he is still silent): an
evening line with ONE free voice note behind a one-tap button, valid 4 hours.
V3.116.83: the line continues their talk; the spicy teaser is the fallback.

V3.116.83, the first evening (19:00-22:30 local of the day he signed up): quiet for
two hours -> one line from her, about today's talk if he wrote, a short question
if he did not. Once in a lifetime.

The touches ignore the «unanswered» mute and the day norm (the first touch must
not block the second), but never the night quiet hours and never a switched-off
proactive rail. Nothing here needs a migration: flags are product events.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import random

from sqlalchemy import and_, func, or_, select

from models.app_models import Message, ProductEvent, User
from services.db import SessionLocal

ENABLED = os.getenv('D1_RETURN_ENABLED', 'true').strip().lower() not in ('0', 'false', 'no', 'off')
MIN_ACCOUNT_HOURS = 12
MAX_ACCOUNT_HOURS = 48
MORNING_FROM, MORNING_TO = (8, 0), (11, 30)
EVENING_FROM, EVENING_TO = (19, 0), (21, 30)
BONUS_TTL_HOURS = 4

MORNING_EVENT = 'd1_touch_morning_sent'
EVENING_EVENT = 'd1_touch_evening_sent'
USED_EVENT = 'd1_bonus_voice_used'
HOOK_EVENT = 'd1_morning_hook_sent'

TONIGHT_EVENT = 'd0_touch_evening_sent'
TONIGHT_FROM, TONIGHT_TO = (19, 0), (22, 30)
TONIGHT_SILENT_HOURS = 2
TONIGHT_TEXT = {
    'ru': {
        'wrote': (
            'Вечер… я поймала себя на том, что всё ещё думаю о нашем разговоре. Как прошёл остаток твоего дня?',
            'Стемнело, а мне хочется продолжить с того места, где мы остановились 🙂 Ты уже дома?',
        ),
        'silent': (
            'Вечер 🙂 Ты сегодня заглянул и ничего не написал, и теперь мне любопытно. Как прошёл твой день?',
            'Я не обижаюсь, что ты молчал. Но один вопрос всё-таки задам: чего тебе сегодня не хватило?',
        ),
    },
    'en': {
        'wrote': (
            'Evening… I caught myself still thinking about our talk. How was the rest of your day?',
            "It's getting dark and I want to pick up where we stopped 🙂 Are you home yet?",
        ),
        'silent': (
            "Evening 🙂 You dropped by today and didn't write a thing, and now I'm curious. How was your day?",
            "I'm not upset you kept quiet. Just one question though: what was missing from your day?",
        ),
    },
}
VOICE_HINT = {
    'ru': 'И да, я записала тебе голосовое, оно ненадолго 🎧',
    'en': 'Oh, and I recorded you a voice note. It will not wait long 🎧',
}

CALLBACK_PREFIX = 'd1voice:'

MORNING_FALLBACK = {
    'ru': 'Доброе утро ☀️ Я вспомнила вчерашний разговор и улыбаюсь. Продолжим там, где остановились?',
    'en': 'Good morning ☀️ I kept thinking about yesterday and smiling. Shall we pick up where we stopped?',
}
EVENING_TEXT = {
    'ru': 'Я тут записала тебе голосовое… и не уверена, что стоит его отправлять 🙈 Оно только для тебя и ненадолго — послушаешь?',
    'en': "I recorded a voice note for you… and I'm not sure I should send it 🙈 It's only for you, and only for a little while. Want to hear it?",
}

def evening_text(lang: str, key: int) -> str:
    """V3.74.8: a spicy cliffhanger for ru (SPICY_TEASERS, the same pick as her chat hooks),
    plus the voice note as a bonus. The old «записала голосовое…» line returned nobody
    (8 sent, 0 came back), so the first thing he reads is a story he wants to answer."""
    if lang == 'ru':
        try:
            from services import spicy_hooks
            return spicy_hooks.teaser_for(int(key)) + '\n\n' + VOICE_HINT['ru']
        except Exception:
            pass
    return EVENING_TEXT.get(lang, EVENING_TEXT['ru'])


FOLLOW_UP_TEXT = {'ru': 'Ответь мне здесь, я жду 😏', 'en': 'Answer me here, I am waiting 😏'}

EVENING_BUTTON = {'ru': '🎧 Послушать голосовое (бесплатно)', 'en': '🎧 Listen to the voice note (free)'}
VOICE_LINES = {
    'ru': ('Привет… это я. Я весь день думала о нашем разговоре, и знаешь, мне хочется рассказать тебе кое-что, '
           'что я пока никому не говорила. Загляни ко мне — я как раз никуда не спешу.',
           'Эй, ты… Я всё думаю, чем закончился наш вчерашний разговор. Мне правда интересно, что ты хотел сказать дальше. '
           'Я тут, и у меня есть для тебя маленький секрет.'),
    'en': ("Hi… it's me. I've been thinking about our talk all day, and there's something I haven't told anyone yet. "
           "Come by — I'm not in a hurry.",
           "Hey, you… I keep wondering how our talk would have ended. I'm here, and I have a little secret for you."),
}
EXPIRED_TEXT = {'ru': 'Это голосовое уже улетело… напиши мне, и я запишу новое 😉',
                'en': 'That voice note is gone… write to me and I will record another 😉'}
USED_TEXT = {'ru': 'Ты уже его слушал(а) 😉 Заходи ко мне в чат.', 'en': 'You already heard it 😉 Come to my chat.'}


def _now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)


def _zone(tz_name):
    """His timezone; users without one get Moscow time like the rituals."""
    from zoneinfo import ZoneInfo
    name = (tz_name or '').strip()
    return ZoneInfo('Europe/Moscow' if name in ('', 'UTC', 'Etc/UTC', 'GMT') else name)


def local_date(moment: dt.datetime, tz_name) -> dt.date:
    """The calendar date of a naive UTC moment where he lives."""
    try:
        return moment.replace(tzinfo=dt.timezone.utc).astimezone(_zone(tz_name)).date()
    except Exception:
        return moment.date()


def local_hm(tz_name) -> tuple[int, int]:
    """Local (hour, minute); users without a timezone get Moscow time like the rituals."""
    try:
        n = dt.datetime.now(_zone(tz_name))
        return n.hour, n.minute
    except Exception:
        n = dt.datetime.now(dt.timezone.utc)
        return n.hour, n.minute


def in_window(hm: tuple[int, int], start: tuple[int, int], end: tuple[int, int]) -> bool:
    return start <= hm < end


def _lang(value) -> str:
    return 'ru' if (value or 'ru').lower().startswith('ru') else 'en'


def candidates(now: dt.datetime | None = None) -> list[dict]:
    """Silent Day-1 accounts: [{uid, tg, char, name, lang, tz, touched_morning, touched_evening}]."""
    from services.analytics_service import ACTIVE_EVENTS
    now = now or _now()
    with SessionLocal() as s:
        users = s.execute(select(User.id, User.telegram_id, User.selected_character, User.name, User.chat_lang,
                                 User.ui_lang, User.timezone, User.created_at).where(
            User.created_at <= now - dt.timedelta(hours=MIN_ACCOUNT_HOURS),
            User.created_at >= now - dt.timedelta(hours=MAX_ACCOUNT_HOURS),
            User.proactive_enabled == True)).all()  # noqa: E712
        if not users:
            return []
        ids = [u[0] for u in users]
        born = {u[0]: u[7] for u in users}
        wrote_day0 = set()
        back_day1 = set()
        for uid, at in s.execute(select(Message.user_id, Message.created_at).where(
                Message.user_id.in_(ids), Message.role == 'user')).all():
            b = born.get(uid)
            if not b or not at:
                continue
            (wrote_day0 if at <= b + dt.timedelta(hours=24) else back_day1).add(uid)
        for uid, at in s.execute(select(ProductEvent.user_id, ProductEvent.created_at).where(
                ProductEvent.user_id.in_(ids), ProductEvent.event_name.in_(ACTIVE_EVENTS),
                ProductEvent.created_at >= now - dt.timedelta(hours=MAX_ACCOUNT_HOURS))).all():
            b = born.get(uid)
            if b and at and at > b + dt.timedelta(hours=24):
                back_day1.add(uid)
        marks: dict[int, set[str]] = {}
        for uid, name in s.execute(select(ProductEvent.user_id, ProductEvent.event_name).where(
                ProductEvent.user_id.in_(ids), ProductEvent.event_name.in_((MORNING_EVENT, EVENING_EVENT)))).all():
            marks.setdefault(uid, set()).add(name)
    out = []
    for uid, tg, char, name, chat_lang, ui_lang, tz, _created in users:
        if uid not in wrote_day0 or uid in back_day1:
            continue
        try:
            tg_id = int(tg)
        except (TypeError, ValueError):
            continue
        m = marks.get(uid, set())
        out.append({'uid': uid, 'tg': tg_id, 'char': (char or '').strip(), 'name': name or '',
                    'lang': _lang(chat_lang or ui_lang), 'tz': tz,
                    'touched_morning': MORNING_EVENT in m, 'touched_evening': EVENING_EVENT in m})
    return out


def due_touch(c: dict) -> str | None:
    """'morning' / 'evening' / None for one candidate at this moment."""
    from services.push_governor import in_quiet_hours
    hm = local_hm(c.get('tz'))
    if in_quiet_hours(hm[0]):
        return None
    if not c['touched_morning'] and in_window(hm, MORNING_FROM, MORNING_TO):
        return 'morning'
    if c['touched_morning'] and not c['touched_evening'] and in_window(hm, EVENING_FROM, EVENING_TO):
        return 'evening'
    return None


def first_day(uid: int, tz_name, now: dt.datetime | None = None) -> bool:
    """Is today (his calendar) the day he signed up? The first evening belongs to
    ``tonight_candidates``, so the template evening ritual stays out of it."""
    with SessionLocal() as s:
        created = s.scalar(select(User.created_at).where(User.id == uid))
    return bool(created) and local_date(created, tz_name) == local_date(now or _now(), tz_name)


def tonight_candidates(now: dt.datetime | None = None) -> list[dict]:
    """Signed up today, quiet for the last two hours, no first-evening line yet:
    [{uid, tg, char, name, lang, tz, wrote}] where wrote = messages he sent."""
    from services.analytics_service import ACTIVE_EVENTS
    now = now or _now()
    quiet_since = now - dt.timedelta(hours=TONIGHT_SILENT_HOURS)
    with SessionLocal() as s:
        users = s.execute(select(User.id, User.telegram_id, User.selected_character, User.name, User.chat_lang,
                                 User.ui_lang, User.timezone, User.created_at).where(
            User.created_at <= quiet_since,
            User.created_at >= now - dt.timedelta(hours=24),
            or_(User.last_active_at.is_(None), User.last_active_at <= quiet_since),
            User.day1_hook_at.is_(None),          # she already wrote to him on her own today
            User.proactive_enabled == True)).all()  # noqa: E712
        users = [u for u in users if local_date(u[7], u[6]) == local_date(now, u[6])]
        if not users:
            return []
        ids = [u[0] for u in users]
        skip = set(s.scalars(select(ProductEvent.user_id).where(
            ProductEvent.user_id.in_(ids),
            or_(ProductEvent.event_name == TONIGHT_EVENT,
                and_(ProductEvent.event_name.in_(ACTIVE_EVENTS), ProductEvent.created_at > quiet_since)))).all())
        wrote: dict[int, int] = {}
        for uid, count, last in s.execute(select(Message.user_id, func.count(Message.id), func.max(Message.created_at))
                                          .where(Message.user_id.in_(ids), Message.role == 'user')
                                          .group_by(Message.user_id)).all():
            wrote[uid] = int(count)
            if last and last > quiet_since:
                skip.add(uid)
    out = []
    for uid, tg, char, name, chat_lang, ui_lang, tz, _created in users:
        if uid in skip:
            continue
        try:
            tg_id = int(tg)
        except (TypeError, ValueError):
            continue
        out.append({'uid': uid, 'tg': tg_id, 'char': (char or '').strip(), 'name': name or '',
                    'lang': _lang(chat_lang or ui_lang), 'tz': tz, 'wrote': wrote.get(uid, 0)})
    return out


def tonight_due(c: dict) -> bool:
    from services.push_governor import in_quiet_hours
    hm = local_hm(c.get('tz'))
    return not in_quiet_hours(hm[0]) and in_window(hm, TONIGHT_FROM, TONIGHT_TO)


def tonight_text(lang: str, wrote: bool) -> str:
    pool = TONIGHT_TEXT.get(lang, TONIGHT_TEXT['ru'])
    return random.choice(pool['wrote' if wrote else 'silent'])


def mark(uid: int, event: str, character_id: str, metadata: dict | None = None) -> None:
    with SessionLocal() as s:
        s.add(ProductEvent(user_id=uid, character_id=character_id or 'anna_01', event_name=event,
                           metadata_json=json.dumps(metadata or {}), created_at=_now()))
        s.commit()


def evening_expires(now: dt.datetime | None = None) -> str:
    return ((now or _now()) + dt.timedelta(hours=BONUS_TTL_HOURS)).isoformat()


def bonus_state(uid: int, now: dt.datetime | None = None) -> str:
    """'active' (free voice waiting), 'used', 'expired' or 'none' (d1_bonus_voice flag)."""
    now = now or _now()
    with SessionLocal() as s:
        row = s.execute(select(ProductEvent.created_at, ProductEvent.metadata_json).where(
            ProductEvent.user_id == uid, ProductEvent.event_name == EVENING_EVENT)
            .order_by(ProductEvent.created_at.desc()).limit(1)).first()
        if not row:
            return 'none'
        used = s.scalar(select(ProductEvent.id).where(
            ProductEvent.user_id == uid, ProductEvent.event_name == USED_EVENT,
            ProductEvent.created_at >= row[0]).limit(1))
    if used:
        return 'used'
    try:
        expires = dt.datetime.fromisoformat(json.loads(row[1] or '{}').get('expires_at', ''))
    except Exception:
        expires = row[0] + dt.timedelta(hours=BONUS_TTL_HOURS)
    return 'active' if now <= expires else 'expired'


def voice_line(lang: str) -> str:
    return random.choice(VOICE_LINES.get(lang, VOICE_LINES['ru']))


def _came_back(s, rows) -> int:
    """How many of [(uid, sent_at)] wrote or opened the app within 24 h after the line."""
    from services.analytics_service import ACTIVE_EVENTS
    back = 0
    for uid, at in rows:
        end = at + dt.timedelta(hours=24)
        hit = s.scalar(select(ProductEvent.id).where(
            ProductEvent.user_id == uid, ProductEvent.event_name.in_(ACTIVE_EVENTS + (USED_EVENT,)),
            ProductEvent.created_at > at, ProductEvent.created_at <= end).limit(1))
        if not hit:
            hit = s.scalar(select(Message.id).where(
                Message.user_id == uid, Message.role == 'user',
                Message.created_at > at, Message.created_at <= end).limit(1))
        back += 1 if hit else 0
    return back


def stats(since: dt.datetime) -> dict:
    """Weekly numbers: evening lines sent (first day and day one) and how many of those men came back
    (wrote or opened the app) within 24 h after the line."""
    with SessionLocal() as s:
        def sent(event):
            return s.execute(select(ProductEvent.user_id, func.min(ProductEvent.created_at)).where(
                ProductEvent.event_name == event, ProductEvent.created_at >= since)
                .group_by(ProductEvent.user_id)).all()
        rows, tonight = sent(EVENING_EVENT), sent(TONIGHT_EVENT)
        morning = int(s.scalar(select(func.count(func.distinct(ProductEvent.user_id))).where(
            ProductEvent.event_name == MORNING_EVENT, ProductEvent.created_at >= since)) or 0)
        return {'morning': morning, 'evening': len(rows), 'back': _came_back(s, rows),
                'tonight': len(tonight), 'tonight_back': _came_back(s, tonight)}


# ── «крючок на завтрашнее утро» (prompt block, once in the first session) ──
HOOK_BLOCK = (
    '[ЗАДАЧА НА ЭТОТ ОТВЕТ: КРЮЧОК НА ЗАВТРАШНЕЕ УТРО]\n'
    'Вы уже хорошо разговорились в первой переписке. В конце этого ответа органично оставь конкретную '
    'эмоциональную интригу или незавершённую мысль специально на завтрашнее утро, чтобы собеседнику '
    'захотелось вернуться к тебе после сна.\n\n'
    'ПРАВИЛА:\n'
    '- Не пиши сухие шаблоны вроде «напиши мне завтра» или «буду ждать тебя утром».\n'
    '- Привяжи интригу к вашему текущему разговору, своему характеру или тому, что ты собираешься '
    'сделать/записать для него утром (секрет, голосовое, признание, продолжение вашей игры).\n'
    '- Уложись в 1–2 живых предложения в конце реплики, сохраняя свой стиль и не ломая ритм диалога.'
)
HOOK_MIN_PRIOR, HOOK_MAX_PRIOR = 7, 9      # prior user messages -> this is his 8th..10th
HOOK_MAX_ACCOUNT_HOURS = 24


def hook_block(db_user_id: int, now: dt.datetime | None = None) -> str:
    """The hook block for his 8th-10th message in the first 24 h, ONCE per user
    (flag d1_morning_hook_sent). '' when it does not apply. Spends the flag."""
    if not ENABLED or not db_user_id:
        return ''
    now = now or _now()
    try:
        with SessionLocal() as s:
            created = s.scalar(select(User.created_at).where(User.id == int(db_user_id)))
            if not created or now - created > dt.timedelta(hours=HOOK_MAX_ACCOUNT_HOURS):
                return ''
            prior = int(s.scalar(select(func.count(Message.id)).where(
                Message.user_id == int(db_user_id), Message.role == 'user')) or 0)
            if not (HOOK_MIN_PRIOR <= prior <= HOOK_MAX_PRIOR):
                return ''
            if s.scalar(select(ProductEvent.id).where(
                    ProductEvent.user_id == int(db_user_id), ProductEvent.event_name == HOOK_EVENT).limit(1)):
                return ''
        mark(int(db_user_id), HOOK_EVENT, '', {'prior_messages': prior})
        return HOOK_BLOCK
    except Exception:
        return ''

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select

from config import ACTIVATION_MIN_MESSAGES, CHARACTER_ID, DAILY_IMAGE_BUDGET_USD, MONTHLY_IMAGE_BUDGET_USD
from models.app_models import ProductEvent, StarTransaction, Subscription, User, Message
from models.photo_models import PhotoDelivery
from services.db import SessionLocal


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


#: V3.167.5 §9 (владелец ТЗ): «push_sent(rail, reason)» — одна каноническая
#: лента вместо двадцати четырёх имён, которые сейчас надо знать наизусть,
#: чтобы спросить «сколько раз она написала первой». Пишется сама на каждом
#: физическом событии рельса, поэтому ни один из 24 вызовов трогать не пришлось.
PUSH_SENT_EVENT = 'push_sent'
_RAIL_BY_PUSH_EVENT: dict[str, str] | None = None


def _push_rail(event_name: str) -> str:
    global _RAIL_BY_PUSH_EVENT
    if _RAIL_BY_PUSH_EVENT is None:
        try:
            from services import push_governor
            _RAIL_BY_PUSH_EVENT = {str(e): str(fam)
                                   for fam, names in push_governor.FAMILY_EVENTS.items()
                                   for e in names}
        except Exception:
            _RAIL_BY_PUSH_EVENT = {}
    return _RAIL_BY_PUSH_EVENT.get(str(event_name) or '', '')


def track_event(user_id: int | None, event_name: str, *, value: float = 0.0, metadata: dict | None = None, character_id: str = CHARACTER_ID) -> None:
    """Best-effort product analytics. Never raise into user-facing flows.

    V3.167.5: a push of any rail gets a second, canonical row (`push_sent`)
    carrying its rail family and the original metadata, so the kitchen asks one
    question instead of enumerating event names. The canonical row is NOT part
    of push_governor.PUSH_EVENTS and must never be added there — the day's
    budget is counted by physical name, and an alias inside that tuple would
    make every push spend two messages of it."""
    try:
        name = str(event_name)[:64]
        meta = metadata or {}
        with SessionLocal() as s:
            s.add(ProductEvent(
                user_id=user_id,
                character_id=character_id,
                event_name=name,
                value=float(value or 0.0),
                metadata_json=json.dumps(meta, ensure_ascii=False),
            ))
            rail = _push_rail(name) if user_id else ''
            if rail:
                s.add(ProductEvent(
                    user_id=user_id,
                    character_id=character_id,
                    event_name=PUSH_SENT_EVENT,
                    value=float(value or 0.0),
                    metadata_json=json.dumps({**meta, 'rail': rail, 'kind': name},
                                             ensure_ascii=False),
                ))
            s.commit()
    except Exception:
        return


def image_spend_window() -> dict:
    now = _now()
    day_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    with SessionLocal() as s:
        daily = s.scalar(select(func.coalesce(func.sum(PhotoDelivery.estimated_cost_usd), 0.0)).where(PhotoDelivery.created_at >= day_start)) or 0.0
        monthly = s.scalar(select(func.coalesce(func.sum(PhotoDelivery.estimated_cost_usd), 0.0)).where(PhotoDelivery.created_at >= month_start)) or 0.0
    return {'daily_usd': float(daily), 'monthly_usd': float(monthly)}


def budget_allows_photo() -> tuple[bool, str]:
    spend = image_spend_window()
    if DAILY_IMAGE_BUDGET_USD > 0 and spend['daily_usd'] >= DAILY_IMAGE_BUDGET_USD:
        return False, 'daily_budget'
    if MONTHLY_IMAGE_BUDGET_USD > 0 and spend['monthly_usd'] >= MONTHLY_IMAGE_BUDGET_USD:
        return False, 'monthly_budget'
    return True, 'ok'


# V3.59.0: «came back» means ANY action the user started — not only a text
# typed in the bot chat. Most people live in the Mini App now (chat, dates,
# stories, studio), and the old bot-only rule reported D1 ≈ 1% for users who
# were in fact coming back every day. Pushes the bot itself sends are excluded.
ACTIVE_EVENTS = (
    'chat_user_message', 'webapp_opened', 'webapp_chat_message', 'webapp_chat_media',
    'webapp_date_delivered', 'quest_route_completed', 'quest_beat_completed',
    'daily_quest_claimed', 'gallery_opened', 'photo_requested', 'webapp_picture_generated',
    'webapp_studio_video_generated', 'apartment_action', 'proactive_replied', 'stars_purchase',
)


def _retention_rate(day: int, activated_only: bool = False) -> float:
    """Cohort retention: the user did something themselves in the 24h window starting at day N."""
    return retention_split(day, activated_only=activated_only)


def retention_split(day: int, *, activated_only: bool = False,
                    activated: set[int] | None = None) -> float:
    """Возврат на N-е сутки. V3.167.5 §9 (владелец ТЗ): D1/D7 считаются ещё и
    по когорте «дошёл до ACTIVATION_MIN_MESSAGES своих сообщений» — отдельным
    числом, не в общем бленде: у владельца 354 аккаунта из 711 не написали
    ни разу, и в общем знаменателе её день тонет в тех, кто ничего не начал.

    `activated` передаётся из админ-снимка, чтобы когорта за сутки считалась
    один раз на все три срока, а не по новому проходу на каждый."""
    now = _now()
    window_start_age = day + 1
    cohort_since = now - timedelta(days=30)
    eligible_before = now - timedelta(days=window_start_age)
    with SessionLocal() as s:
        users = s.scalars(select(User).where(User.created_at >= cohort_since, User.created_at <= eligible_before)).all()
        if activated_only:
            ids = activated if activated is not None else activated_ids(s, [u.id for u in users])
            users = [u for u in users if u.id in ids]
        if not users:
            return 0.0
        retained = 0
        for u in users:
            start = u.created_at + timedelta(days=day)
            end = start + timedelta(days=1)
            hit = s.scalar(select(func.count(ProductEvent.id)).where(ProductEvent.user_id == u.id, ProductEvent.event_name.in_(ACTIVE_EVENTS), ProductEvent.created_at >= start, ProductEvent.created_at < end)) or 0
            if hit:
                retained += 1
    return retained / len(users) * 100.0


def d1_recent(days: int = 7, min_age_hours: int = 24) -> dict:
    """V3.171.4 (ТЗ): D1 по свежей когорте. Когорта: /start от `min_age_hours`
    до `days` суток назад (младше суток в знаменатель не входят). Формула
    возврата та же, что у D1 (30д): событие из ACTIVE_EVENTS в окне
    [создан + 1 сутки, создан + 2 суток). `wrote` — доля среди тех, кто написал
    хотя бы одно сообщение."""
    now = _now()
    out = {'all': 0.0, 'wrote': 0.0, 'cohort': 0, 'wrote_cohort': 0}
    with SessionLocal() as s:
        users = [(int(uid), created) for uid, created in s.execute(
            select(User.id, User.created_at).where(
                User.created_at >= now - timedelta(days=days),
                User.created_at <= now - timedelta(hours=min_age_hours))).all() if created]
        if not users:
            return out
        ids = [uid for uid, _ in users]
        born = dict(users)
        wrote = {int(r[0]) for r in s.execute(
            select(Message.user_id).where(Message.user_id.in_(ids), Message.role == 'user').distinct()).all()}
        back: set[int] = set()
        for uid, at in s.execute(select(ProductEvent.user_id, ProductEvent.created_at).where(
                ProductEvent.user_id.in_(ids), ProductEvent.event_name.in_(ACTIVE_EVENTS),
                ProductEvent.created_at >= now - timedelta(days=days + 2))).all():
            started = born.get(int(uid))
            if started and at and 1 <= int((at - started).total_seconds() // 86400) < 2:
                back.add(int(uid))
    out['cohort'] = len(ids)
    out['all'] = len(back) / len(ids) * 100.0
    w = [u for u in ids if u in wrote]
    out['wrote_cohort'] = len(w)
    out['wrote'] = (len([u for u in w if u in back]) / len(w) * 100.0) if w else 0.0
    return out


def activated_ids(session, ids: list[int], min_messages: int | None = None) -> set[int]:
    """Активация по ТЗ: он сам написал ≥12 сообщений. Всего за всё время, а не
    «успел за сутки»: цифра отвечает на вопрос «кто вообще дошёл», и в неё
    попадают оба места — бот и Mini App, у них одна таблица сообщений."""
    if not ids:
        return set()
    wanted = int(min_messages if min_messages is not None else ACTIVATION_MIN_MESSAGES)
    rows = session.execute(
        select(Message.user_id, func.count(Message.id))
        .where(Message.user_id.in_(ids), Message.role == 'user')
        .group_by(Message.user_id)).all()
    return {int(uid) for uid, n in rows if int(n or 0) >= wanted}


def retention_cohorts(days=(1, 3, 7), *, activated: set[int] | None = None) -> dict:
    """{сутки: {'all': %, 'дошёл до 12+': %}} — одним проходом по когорте, а не
    тремя: экран кухни дёргают руками, и лишний обход таблицы событий на каждый
    срок ему ни к чему."""
    now = _now()
    cohort_since = now - timedelta(days=30)
    want = sorted({int(d) for d in days if int(d) > 0})
    out = {d: {'all': 0.0, 'activated': 0.0, 'cohort': 0, 'activated_cohort': 0} for d in want}
    with SessionLocal() as s:
        users = [(int(uid), created) for uid, created in s.execute(
            select(User.id, User.created_at).where(User.created_at >= cohort_since)).all()
            if created]
        if not users:
            return out
        ids = [uid for uid, _ in users]
        act = activated if activated is not None else activated_ids(s, ids)
        born = dict(users)
        hits: dict[int, set[int]] = {d: set() for d in want}
        for uid, at in s.execute(select(ProductEvent.user_id, ProductEvent.created_at).where(
                ProductEvent.user_id.in_(ids),
                ProductEvent.event_name.in_(ACTIVE_EVENTS),
                ProductEvent.created_at >= cohort_since)).all():
            started = born.get(int(uid))
            if not started or not at:
                continue
            age = int((at - started).total_seconds() // 86400)
            if age in hits:
                hits[age].add(int(uid))
        for d in want:
            elig = [uid for uid, created in users if created <= now - timedelta(days=d + 1)]
            if not elig:
                continue
            lit = [uid for uid in elig if uid in act]
            out[d]['cohort'] = len(elig)
            out[d]['activated_cohort'] = len(lit)
            out[d]['all'] = len(hits[d] & set(elig)) / len(elig) * 100.0
            out[d]['activated'] = (len(hits[d] & set(lit)) / len(lit) * 100.0) if lit else 0.0
    return out


def _denial_event() -> str:
    try:
        from services import push_governor
        return push_governor.DENIAL_EVENT
    except Exception:
        return 'push_denied'


def rail_activity(days: int = 1) -> dict:
    """§9 целиком на одном экране: сколько заговорила каждая рельса, сколько её
    держали и по какой причине, + два числа из DoD владельца (доля аккаунтов,
    получивших ≥1 событие её дня в первые сутки, и доля ответов на них).

    Лента каноническая (`push_sent` / `push_denied`), рельс и причина живут в
    metadata — поэтому здесь просто считываются строки за окно."""
    window = max(1, int(days or 1))
    since = _now() - timedelta(days=window)
    denial = _denial_event()
    sent: dict[str, int] = {}
    held: dict[str, int] = {}
    reasons: dict[str, int] = {}
    shown = replied = 0
    with SessionLocal() as s:
        for name, blob in s.execute(select(ProductEvent.event_name, ProductEvent.metadata_json).where(
                ProductEvent.created_at >= since,
                ProductEvent.event_name.in_((PUSH_SENT_EVENT, denial,
                                             'life_event_shown', 'life_event_replied')))).all():
            try:
                meta = json.loads(blob or '{}')
            except Exception:
                meta = {}
            rail = str(meta.get('rail') or 'other')
            if name == PUSH_SENT_EVENT:
                sent[rail] = sent.get(rail, 0) + 1
            elif name == denial:
                held[rail] = held.get(rail, 0) + 1
                key = f"{rail}:{meta.get('reason') or '?'}"
                reasons[key] = reasons.get(key, 0) + 1
            elif name == 'life_event_shown':
                shown += 1
            elif name == 'life_event_replied':
                replied += 1
        # DoD: ≥70% аккаунтов получили её событие в первые сутки после /start.
        cohort = s.execute(select(User.id, User.created_at).where(
            User.created_at >= _now() - timedelta(days=30))).all()
        first_event = {int(uid): at for uid, at in s.execute(
            select(ProductEvent.user_id, func.min(ProductEvent.created_at)).where(
                ProductEvent.event_name == 'life_event_shown').group_by(ProductEvent.user_id)).all()}
    lit = sum(1 for uid, created in cohort
              if created and int(uid) in first_event
              and timedelta(0) <= (first_event[int(uid)] - created) <= timedelta(days=1))
    cohort_size = len(cohort)
    return {
        'days': window,
        'sent_by_rail': sent, 'held_by_rail': held, 'held_by_reason': reasons,
        'life_shown': shown, 'life_replied': replied,
        'event_reply_rate': (replied / shown * 100.0) if shown else 0.0,
        'cohort_30d': cohort_size, 'event_first_day': lit,
        'activation_rate': (lit / cohort_size * 100.0) if cohort_size else 0.0,
    }


#: как назвать рельсу на экране кухни (ключи — FAMILY_EVENTS из push_governor)
RAIL_LABELS = {'life': 'её день', 'ritual': 'утро/вечер', 'scenario': 'карточка',
               'marketing': 'замолчание', 'other': 'прочее'}
DENIAL_LABELS = {'night': 'ночь', 'burst': 'кучей', 'daily': 'норма дня', 'muted': 'muted', 'unanswered': 'без ответа'}


def format_rail_lines(rails: dict) -> list[str]:
    """Строки для экрана «Статистика пользователей»: кто заговорил, кого и
    почему придержали, и два числа из DoD."""
    sent, held, reasons = (rails.get('sent_by_rail') or {}), (rails.get('held_by_rail') or {}), \
        (rails.get('held_by_reason') or {})
    out = ['📣 её ход за сутки: ' + (' · '.join(
        f'{RAIL_LABELS.get(k, k)} {v}' for k, v in sorted(sent.items(), key=lambda kv: -kv[1])) or 'тишина')]
    if held:
        out.append('✋ придержали: ' + ' · '.join(
            f'{RAIL_LABELS.get(k, k)} {v}' for k, v in sorted(held.items(), key=lambda kv: -kv[1])))
    if reasons:
        # V3.112.0: keys are «rail:reason»; the screen showed «ночь 103 · ночь 57 · ночь 1».
        # One total per reason, the rails it came from in brackets.
        by: dict[str, dict[str, int]] = {}
        for p, n in reasons.items():
            rail, _, why = str(p).rpartition(':')
            d = by.setdefault(why, {})
            d[rail] = d.get(rail, 0) + int(n or 0)
        parts = []
        for why, d in sorted(by.items(), key=lambda kv: -sum(kv[1].values())):
            label = DENIAL_LABELS.get(why, why)
            rows = sorted(d.items(), key=lambda kv: -kv[1])
            if len(rows) == 1:
                rails_txt = RAIL_LABELS.get(rows[0][0], rows[0][0])
            else:
                rails_txt = ', '.join(f'{RAIL_LABELS.get(r, r)} {n}' for r, n in rows)
            parts.append(f'{label} {sum(d.values())}' + (f' ({rails_txt})' if rails_txt else ''))
        out.append('почему: ' + ' · '.join(parts))
    out.append(f'💬 ответы на её день: {rails.get("life_replied", 0)}/{rails.get("life_shown", 0)} '
               f'({rails.get("event_reply_rate", 0.0):.0f}% · надо ≥12%)')
    out.append(f'🎯 событие в первые сутки: {rails.get("event_first_day", 0)}/'
               f'{rails.get("cohort_30d", 0)} новых ({rails.get("activation_rate", 0.0):.0f}% · надо ≥70%)')
    return out


def onboarding_funnel(days: int = 30) -> dict:
    """V3.59.0: where new users drop on day 0 — /start → 18+ consent → first own
    message (bot or app) → came back on day 1. Shares of everyone who pressed /start."""
    since = _now() - timedelta(days=days)
    with SessionLocal() as s:
        ids = [u for u in s.scalars(select(User.id).where(User.created_at >= since)).all()]
        if not ids:
            return {'started': 0, 'consent': 0, 'catalog': 0, 'opened_chat': 0, 'first_message': 0}

        def _reached(names) -> int:
            return s.scalar(select(func.count(func.distinct(ProductEvent.user_id))).where(
                ProductEvent.user_id.in_(ids), ProductEvent.event_name.in_(names))) or 0
        return {
            'started': len(ids),
            'consent': int(_reached(('consent_accepted',))),
            # V3.80.0: the two screens between the 18+ tap and the first message
            'catalog': int(_reached(('onboarding_catalog_opened',))),
            'opened_chat': int(_reached(('onboarding_character_selected',))),
            'first_message': int(_reached(('chat_user_message', 'webapp_chat_message'))),
        }


def admin_snapshot() -> dict:
    now = _now()
    d1 = now - timedelta(days=1)
    d7 = now - timedelta(days=7)
    d30 = now - timedelta(days=30)
    with SessionLocal() as s:
        users_total = s.scalar(select(func.count(User.id))) or 0
        users_24h = s.scalar(select(func.count(User.id)).where(User.last_active_at >= d1)) or 0
        users_7d = s.scalar(select(func.count(User.id)).where(User.last_active_at >= d7)) or 0
        new_7d = s.scalar(select(func.count(User.id)).where(User.created_at >= d7)) or 0
        messages_24h = s.scalar(select(func.count(Message.id)).where(Message.created_at >= d1, Message.role == 'user')) or 0
        photos_24h = s.scalar(select(func.count(PhotoDelivery.id)).where(PhotoDelivery.created_at >= d1)) or 0
        photo_cost_24h = s.scalar(select(func.coalesce(func.sum(PhotoDelivery.estimated_cost_usd), 0.0)).where(PhotoDelivery.created_at >= d1)) or 0.0
        photo_cost_30d = s.scalar(select(func.coalesce(func.sum(PhotoDelivery.estimated_cost_usd), 0.0)).where(PhotoDelivery.created_at >= d30)) or 0.0
        stars_30d = s.scalar(select(func.coalesce(func.sum(StarTransaction.stars), 0)).where(StarTransaction.created_at >= d30)) or 0
        failures_24h = s.scalar(select(func.count(ProductEvent.id)).where(ProductEvent.created_at >= d1, ProductEvent.event_name == 'photo_failed')) or 0
        partial_24h = s.scalar(select(func.count(ProductEvent.id)).where(ProductEvent.created_at >= d1, ProductEvent.event_name == 'photo_partial')) or 0
        photo_requests_24h = s.scalar(select(func.count(ProductEvent.id)).where(ProductEvent.created_at >= d1, ProductEvent.event_name == 'photo_requested')) or 0
        proactive_sent_7d = s.scalar(select(func.count(ProductEvent.id)).where(ProductEvent.created_at >= d7, ProductEvent.event_name == 'proactive_sent')) or 0
        proactive_replied_7d = s.scalar(select(func.count(ProductEvent.id)).where(ProductEvent.created_at >= d7, ProductEvent.event_name == 'proactive_replied')) or 0
        feedback_like_7d = s.scalar(select(func.count(ProductEvent.id)).where(ProductEvent.created_at >= d7, ProductEvent.event_name == 'photo_feedback_like')) or 0
        feedback_dislike_7d = s.scalar(select(func.count(ProductEvent.id)).where(ProductEvent.created_at >= d7, ProductEvent.event_name == 'photo_feedback_dislike')) or 0
        first_frame_avg = s.scalar(select(func.avg(ProductEvent.value)).where(ProductEvent.created_at >= d1, ProductEvent.event_name == 'photo_first_frame_ready')) or 0.0
        # V3.40.0: the owner asked for a real user-statistics screen in the
        # admin panel — signups, paying users, message volume, media mix and
        # the character leaderboard join the beta counters.
        new_24h = s.scalar(select(func.count(User.id)).where(User.created_at >= d1)) or 0
        premium_active = s.scalar(select(func.count(Subscription.id)).where(Subscription.status == 'active', Subscription.expires_at > now)) or 0
        messages_7d = s.scalar(select(func.count(Message.id)).where(Message.created_at >= d7, Message.role == 'user')) or 0
        circles_24h = s.scalar(select(func.count(ProductEvent.id)).where(ProductEvent.created_at >= d1, ProductEvent.event_name == 'circle_delivered')) or 0
        videos_24h = s.scalar(select(func.count(ProductEvent.id)).where(ProductEvent.created_at >= d1, ProductEvent.event_name.like('%_video_delivered'))) or 0
        top_rows = s.execute(
            select(Message.character_id, func.count(Message.id).label('cnt'))
            .where(Message.created_at >= d7, Message.role == 'user')
            .group_by(Message.character_id)
            .order_by(func.count(Message.id).desc())
            .limit(5)
        ).all()
        # V3.47.0: acquisition-source breakdown of new users over the last 30d,
        # so a $100 buy-in is measurable — how many installs each ?start=src_
        # tag produced (organic = empty tag). Empty share: tag groups per source.
        src_rows = s.execute(
            select(User.source_tag, func.count(User.id).label('cnt'))
            .where(User.created_at >= d30)
            .group_by(User.source_tag)
            .order_by(func.count(User.id).desc())
            .limit(20)
        ).all()
        src_rows_window = {}
        for key, since in (('sources_24h', d1), ('sources_7d', d7)):
            src_rows_window[key] = s.execute(
                select(User.source_tag, func.count(User.id).label('cnt'))
                .where(User.created_at >= since)
                .group_by(User.source_tag)
                .order_by(func.count(User.id).desc())
                .limit(12)
            ).all()
    failure_rate = (failures_24h / photo_requests_24h * 100.0) if photo_requests_24h else 0.0
    proactive_reply_rate = (proactive_replied_7d / proactive_sent_7d * 100.0) if proactive_sent_7d else 0.0
    # V3.167.5 §9: бленд и когорта «дошёл до 12+» — одним проходом, и сразу
    # лента рельсов (кто заговорил, кого придержали и почему).
    cohorts = retention_cohorts((1, 3, 7))
    try:
        d1_7 = d1_recent(7)
    except Exception:
        d1_7 = {'all': 0.0, 'wrote': 0.0, 'cohort': 0, 'wrote_cohort': 0}
    rails = rail_activity(1)
    return {
        'users_total': int(users_total), 'users_24h': int(users_24h), 'users_7d': int(users_7d), 'new_7d': int(new_7d),
        'messages_24h': int(messages_24h), 'photos_24h': int(photos_24h), 'photo_requests_24h': int(photo_requests_24h),
        'photo_failures_24h': int(failures_24h), 'photo_partial_24h': int(partial_24h), 'photo_failure_rate': failure_rate,
        'photo_cost_24h': float(photo_cost_24h), 'photo_cost_30d': float(photo_cost_30d), 'stars_30d': int(stars_30d),
        'first_frame_avg_seconds': float(first_frame_avg), 'd1_retention': cohorts[1]['all'], 'd1_retention_7d': d1_7['all'], 'd1_retention_7d_wrote': d1_7['wrote'], 'd1_7d_cohort': d1_7['cohort'],
        'd3_retention': cohorts[3]['all'], 'd7_retention': cohorts[7]['all'],
        'd1_retention_activated': cohorts[1]['activated'], 'd7_retention_activated': cohorts[7]['activated'],
        'activated_cohort_d1': cohorts[1]['activated_cohort'], 'activated_cohort_d7': cohorts[7]['activated_cohort'],
        'rails': rails,
        'proactive_sent_7d': int(proactive_sent_7d), 'proactive_replied_7d': int(proactive_replied_7d), 'proactive_reply_rate': proactive_reply_rate,
        'feedback_like_7d': int(feedback_like_7d), 'feedback_dislike_7d': int(feedback_dislike_7d),
        'new_24h': int(new_24h), 'premium_active': int(premium_active), 'messages_7d': int(messages_7d),
        'circles_24h': int(circles_24h), 'videos_24h': int(videos_24h),
        'top_characters': [[cid, int(cnt)] for cid, cnt in top_rows],
        'sources': [[(tag or 'organic'), int(cnt)] for tag, cnt in src_rows],
        'sources_24h': [[(tag or 'organic'), int(cnt)] for tag, cnt in src_rows_window['sources_24h']],
        'sources_7d': [[(tag or 'organic'), int(cnt)] for tag, cnt in src_rows_window['sources_7d']],
        'funnel': onboarding_funnel(),
        'funnel_7d': onboarding_funnel(7),
        'pay_funnel': pay_funnel(),
        'source_quality': source_quality(),
    }


def source_quality(days: int = 30, limit: int = 8) -> list[list]:
    """V3.64.7: an ad channel is judged by who it brings, not by /start
    taps — per source tag: started, wrote her (bot or app), came back on day 1
    (any own action 24–48h after signup), and paid."""
    since = _now() - timedelta(days=days)
    with SessionLocal() as s:
        users = s.execute(select(User.id, User.source_tag, User.created_at).where(User.created_at >= since)).all()
        if not users:
            return []
        ids = [u.id for u in users]

        def who(names) -> set:
            return set(s.scalars(select(func.distinct(ProductEvent.user_id)).where(
                ProductEvent.user_id.in_(ids), ProductEvent.event_name.in_(names))).all())
        wrote = who(('chat_user_message', 'webapp_chat_message'))
        paid = who(('stars_purchase', 'platega_paid'))
        active = s.execute(select(ProductEvent.user_id, ProductEvent.created_at).where(
            ProductEvent.user_id.in_(ids), ProductEvent.event_name.in_(ACTIVE_EVENTS))).all()
    created = {u.id: u.created_at for u in users}
    back = {uid for uid, at in active
            if timedelta(days=1) <= at - created[uid] < timedelta(days=2)}
    rows: dict[str, list[int]] = {}
    for u in users:
        r = rows.setdefault(u.source_tag or 'organic', [0, 0, 0, 0])
        r[0] += 1
        r[1] += u.id in wrote
        r[2] += u.id in back
        r[3] += u.id in paid
    ranked = sorted(rows.items(), key=lambda kv: -kv[1][0])[:limit]
    return [[tag, *counts] for tag, counts in ranked]


def source_roi(days: int = 30) -> dict:
    """V3.141.0: owner ТЗ (Фаза 2, Задача 3) — net profit per traffic source:
    [payments from users with tag X] − [LLM + image API costs of those users].
    Revenue comes from the purchase ledger (Stars and card alike), costs from
    the spend rows attributed to a telegram_id; USD converts at ROI_USD_RUB.
    Rows written before attribution existed (telegram_id=0) are reported
    separately so the owner sees the blind spot instead of a fake profit."""
    from config import ROI_USD_RUB
    from models.app_models import ImageSpend, LlmUsage
    from services.partner_service import payment_rub_value
    since = _now() - timedelta(days=days)
    day_since = since.date()
    with SessionLocal() as s:
        users = s.execute(select(User.id, User.telegram_id, User.source_tag)).all()
        purchases = s.scalars(select(StarTransaction).where(
            StarTransaction.transaction_type == 'purchase',
            StarTransaction.created_at >= since)).all()
        llm = s.execute(select(LlmUsage.telegram_id, func.sum(LlmUsage.cost_usd))
                        .where(LlmUsage.day >= day_since)
                        .group_by(LlmUsage.telegram_id)).all()
        img = s.execute(select(ImageSpend.telegram_id, func.sum(ImageSpend.cost_usd))
                        .where(ImageSpend.day >= day_since)
                        .group_by(ImageSpend.telegram_id)).all()
    tag_of = {u.id: (u.source_tag or 'organic') for u in users}
    uid_of = {}
    for u in users:
        try:
            uid_of[int(u.telegram_id)] = u.id
        except (TypeError, ValueError):
            pass
    rows: dict[str, dict] = {}

    def bucket(tag: str) -> dict:
        return rows.setdefault(tag, {'revenue': 0.0, 'llm_usd': 0.0, 'image_usd': 0.0,
                                     'payers': set(), 'cost_users': set()})

    for p in purchases:
        b = bucket(tag_of.get(p.user_id, 'organic'))
        b['revenue'] += payment_rub_value(p.product, p.stars, p.provider or 'stars', p.provider_payload)
        b['payers'].add(p.user_id)
    unattributed_usd = 0.0
    for model_rows, key in ((llm, 'llm_usd'), (img, 'image_usd')):
        for tid, cost in model_rows:
            cost = float(cost or 0.0)
            uid = uid_of.get(int(tid or 0))
            if uid is None:
                unattributed_usd += cost
                continue
            b = bucket(tag_of.get(uid, 'organic'))
            b[key] += cost
            b['cost_users'].add(uid)
    out = []
    for tag, b in rows.items():
        cost_rub = (b['llm_usd'] + b['image_usd']) * ROI_USD_RUB
        out.append({
            'tag': tag,
            'revenue_rub': round(b['revenue'], 2),
            'llm_rub': round(b['llm_usd'] * ROI_USD_RUB, 2),
            'image_rub': round(b['image_usd'] * ROI_USD_RUB, 2),
            'cost_rub': round(cost_rub, 2),
            'profit_rub': round(b['revenue'] - cost_rub, 2),
            'payers': len(b['payers']),
            'cost_users': len(b['cost_users']),
        })
    out.sort(key=lambda r: -r['profit_rub'])
    return {'rows': out, 'unattributed_rub': round(unattributed_usd * ROI_USD_RUB, 2),
            'usd_rub': ROI_USD_RUB}


def pay_funnel(days: int = 30) -> dict:
    """V3.62.9: where money is lost — users who saw an offer, opened an
    invoice or a card link, and actually paid (Stars or card)."""
    since = _now() - timedelta(days=days)
    with SessionLocal() as s:
        def users(names) -> int:
            return int(s.scalar(select(func.count(func.distinct(ProductEvent.user_id))).where(
                ProductEvent.created_at >= since, ProductEvent.event_name.in_(names))) or 0)
        return {
            'offer': users(('paywall_view', 'chat_sleep_block', 'premium_offer_levelup', 'circle_paywall_view')),
            'invoice': users(('webapp_invoice_created', 'webapp_pay_link', 'platega_link_created')),
            'paid': users(('stars_purchase', 'platega_paid')),
        }

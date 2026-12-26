"""V3.97.0: a weekly report to the owner in Telegram (Monday 09:00 MSK, /week).

Until now the numbers had to be dug out of a database backup by hand. The
report answers the owner's questions in one message: how many came, how many
stayed, who paid and how much, and how each recent feature is doing — the
free voice listens, the trial and the −50% month, the morning callback, the
first-minutes nudge, «Девушка дня» and Агата.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select

from models.app_models import Message, PlategaOrder, ProductEvent, StarTransaction, User
from services.db import SessionLocal


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _events(s, since, *names: str) -> tuple[int, int]:
    row = s.execute(select(func.count(ProductEvent.id), func.count(func.distinct(ProductEvent.user_id))).where(
        ProductEvent.created_at >= since, ProductEvent.event_name.in_(names))).one()
    return int(row[0] or 0), int(row[1] or 0)


STRIP_EVENTS = ('strip_game_started', 'strip_game_round_won', 'strip_game_revenge_paid', 'strip_game_final_paid',
                'strip_game_to_video_clicked', 'strip_game_to_video_paid')


def strip_stats(s, since) -> dict:
    """V3.72.7: strip-game counters, commercial only (is_admin rows are skipped)."""
    import json as _json
    rows = s.execute(select(ProductEvent.event_name, ProductEvent.user_id, ProductEvent.metadata_json).where(
        ProductEvent.created_at >= since,
        ProductEvent.event_name.in_(STRIP_EVENTS + ('photo_generated_context',)))).all()
    out = {k: [0, set()] for k in STRIP_EVENTS}
    out.update({'final_chest': 0, 'final_butt': 0, 'round1': 0, 'cache_hit': 0, 'cache_new': 0})
    for name, uid, meta in rows:
        try:
            m = _json.loads(meta or '{}')
        except Exception:
            m = {}
        if m.get('is_admin'):
            continue
        if name == 'photo_generated_context':
            if m.get('scene_type') == 'strip_game':
                out['cache_hit' if m.get('from_cache') else 'cache_new'] += 1
            continue
        out[name][0] += 1
        out[name][1].add(uid)
        if name == 'strip_game_final_paid':
            out['final_chest' if m.get('choice') == 'chest' else 'final_butt'] += 1
        if name == 'strip_game_round_won' and m.get('round') == 1:
            out['round1'] += 1
    return {k: ((v[0], len(v[1])) if isinstance(v, list) else v) for k, v in out.items()}


def world_stats(s, since) -> dict:
    """V3.75.0: «Мой мир» — opens, starts per world, messages (admin rows skipped)."""
    import json as _json
    rows = s.execute(select(ProductEvent.event_name, ProductEvent.user_id, ProductEvent.metadata_json).where(
        ProductEvent.created_at >= since,
        ProductEvent.event_name.in_(('my_world_open', 'my_world_start', 'my_world_messages')))).all()
    out = {'open': 0, 'open_users': set(), 'start': 0, 'by_world': {}, 'messages': 0}
    for name, uid, meta in rows:
        try:
            m = _json.loads(meta or '{}')
        except Exception:
            m = {}
        if m.get('is_admin'):
            continue
        if name == 'my_world_open':
            out['open'] += 1
            out['open_users'].add(uid)
        elif name == 'my_world_start':
            out['start'] += 1
            out['by_world'][m.get('world_id', '?')] = out['by_world'].get(m.get('world_id', '?'), 0) + 1
        else:
            out['messages'] += 1
    out['open_users'] = len(out['open_users'])
    return out


def _world_line(st: dict) -> list[str]:
    if not st:
        return []
    from services.my_world import world_name
    top = sorted((st.get('by_world') or {}).items(), key=lambda kv: -kv[1])[:3]
    top_s = ', '.join(f"{world_name(w).split(' ', 1)[-1]} {n}" for w, n in top) or '—'
    return [f'· Мой мир: открыли {st.get("open", 0)} ({st.get("open_users", 0)} чел.) · запусков {st.get("start", 0)} '
            f'(топ: {top_s}) · сообщений {st.get("messages", 0)}']


def _strip_lines(st: dict) -> list[str]:
    if not st:
        return []
    started = st.get('strip_game_started', (0, 0))
    rev = st.get('strip_game_revenge_paid', (0, 0))
    fin = st.get('strip_game_final_paid', (0, 0))
    clk = st.get('strip_game_to_video_clicked', (0, 0))
    paid = st.get('strip_game_to_video_paid', (0, 0))
    hit, new = st.get('cache_hit', 0), st.get('cache_new', 0)
    pct = int(round(100 * hit / (hit + new))) if hit + new else 0
    return [
        f'· игра на раздевание: стартов {started[0]} ({started[1]} чел.) · раунд 1: {st.get("round1", 0)} · '
        f'реваншей {rev[0]} (50 🍑) · финалов {fin[0]} (грудь {st.get("final_chest", 0)} / попа {st.get("final_butt", 0)})',
        f'· из финала игры в видео (400 🍑): кликов {clk[0]} · запусков {paid[0]}',
        f'· кэш фото «1 к 5»: из кэша {hit} ({pct}% · экономия ~${hit * CACHE_HIT_SAVING_USD:.2f}, оценка) · новых генераций {new}',
    ]


CACHE_HIT_SAVING_USD = 0.04   # an estimate of one skipped photo generation, not a measured cost


def emo_stats(s, since) -> dict:
    """V3.72.8: slots of the day, status purchases, mood changes, micro-gifts (is_admin skipped)."""
    import json as _json
    names = ('photo_generated_context', 'relationship_status_bought', 'mood_tier_changed', 'micro_gift_sent')
    rows = s.execute(select(ProductEvent.event_name, ProductEvent.metadata_json).where(
        ProductEvent.created_at >= since, ProductEvent.event_name.in_(names))).all()
    o = {'slots': {'morning': 0, 'day': 0, 'evening': 0, 'night': 0}, 'photos': 0, 'passion': 0,
         'status_n': 0, 'status_top': {}, 'tier_n': 0, 'hurt_n': 0, 'aroused_n': 0,
         'gift_n': 0, 'gift_peaches': 0, 'gift_reconcile': 0}
    for name, meta in rows:
        try:
            m = _json.loads(meta or '{}')
        except Exception:
            m = {}
        if m.get('is_admin'):
            continue
        if name == 'photo_generated_context':
            if m.get('scene_type') == 'strip_game':
                continue
            o['photos'] += 1
            if m.get('time_slot') in o['slots']:
                o['slots'][m['time_slot']] += 1
            if m.get('outfit_tier') in ('passion', 'explicit'):
                o['passion'] += 1
        elif name == 'relationship_status_bought':
            o['status_n'] += 1
            st = str(m.get('status') or '?')
            o['status_top'][st] = o['status_top'].get(st, 0) + 1
        elif name == 'mood_tier_changed':
            o['tier_n'] += 1
            if m.get('to_state') in ('offended', 'angry'):
                o['hurt_n'] += 1
            if m.get('to_state') == 'aroused':
                o['aroused_n'] += 1
        elif name == 'micro_gift_sent':
            o['gift_n'] += 1
            o['gift_peaches'] += int(m.get('peaches') or 0)
            if m.get('was_reconcile'):
                o['gift_reconcile'] += 1
    return o


def _emo_lines(e: dict) -> list[str]:
    if not e:
        return []
    sl = e.get('slots') or {}
    pp = int(round(100 * e.get('passion', 0) / e['photos'])) if e.get('photos') else 0
    top = max((e.get('status_top') or {}).items(), key=lambda kv: kv[1], default=None)
    return [
        f'· фото по слотам дня: утро {sl.get("morning", 0)} · день/работа {sl.get("day", 0)} · '
        f'вечер {sl.get("evening", 0)} · ночь {sl.get("night", 0)} (в режиме Страсть: {pp}%)',
        f'· покупки статусов: {e.get("status_n", 0)} шт. (топ статус: {top[0] if top else "—"})',
        f'· живые эмоции: смен настроения {e.get("tier_n", 0)} (обид/злости {e.get("hurt_n", 0)} · '
        f'заведена {e.get("aroused_n", 0)})',
        f'· микроподарки: {e.get("gift_n", 0)} шт. на {e.get("gift_peaches", 0)} 🍑 '
        f'(из них «Помириться»: {e.get("gift_reconcile", 0)})',
    ]


def collect(days: int = 7) -> dict:
    now = _now()
    since = now - timedelta(days=days)
    out: dict = {'days': days}
    with SessionLocal() as s:
        new_ids = list(s.scalars(select(User.id).where(User.created_at >= since)).all())
        out['new'] = len(new_ids)
        out['active'] = int(s.scalar(select(func.count(User.id)).where(User.last_active_at >= since)) or 0)
        wrote = set()
        if new_ids:
            wrote = set(s.scalars(select(ProductEvent.user_id).where(
                ProductEvent.user_id.in_(new_ids),
                ProductEvent.event_name.in_(('chat_user_message', 'webapp_chat_message')))).all())
        out['new_wrote'] = len(wrote)
        out['messages'] = int(s.scalar(select(func.count(Message.id)).where(
            Message.created_at >= since, Message.role == 'user')) or 0)
        # money: Stars purchases and paid card/SBP orders
        out['stars'] = int(s.scalar(select(func.coalesce(func.sum(StarTransaction.stars), 0)).where(
            StarTransaction.created_at >= since, StarTransaction.transaction_type == 'purchase',
            StarTransaction.provider == 'stars')) or 0)
        rub = 0
        paid_orders = s.execute(select(PlategaOrder.amount, PlategaOrder.product).where(
            PlategaOrder.created_at >= since, PlategaOrder.status == 'paid')).all()
        for amount, product in paid_orders:
            if product == 'plategacheck':
                continue
            try:
                rub += int(float(amount))
            except (TypeError, ValueError):
                pass
        out['rub'] = rub
        # V3.116.81: the streak's free date writes 0-peach «purchase» rows — a gift is not a payer
        bought = (StarTransaction.created_at >= since, StarTransaction.transaction_type == 'purchase',
                  StarTransaction.provider != 'manual', StarTransaction.product.not_like('free%'))
        out['payers'] = int(s.scalar(select(func.count(func.distinct(StarTransaction.user_id))).where(*bought)) or 0)
        by_product = s.execute(select(StarTransaction.product, func.count(StarTransaction.id)).where(
            *bought).group_by(StarTransaction.product)).all()
        out['by_product'] = sorted(((p, int(n)) for p, n in by_product), key=lambda x: -x[1])
        for key in ('speak_premium_wall', 'speak_free', 'chat_sleep_block', 'chat_limit_wall', 'vip_offer_shown',
                    'trial_followup_sent', 'morning_callback_sent', 'first_minutes_nudge_sent',
                    'paywall_view', 'webapp_pay_link', 'referral_qualified', 'daily_mission_claimed',
                    'paid_welcome_sent', 'paid_day1_sent', 'renewal_care_sent', 'memory_gift_used',
                    'adult_nudge_sent', 'starter_pack_bought', 'starter_pack_checkout', 'onboarding_catalog_opened', 'onboarding_character_selected',
                    'uncensored_offer_shown', 'uncensored_checkout',
                    'blur_tease_shown', 'blur_photo_click', 'blur_tease_invoice', 'uncensored_oto_shown',
                    'uncensored_oto_invoice', 'uncensored_oto_paid',
                    'onboarding_auto_chat_opened', 'onboarding_quick_reply_used',
                    'sleep_hook_shown', 'sleep_hook_claimed', 'daily_streak_reward',
                    'fantasy_photo_delivered', 'fantasy_v5s_delivered', 'fantasy_v10s_delivered',
                    'abandoned_checkout_nudge_sent', 'abandoned_checkout_nudge_clicked', 'abandoned_checkout_converted'):
            out[key] = _events(s, since, key)
        # V3.116.81: an opened payment is a Stars invoice or a card / crypto link, in the app or in the bot
        out['pay_open'] = _events(s, since, 'webapp_invoice_created', 'webapp_pay_link', 'platega_link_created')
        out['strip'] = strip_stats(s, since)
        out['world'] = world_stats(s, since)
        out['emo'] = emo_stats(s, since)
        # V3.71.6: blurred chat photo — unlocks split by method
        out['blur_unlock'] = {}
        for _m in ('rub', 'peach', 'stars'):
            out['blur_unlock'][_m] = int(s.scalar(select(func.count(ProductEvent.id)).where(
                ProductEvent.created_at >= since, ProductEvent.event_name == 'blur_tease_unlocked',
                ProductEvent.metadata_json.like(f'%"method": "{_m}"%'))) or 0)
        # V3.169: «Без цензуры» funnel — purchases split by currency
        out['uncensored_bought'] = {'RUB': (0, 0), 'XTR': (0, 0)}
        for cur in ('RUB', 'XTR'):
            n = int(s.scalar(select(func.count(ProductEvent.id)).where(
                ProductEvent.created_at >= since, ProductEvent.event_name == 'uncensored_bought',
                ProductEvent.metadata_json.like(f'%"currency": "{cur}"%'))) or 0)
            u = int(s.scalar(select(func.count(func.distinct(ProductEvent.user_id))).where(
                ProductEvent.created_at >= since, ProductEvent.event_name == 'uncensored_bought',
                ProductEvent.metadata_json.like(f'%"currency": "{cur}"%'))) or 0)
            out['uncensored_bought'][cur] = (n, u)
        out['girlday_msgs'] = int(s.scalar(select(func.count(ProductEvent.id)).where(
            ProductEvent.created_at >= since, ProductEvent.event_name == 'webapp_chat_message',
            ProductEvent.metadata_json.like('%"girlday": true%'))) or 0)
        top = s.execute(select(Message.character_id, func.count(Message.id),
                               func.count(func.distinct(Message.user_id))).where(
            Message.created_at >= since, Message.role == 'user').group_by(Message.character_id).order_by(
            func.count(Message.id).desc()).limit(6)).all()
        out['top'] = [(c, int(n), int(u)) for c, n, u in top]
        agata = s.execute(select(func.count(Message.id), func.count(func.distinct(Message.user_id))).where(
            Message.created_at >= since, Message.role == 'user', Message.character_id == 'agata_01')).one()
        out['agata'] = (int(agata[0] or 0), int(agata[1] or 0))
        src = s.execute(select(User.source_tag, func.count(User.id)).where(User.created_at >= since).group_by(
            User.source_tag).order_by(func.count(User.id).desc()).limit(6)).all()
        out['sources'] = [((t or 'без метки'), int(n)) for t, n in src]
    try:
        from services.analytics_service import _retention_rate
        out['d1'] = _retention_rate(1)
    except Exception:
        out['d1'] = None
    try:
        from services.analytics_service import d1_recent
        out['d1_7d'] = d1_recent(7)['all']
    except Exception:
        out['d1_7d'] = None
    try:
        from services import d1_return
        out['d1_return'] = d1_return.stats(since)
    except Exception:
        out['d1_return'] = None
    try:
        from services import life_experiment as _le
        out['life_experiment'] = None if _le.CLOSED else _le.collect_report(now=now)
    except Exception:
        out['life_experiment'] = None
    return out


def render(d: dict, name_of=lambda cid: cid) -> str:
    def ev(key):
        n, u = d.get(key, (0, 0))
        return f'{n} ({u} чел.)'
    def cnt(key):
        return d.get(key, (0, 0))[0]
    _bu = d.get('blur_unlock') or {}
    from config import BLUR_TEASE_RUB
    _blur_rub = int(_bu.get('rub', 0)) * BLUR_TEASE_RUB
    _blur_peach = int(_bu.get('peach', 0))
    _blur_stars = int(_bu.get('stars', 0))

    def ev_sum(*keys):
        # V3.169: two str results were glued with «+» («47 (9 чел.)0 (0 чел.)»);
        # people are summed per key (an upper bound — the same man can hit both).
        n = sum(d.get(k, (0, 0))[0] for k in keys)
        u = sum(d.get(k, (0, 0))[1] for k in keys)
        return f'{n} ({u} чел.)'
    lines = [
        f'📈 Неделя в боте (последние {d["days"]} дней)',
        '',
        f'👥 новых: {d["new"]}, из них написали девушке {d["new_wrote"]} · активных: {d["active"]}',
        f'💬 сообщений от людей: {d["messages"]}',
        (f'🔁 D1: {d["d1_7d"]:.0f}% (7д) · {d["d1"]:.0f}% (30д)' if d.get('d1_7d') is not None
         else f'🔁 D1 (30 дней): {d["d1"]:.0f}%') if d.get('d1') is not None else '🔁 D1: —',
        f'💰 оплаты: {d["rub"]} ₽ картой/СБП + {d["stars"]} ⭐ · платящих: {d["payers"]}',
    ]
    if d.get('by_product'):
        lines.append('   ' + ', '.join(f'{p} ×{n}' for p, n in d['by_product']))
    lines += [
        '',
        '🧪 как работают новинки:',
        f'· голос бесплатно: {ev("speak_free")} · стена голоса: {ev("speak_premium_wall")}',
        f'· «уснула» (лимит): {ev_sum("chat_limit_wall", "chat_sleep_block")} · месяц −50% показан: {ev("vip_offer_shown")}',
        f'· открыли оплату: {ev("pay_open")} · видели предложение: {ev("paywall_view")}',
        f'· письмо о конце пробника: {ev("trial_followup_sent")}',
        f'· после оплаты: «что открыто» {ev("paid_welcome_sent")} · на след. день {ev("paid_day1_sent")}',
        f'· «останешься?» перед концом Premium: {ev("renewal_care_sent")}',
        f'· она сама вспомнила о нём: {ev("memory_gift_used")}',
        f'· утро про вчерашний разговор: {ev("morning_callback_sent")}',
        f'· вечер первого дня: отправлено {(d.get("d1_return") or {}).get("tonight", 0)} · вернулись {(d.get("d1_return") or {}).get("tonight_back", 0)}',
        f'· возврат День 1 (бонусное голосовое): отправлено {(d.get("d1_return") or {}).get("evening", 0)} · вернулись {(d.get("d1_return") or {}).get("back", 0)}',
        f'· дожим в первые минуты: {ev("first_minutes_nudge_sent")}',
        f'· дожим брошенного счёта (15 мин): отправлено {ev("abandoned_checkout_nudge_sent")} · '
        f'кликнули {ev("abandoned_checkout_nudge_clicked")} · оплатили {ev("abandoned_checkout_converted")}',
        *_strip_lines(d.get('strip') or {}),
        *_world_line(d.get('world') or {}),
        *_emo_lines(d.get('emo') or {}),
        f'· блюр-фото в чате (200 🍑): показ {ev("blur_tease_shown")} · нажали {ev("blur_photo_click")} · счетов {cnt("blur_tease_invoice")} · '
        f'куплено {_blur_rub} ₽ / {_blur_peach} 🍑 / {_blur_stars} за ⭐',
        f'· апселл 149 ₽ после «Без цензуры»: показ {cnt("uncensored_oto_shown")} · '
        f'счетов {cnt("uncensored_oto_invoice")} · куплено {cnt("uncensored_oto_paid")}',
        f'· стартовый пак 15 ⭐: счетов {ev("starter_pack_checkout")} · куплен {ev("starter_pack_bought")}',
        f'· «Без цензуры»: показ карточки {ev("uncensored_offer_shown")} · счетов {ev("uncensored_checkout")} · '
        f'куплено {d.get("uncensored_bought", {}).get("RUB", (0, 0))[0]} ₽ ({d.get("uncensored_bought", {}).get("RUB", (0, 0))[1]} чел.) / '
        f'{d.get("uncensored_bought", {}).get("XTR", (0, 0))[0]} ⭐ ({d.get("uncensored_bought", {}).get("XTR", (0, 0))[1]} чел.)',
        f'· быстрый вход после 18+: открыли чат {cnt("onboarding_auto_chat_opened")} · '
        f'1-й ответ в 1 тап {cnt("onboarding_quick_reply_used")}',
        f'· серия дней и крючок сна: обещаний сна {cnt("sleep_hook_shown")} '
        f'(забрали {cnt("sleep_hook_claimed")}) · награды серии {cnt("daily_streak_reward")}',
        f'· дожим через 90 с после 18+: {ev("adult_nudge_sent")}',
        f'· фантазия: фото {cnt("fantasy_photo_delivered")} · видео 5с {cnt("fantasy_v5s_delivered")} · '
        f'видео 10с {cnt("fantasy_v10s_delivered")}',
        f'· воронка: каталог открыт {ev("onboarding_catalog_opened")} · героиня выбрана {ev("onboarding_character_selected")}',
        f'· Девушка дня: {d["girlday_msgs"]} сообщений в приложении',
        f'· Агата: {d["agata"][0]} сообщений ({d["agata"][1]} чел.)',
        f'· рефералы дошли до 10 сообщений: {ev("referral_qualified")} · миссии: {ev("daily_mission_claimed")}',
        '',
        '🏆 с кем говорят:',
    ]
    lines += [f'· {name_of(c)} — {n} сооб. ({u} чел.)' for c, n, u in d.get('top', [])] or ['· пусто']
    lines += ['', '📥 откуда пришли:']
    lines += [f'· {t} — {n}' for t, n in d.get('sources', [])] or ['· нет новых']
    if d.get('life_experiment'):
        from services.life_experiment import render_report
        lines += ['', render_report(d['life_experiment'])]
    return '\n'.join(lines)

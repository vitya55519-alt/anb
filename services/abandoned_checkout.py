"""V3.73.5: one soft nudge for an invoice that was opened and never paid.

He reached the payment screen for «Без цензуры» (uncensored_unlock) or a peach
pack (peach_pack_10/30/100), got distracted and closed it. 15 minutes later she
writes ONE line in the bot chat with one-tap buttons that lead straight to a
fresh invoice, not back into the catalogue.

Guards, all checked right before the send:
- still unpaid (unlock: no unlock and no Premium; pack: no purchase of peaches
  after the invoice was opened);
- once per opened invoice and at most once per 24 h per user
  (``abandoned_checkout_nudge_sent`` in product_events);
- his night is respected: inside the quiet hours of push_governor the send waits
  for the next scan, and an invoice older than MAX_AGE_HOURS is dropped;
- the «unanswered» rails (her day, silence) and the day norm do NOT apply: he
  started the payment himself a quarter of an hour ago.

Events: abandoned_checkout_nudge_sent{product,character_id},
abandoned_checkout_nudge_clicked{product,method},
abandoned_checkout_converted{product} (he paid that product within 24 h of the nudge).
"""
from __future__ import annotations

import json
import logging
import os
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from models.app_models import ProductEvent, StarTransaction, User
from services.db import SessionLocal

logger = logging.getLogger(__name__)


def _flag(name: str, default: str = 'true') -> bool:
    return os.getenv(name, default).strip().lower() not in ('0', 'false', 'no', 'off')


ENABLED = _flag('ABANDONED_CHECKOUT_ENABLED')
ABANDONED_CHECKOUT_DELAY_SEC = max(60, int(os.getenv('ABANDONED_CHECKOUT_DELAY_SEC', '900')))
MAX_AGE_HOURS = max(1, int(os.getenv('ABANDONED_CHECKOUT_MAX_AGE_HOURS', '12')))
USER_COOLDOWN_HOURS = 24

SENT = 'abandoned_checkout_nudge_sent'
CLICKED = 'abandoned_checkout_nudge_clicked'
CONVERTED = 'abandoned_checkout_converted'
UNLOCK = 'uncensored_unlock'
PEACH_PACKS = ('peach_pack_10', 'peach_pack_30', 'peach_pack_100')

# every event that says «an invoice for this product was just opened»
OPEN_EVENTS = ('uncensored_checkout', 'platega_link_created', 'webapp_pay_link', 'webapp_invoice_created')

# V3.74.8: her own voice, not a sales line. One is picked per nudge.
TEXT_VARIANTS = {
    UNLOCK: (
        'Ты чего завис? Я уже почти разделась, пока ты там думал... Открывай скорее, без запретов 🔥',
        'Ну куда ты пропал на самом интересном? Я уже вся в настроении, давай без стоп-слов 😈 Жми, я жду',
        'Ты же почти открыл... Мне так хочется говорить с тобой без тормозов. Один тап, и я твоя 💋',
    ),
    'peach': (
        'Ты чего остановился на полпути? Я уже придумала, что тебе покажу... Забирай персики 🔥',
        'Ну же, ещё один тап, и я твоя. Персики ждут тебя, а я жду тебя 😏',
    ),
}
TEXT = {UNLOCK: TEXT_VARIANTS[UNLOCK][0], 'peach': TEXT_VARIANTS['peach'][0]}
URL_PREFIX = 'url:'          # a button whose «callback» is really a direct payment link


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def product_group(product: str) -> str:
    return UNLOCK if product == UNLOCK else ('peach' if product in PEACH_PACKS else '')


def _meta(raw) -> dict:
    try:
        data = json.loads(raw or '{}')
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _event_product(name: str, meta: dict) -> str:
    if name == 'uncensored_checkout':
        return UNLOCK
    return str(meta.get('product') or '')


def is_paid(user: User, product: str, since: datetime) -> bool:
    """Has he already got what the opened invoice sells?"""
    if product == UNLOCK:
        if getattr(user, 'uncensored_unlocked_at', None):
            return True
        try:
            from services.access_service import is_premium
            return bool(is_premium(int(user.telegram_id)))
        except Exception:
            return False
    with SessionLocal() as s:
        return bool(s.scalar(select(StarTransaction.id).where(
            StarTransaction.user_id == user.id, StarTransaction.transaction_type == 'purchase',
            StarTransaction.product.like('peach%'), StarTransaction.created_at >= since).limit(1)))


def candidates(now: datetime | None = None) -> list[dict]:
    """Opened-and-unpaid invoices that are due: [{uid, telegram_id, character_id,
    product, opened_at}] — newest opened invoice per user."""
    if not ENABLED:
        return []
    now = now or _now()
    due_before = now - timedelta(seconds=ABANDONED_CHECKOUT_DELAY_SEC)
    oldest = now - timedelta(hours=MAX_AGE_HOURS)
    latest: dict[int, tuple[datetime, str]] = {}
    with SessionLocal() as s:
        rows = s.execute(select(ProductEvent.user_id, ProductEvent.event_name, ProductEvent.metadata_json,
                                ProductEvent.created_at).where(
            ProductEvent.event_name.in_(OPEN_EVENTS), ProductEvent.created_at > oldest,
            ProductEvent.user_id.is_not(None)).order_by(ProductEvent.created_at.asc())).all()
        for uid, name, raw, created in rows:
            product = _event_product(name, _meta(raw))
            if not product_group(product):
                continue
            latest[int(uid)] = (created, product)         # asc order: the last wins
        out = []
        for uid, (opened, product) in latest.items():
            if opened > due_before:
                continue                                  # not yet 15 minutes
            # once per invoice, once a day per user
            if s.scalar(select(ProductEvent.id).where(
                    ProductEvent.user_id == uid, ProductEvent.event_name == SENT,
                    ProductEvent.created_at >= min(opened, now - timedelta(hours=USER_COOLDOWN_HOURS))).limit(1)):
                continue
            user = s.get(User, uid)
            if not user:
                continue
            try:
                tg = int(user.telegram_id)
            except (TypeError, ValueError):
                continue
            if is_paid(user, product, opened):
                continue
            # his night: wait for the next scan (the invoice is dropped after MAX_AGE_HOURS)
            from services import push_governor as pg
            if pg.in_quiet_hours(pg.local_hour(getattr(user, 'timezone', None))):
                continue
            out.append({'uid': uid, 'telegram_id': tg, 'character_id': (user.selected_character or '').strip(),
                        'product': product, 'opened_at': opened})
    return out


def mark_sent(uid: int, product: str, character_id: str) -> None:
    from services.analytics_service import track_event
    track_event(uid, SENT, metadata={'product': product, 'character_id': character_id}, character_id=character_id or 'anna_01')


def mark_clicked(uid: int, product: str, method: str) -> None:
    from services.analytics_service import track_event
    track_event(uid, CLICKED, metadata={'product': product, 'method': method})


def convert_scan(now: datetime | None = None) -> int:
    """He paid that product within 24 h of the nudge → one converted row each."""
    now = now or _now()
    n = 0
    with SessionLocal() as s:
        sent = s.execute(select(ProductEvent.user_id, ProductEvent.metadata_json, ProductEvent.created_at).where(
            ProductEvent.event_name == SENT, ProductEvent.created_at > now - timedelta(hours=24))).all()
        for uid, raw, created in sent:
            product = str(_meta(raw).get('product') or '')
            if not product or not uid:
                continue
            if s.scalar(select(ProductEvent.id).where(
                    ProductEvent.user_id == uid, ProductEvent.event_name == CONVERTED,
                    ProductEvent.created_at >= created).limit(1)):
                continue
            user = s.get(User, uid)
            if not user:
                continue
            if product == UNLOCK:
                paid = bool(s.scalar(select(StarTransaction.id).where(
                    StarTransaction.user_id == uid, StarTransaction.transaction_type == 'purchase',
                    StarTransaction.product == UNLOCK, StarTransaction.created_at >= created).limit(1)))
            else:
                paid = bool(s.scalar(select(StarTransaction.id).where(
                    StarTransaction.user_id == uid, StarTransaction.transaction_type == 'purchase',
                    StarTransaction.product.like('peach%'), StarTransaction.created_at >= created).limit(1)))
            if paid:
                s.add(ProductEvent(user_id=uid, event_name=CONVERTED, metadata_json=json.dumps({'product': product}),
                                   created_at=now))
                n += 1
        s.commit()
    return n


def _spaced(n: int) -> str:
    return f'{int(n):,}'.replace(',', ' ')


def pick_text(group: str, variant: int | None = None) -> str:
    import random
    pool = TEXT_VARIANTS[group]
    return pool[variant % len(pool)] if variant is not None else random.choice(pool)


def build_message(product: str, direct_link: str | None = None,
                  variant: int | None = None) -> tuple[str, list[tuple[str, str]]]:
    """(text, [(button label, callback_data)]) with today's prices from config.

    With ``direct_link`` the card/SBP button is a payment URL (data = ``url:<link>``):
    one tap opens the payment page instead of tap, wait for a message, tap again.
    Card/SBP always goes first, Stars second."""
    import config
    rows: list[tuple[str, str]] = []

    def _rub(label: str, cb: str) -> None:
        rows.append((label, (URL_PREFIX + direct_link) if direct_link else cb))

    if product == UNLOCK:
        if config.PLATEGA_ENABLED:
            _rub(f'🔓 Открыть за {config.UNCENSORED_UNLOCK_RUB} ₽ (карта / СБП)', f'nudge:{UNLOCK}:platega')
        rows.append((f'⭐ Оплатить {config.UNCENSORED_UNLOCK_STARS} ⭐', f'nudge:{UNLOCK}:stars'))
        if config.PLATEGA_ENABLED:
            usd = config.UNCENSORED_UNLOCK_USD
            rows.append((f'💎 Крипта · ${usd:g}', f'nudge:{UNLOCK}:crypto'))
        return pick_text(UNLOCK, variant), rows
    credits = config.PEACH_PACK_CREDITS.get(product, 0)
    if config.PLATEGA_ENABLED:
        _rub(f'🍑 Забрать {_spaced(credits)} 🍑 за {config.PEACH_PACK_RUB[product]} ₽', f'nudge:{product}:platega')
    if product in config.PEACH_PACK_STARS:
        rows.append((f'⭐ Оплатить в Stars · {config.PEACH_PACK_STARS[product]} ⭐', f'nudge:{product}:stars'))
    return pick_text('peach', variant), rows


def rub_amount(product: str) -> str | None:
    """The card/SBP price of a nudge product, or None when it has no ruble price."""
    import config
    if product == UNLOCK:
        return str(config.UNCENSORED_UNLOCK_RUB)
    price = config.PEACH_PACK_RUB.get(product)
    return str(price) if price else None

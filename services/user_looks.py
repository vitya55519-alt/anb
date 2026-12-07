"""V3.77.6: «Твой образ» — the user's own style, bought for peaches and worn in her eyes.

Stored on `users` (owned_looks JSON list, active_look id). The active look is a line in the
passive background of her prompt: she may notice it rarely and naturally, never in every dialog."""
from __future__ import annotations

import json
import logging

from sqlalchemy import select

from services.db import SessionLocal
from models.app_models import User

logger = logging.getLogger(__name__)

# id, title, price in peaches, how she sees him
CATALOG = (
    {'id': 'suit', 'title': 'Классический костюм', 'icon': '🤵', 'price': 300,
     'prompt': 'на нём строгий классический костюм'},
    {'id': 'leather', 'title': 'Чёрная кожанка', 'icon': '🧥', 'price': 250,
     'prompt': 'на нём чёрная кожаная куртка'},
    {'id': 'street', 'title': 'Стритвир / худи', 'icon': '🧢', 'price': 150,
     'prompt': 'он в стритвире: свободное худи и кроссовки'},
    {'id': 'sport', 'title': 'Спортивный стиль', 'icon': '🏃', 'price': 150,
     'prompt': 'он в спортивной одежде'},
    {'id': 'luxury', 'title': 'Люкс-образ с часами', 'icon': '⌚', 'price': 500,
     'prompt': 'он в дорогом образе, на запястье массивные часы'},
    {'id': 'home', 'title': 'Домашний', 'icon': '🛋', 'price': 100,
     'prompt': 'он по-домашнему: мягкая футболка и домашние штаны'},
)
_BY_ID = {x['id']: x for x in CATALOG}


def _owned(row) -> list[str]:
    try:
        data = json.loads(row.owned_looks or '[]')
    except Exception:
        data = []
    return [x for x in data if x in _BY_ID]


def state(telegram_id) -> dict:
    with SessionLocal() as s:
        row = s.scalar(select(User).where(User.telegram_id == str(telegram_id)))
        owned = _owned(row) if row else []
        active = (row.active_look if row and row.active_look in owned else '') if row else ''
    return {'items': [dict(x, owned=x['id'] in owned, active=x['id'] == active) for x in CATALOG],
            'active': active}


def buy(telegram_id, look_id: str) -> str:
    """'ok' | 'unknown' | 'owned' | 'no_user' | 'insufficient'. Activates the look it just bought."""
    item = _BY_ID.get(look_id)
    if not item:
        return 'unknown'
    with SessionLocal() as s:
        row = s.scalar(select(User).where(User.telegram_id == str(telegram_id)))
        if not row:
            return 'no_user'
        if look_id in _owned(row):
            return 'owned'
    from services.payments import spend_peaches
    if not spend_peaches(int(telegram_id), item['price']):
        return 'insufficient'
    with SessionLocal() as s:
        row = s.scalar(select(User).where(User.telegram_id == str(telegram_id)))
        owned = _owned(row)
        if look_id not in owned:
            owned.append(look_id)
        row.owned_looks = json.dumps(owned)
        row.active_look = look_id
        s.commit()
    return 'ok'


def activate(telegram_id, look_id: str) -> str:
    """'ok' | 'unknown' | 'not_owned' | 'no_user'. An empty id takes the look off."""
    with SessionLocal() as s:
        row = s.scalar(select(User).where(User.telegram_id == str(telegram_id)))
        if not row:
            return 'no_user'
        if not look_id:
            row.active_look = None
        elif look_id not in _BY_ID:
            return 'unknown'
        elif look_id not in _owned(row):
            return 'not_owned'
        else:
            row.active_look = look_id
        s.commit()
    return 'ok'


def background_line(telegram_id) -> str:
    """One line for the passive-background block, or '' when nothing is worn."""
    try:
        with SessionLocal() as s:
            row = s.scalar(select(User).where(User.telegram_id == str(telegram_id)))
            look = _BY_ID.get(row.active_look) if row and row.active_look in _owned(row) else None
    except Exception:
        logger.warning('look line failed user=%s', telegram_id, exc_info=True)
        return ''
    if not look:
        return ''
    return (f'Его образ сейчас: {look["title"]} ({look["prompt"]}). Фон: заметь это изредка и естественно, '
            'если к слову, не в каждом диалоге и не как тему.')


def lapsed_premium(telegram_id) -> bool:
    """He had a subscription once and it has run out (drives the shop popup)."""
    try:
        from models.app_models import Subscription
        from services.access_service import is_premium
        if is_premium(int(telegram_id)):
            return False
        with SessionLocal() as s:
            row = s.scalar(select(User).where(User.telegram_id == str(telegram_id)))
            if not row:
                return False
            return s.scalar(select(Subscription.id).where(Subscription.user_id == row.id).limit(1)) is not None
    except Exception:
        return False

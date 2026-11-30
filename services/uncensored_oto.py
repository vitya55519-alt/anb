"""V3.71.6: the one-time 149 RUB offer for 15 minutes after «Без цензуры».

Shown once per user (the `uncensored_oto_shown` event is the source of truth;
its created_at is shown_at), only without active Premium. The package: 7 days
of Premium + 5 photo generations.
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta

from sqlalchemy import func, select

import config
from models.app_models import ProductEvent, User
from services.db import SessionLocal

logger = logging.getLogger(__name__)

PRODUCT = 'uncensored_oto_149'
TEXT_RU = ('🔥 Запреты сняты — закрытое предложение только на 15 минут! Забери неделю полного безлимита '
           '(Premium) + 5 личных фото за 149 ₽ вместо 299 ₽. После закрытия предложение сгорит.')
EXPIRED_RU = 'Время спецпредложения истекло'


def _uid(s, telegram_id: int):
    return s.scalar(select(User.id).where(User.telegram_id == str(telegram_id)))


def shown_at(telegram_id: int) -> datetime | None:
    with SessionLocal() as s:
        uid = _uid(s, telegram_id)
        if not uid:
            return None
        return s.scalar(select(func.min(ProductEvent.created_at)).where(
            ProductEvent.user_id == uid, ProductEvent.event_name == 'uncensored_oto_shown'))


def expires_at(telegram_id: int) -> datetime | None:
    at = shown_at(telegram_id)
    return at + timedelta(minutes=config.UNCENSORED_OTO_MINUTES) if at else None


def seconds_left(telegram_id: int) -> int:
    exp = expires_at(telegram_id)
    if not exp:
        return 0
    return max(0, int((exp - datetime.utcnow()).total_seconds()))


def is_active(telegram_id: int) -> bool:
    return config.UNCENSORED_OTO_ENABLED and seconds_left(telegram_id) > 0


def can_show(telegram_id: int, premium: bool) -> bool:
    """Exactly once, and never to an active Premium user."""
    if not config.UNCENSORED_OTO_ENABLED or premium:
        return False
    return shown_at(telegram_id) is None


def mark_shown(telegram_id: int) -> bool:
    """Record the single showing; False when it was already recorded."""
    from services.analytics_service import track_event
    with SessionLocal() as s:
        uid = _uid(s, telegram_id)
    if not uid or shown_at(telegram_id) is not None:
        return False
    track_event(uid, 'uncensored_oto_shown', value=float(config.UNCENSORED_OTO_RUB),
                metadata={'minutes': config.UNCENSORED_OTO_MINUTES})
    return True

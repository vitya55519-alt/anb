"""V3.116.26: «🌍 Наряды мира» — a preset world's own themed looks sold in Магазин → Одежда.

Owner: «покупка одежды в мирах, соответствующая тематике, купил и модель сразу примеряет, только за платные
персики». Inside a world the shop shows that world's wardrobe (``my_world_wear.wardrobe_items``: 10 looks + 8 that
open with the chapters) instead of the modern 180-outfit catalogue.

  * the look is his for good: one row in ``user_unlocked_outfits`` with ``outfit_id = 'wx:<world>:<item>'``
    (``wardrobe180.unlocked_ids`` ignores these ids — they are not in its catalogue);
  * PAID peaches only (``users.photo_credits``): one transaction inserts the ownership row and takes the money with
    a conditional UPDATE, so a double tap never charges twice and bonus peaches are never touched;
  * after a buy she puts it on at once (``my_world.set_worn``) and sends the try-on photo; if the render fails the
    whole price goes back and the look is released (``release``).
"""
from __future__ import annotations

import logging

from sqlalchemy import delete, func, select, update
from sqlalchemy.exc import IntegrityError

from models.app_models import User, UserUnlockedOutfit
from services.db import SessionLocal

logger = logging.getLogger(__name__)

PREFIX = 'wx:'
NO_PAID_TEXT = 'Наряды мира продаются только за платные персики 💎🍑. Сейчас доступно: {n}'
# worlds that keep their own pay-per-photo / story ownership
SKIP_WORLDS = frozenset({'default', 'custom', 'new_world_colonies'})


def applies(world: dict | str | None) -> bool:
    """Does this world sell its looks for good in the shop?"""
    wid = world.get('world_id') if isinstance(world, dict) else world
    if not wid or wid in SKIP_WORLDS:
        return False
    from services import my_world_wear as _w
    return bool(_w.WARDROBE.get(wid))


def key(world_id: str, item_id: str) -> str:
    return f'{PREFIX}{world_id}:{item_id}'[:32]


def owned_ids(telegram_id, world_id: str) -> set[str]:
    """Item ids ('w3', 'c1'…) of this world he owns."""
    pfx = key(world_id, '')
    try:
        with SessionLocal() as s:
            rows = s.scalars(select(UserUnlockedOutfit.outfit_id).where(
                UserUnlockedOutfit.telegram_id == int(telegram_id),
                UserUnlockedOutfit.outfit_id.like(pfx + '%'))).all()
        return {r[len(pfx):] for r in rows if r.startswith(pfx)}
    except Exception:
        logger.exception('world wear owned read failed user=%s world=%s', telegram_id, world_id)
        return set()


def _paid(s, tid: int) -> int:
    v = s.scalar(select(User.photo_credits).where(User.telegram_id == str(int(tid))))
    return int(v or 0)


def buy(telegram_id, character_id: str, world_id: str, item_id: str, price: int, *, free: bool = False) -> dict:
    """Buy a world look for PAID peaches only (``free`` — an admin: the row lands, no money moves).

    Returns {'ok', 'status', 'http', 'paid_peaches_balance'} with status
    'bought' | 'already_owned' | 'no_paid' | 'error'."""
    tid = int(telegram_id)
    oid = key(world_id, item_id)
    price = max(0, int(price))
    paid = func.coalesce(User.photo_credits, 0)
    try:
        with SessionLocal() as s:
            if s.get(UserUnlockedOutfit, (tid, oid)):
                return {'ok': True, 'status': 'already_owned', 'http': 200, 'paid_peaches_balance': _paid(s, tid)}
            s.add(UserUnlockedOutfit(telegram_id=tid, outfit_id=oid, character_id=str(character_id or '')[:64],
                                     source='world', paid_amount=0 if free else price))
            try:
                s.flush()
            except IntegrityError:
                s.rollback()
                return {'ok': True, 'status': 'already_owned', 'http': 200, 'paid_peaches_balance': _paid(s, tid)}
            if not free and price:
                res = s.execute(update(User).where(User.telegram_id == str(tid), paid >= price)
                                .values(photo_credits=paid - price).execution_options(synchronize_session=False))
                if res.rowcount != 1:
                    s.rollback()
                    n = _paid(s, tid)
                    return {'ok': False, 'status': 'no_paid', 'http': 402, 'paid_peaches_balance': n,
                            'message': NO_PAID_TEXT.format(n=n), 'show_topup': True, 'cost': price}
            s.commit()
            return {'ok': True, 'status': 'bought', 'http': 200, 'paid_peaches_balance': _paid(s, tid),
                    'cost': 0 if free else price}
    except IntegrityError:
        return {'ok': True, 'status': 'already_owned', 'http': 200}
    except Exception:
        logger.exception('world wear buy failed user=%s world=%s item=%s', telegram_id, world_id, item_id)
        return {'ok': False, 'status': 'error', 'http': 500}


def release(telegram_id, world_id: str, item_id: str) -> bool:
    """Undo a buy whose try-on photo failed (the caller refunds the peaches)."""
    try:
        with SessionLocal() as s:
            s.execute(delete(UserUnlockedOutfit).where(UserUnlockedOutfit.telegram_id == int(telegram_id),
                                                       UserUnlockedOutfit.outfit_id == key(world_id, item_id)))
            s.commit()
        return True
    except Exception:
        logger.exception('world wear release failed user=%s world=%s item=%s', telegram_id, world_id, item_id)
        return False

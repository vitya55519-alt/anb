"""V3.116.33 (owner: «как мне на каждый наряд выбрать причёску? … выбор причёски во вкладке Фото, большая верхняя кнопка,
человек выбирает — она держится 24 часа, потом снова исходная и рандом»).

«💇 Причёска» is a big button at the top of «📸 Фото». The pick (a styling or a haircut from photo_builder) holds for
24 hours for THIS girl, on every photo: scene photos, the builder, photos asked for in chat, 18+ frames and world
frames. After 24 hours her usual hairstyle rotation is back. Her hair colour always stays hers.
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

from models.app_models import HairPick
from services import photo_builder as _pb
from services.db import SessionLocal

logger = logging.getLogger(__name__)

HOLD = timedelta(hours=24)
_TITLES = {i: t for i, t, _p in _pb.HAIRSTYLES}
_TITLES.update({i: t for i, t, _p, _e in _pb.HAIRCUTS})


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def options() -> list[dict]:
    """Every pick for the sheet: «Укладки» (her length) and «✂️ Стрижки» (каре, боб, пикси… — the length changes)."""
    return ([{'id': i, 'title': t, 'group': 'style'} for i, t, _p in _pb.HAIRSTYLES if i != 'own']
            + [{'id': i, 'title': t, 'group': 'cut'} for i, t, _p, _e in _pb.HAIRCUTS])


def get(telegram_id: int, character_id: str, now: datetime | None = None) -> dict | None:
    """The live pick {'id', 'title', 'prompt', 'until', 'hours_left'} or None (none / older than 24 h)."""
    if not telegram_id or not character_id:
        return None
    try:
        with SessionLocal() as s:
            row = s.get(HairPick, (int(telegram_id), str(character_id)))
            if not row or not row.hair_id or row.hair_id not in _pb._HAIR or not _pb._HAIR[row.hair_id]:
                return None
            until = row.set_at + HOLD
            now = now or _now()
            if now >= until:
                return None
            left = until - now
            return {'id': row.hair_id, 'title': _TITLES.get(row.hair_id, row.hair_id), 'prompt': _pb._HAIR[row.hair_id],
                    'until': until.replace(tzinfo=timezone.utc).isoformat(),
                    'hours_left': max(1, int((left.total_seconds() + 3599) // 3600))}
    except Exception:
        logger.exception('hair_pick read failed user=%s character=%s', telegram_id, character_id)
        return None


def prompt_for(telegram_id: int, character_id: str) -> str:
    """The prompt words of the live pick ('' = her usual rotation)."""
    p = get(telegram_id, character_id)
    return p['prompt'] if p else ''


def id_for(telegram_id: int, character_id: str) -> str:
    p = get(telegram_id, character_id)
    return p['id'] if p else ''


def set_pick(telegram_id: int, character_id: str, hair_id: str) -> dict:
    """Pick a hairstyle for 24 h; '' / 'own' = back to her usual hair now."""
    hair_id = str(hair_id or '')[:24]
    if hair_id not in ('', 'own') and not _pb._HAIR.get(hair_id):
        return {'ok': False, 'error': 'unknown_hair'}
    if not telegram_id or not character_id:
        return {'ok': False, 'error': 'bad_request'}
    try:
        with SessionLocal() as s:
            row = s.get(HairPick, (int(telegram_id), str(character_id)))
            if hair_id in ('', 'own'):
                if row:
                    s.delete(row)
            elif row:
                row.hair_id, row.set_at = hair_id, _now()
            else:
                s.add(HairPick(telegram_id=int(telegram_id), character_id=str(character_id), hair_id=hair_id,
                               set_at=_now()))
            s.commit()
    except Exception:
        logger.exception('hair_pick write failed user=%s character=%s', telegram_id, character_id)
        return {'ok': False, 'error': 'temporarily_unavailable'}
    logger.info('[HAIR_PICK] user=%s character=%s hair=%s', telegram_id, character_id, hair_id or 'own')
    return dict(view(telegram_id, character_id), ok=True)


def view(telegram_id: int, character_id: str) -> dict:
    cur = get(telegram_id, character_id)
    return {'current': ({k: cur[k] for k in ('id', 'title', 'until', 'hours_left')} if cur else None),
            'options': options(), 'hold_hours': int(HOLD.total_seconds() // 3600)}


def line(prompt: str) -> str:
    """The prompt line for a picked hairstyle: a haircut gets the HAIRCUT override, a styling the HAIRSTYLE line."""
    if prompt in _pb._CUT_ENDS:
        return _pb.hair_clause(prompt).lstrip('\n')
    return (f'HAIRSTYLE: {prompt}. He picked this hairstyle for her today — it is her one and only hairstyle in the frame; '
            'the same hair colour as in her references; never combine it with a second hairdo, extra braid, bun, wig '
            'or hairpiece.')

"""V3.61.8: she notices he is back.

When the user opens her chat in the Mini App after a long silence, the newest
line in the dialog is hers instead of the last thing he said himself hours ago.
V3.116.86: the line is written by the model, in her own voice and about their
talk (four static lines shared by every girl made Карина and Дилара send him the
same words). Opening stays instant: the history comes first, the app then asks
for her line while she is «typing».
"""
from __future__ import annotations

import asyncio
import logging
import os
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from models.app_models import Message
from services.db import SessionLocal

logger = logging.getLogger(__name__)

WELCOME_BACK_HOURS = max(1.0, float(os.getenv('WELCOME_BACK_HOURS', '3') or 3))
WELCOME_ORIGIN = 'welcome_back'

_WRITING: set[tuple[int, str]] = set()   # one line at a time per chat


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _due(session, user_id: int, character_id: str, now: datetime):
    """The last line of the dialog when a «welcome back» is due, else None. A brand-new chat opens with her greeting,
    not this; and she greets him once — while that line is unanswered she does not add another."""
    last = session.scalar(select(Message).where(
        Message.user_id == user_id, Message.character_id == character_id,
    ).order_by(Message.created_at.desc()).limit(1))
    if last is None or last.created_at is None or now - last.created_at < timedelta(hours=WELCOME_BACK_HOURS):
        return None
    if last.role == 'assistant' and last.origin == WELCOME_ORIGIN:
        return None
    return last


def _track(user_id: int, character_id: str) -> None:
    try:
        from services.analytics_service import track_event
        track_event(user_id, 'welcome_back_shown', metadata={'character_id': character_id})
    except Exception:
        pass


def open_welcome(user_id: int, character_id: str, now: datetime | None = None) -> bool:
    """A real chat open. A paused life scene gets its one offer right here (an exact quote, no model); otherwise
    True means she should now write a live line (`live_welcome`). Fail-silent."""
    now = now or _now()
    try:
        with SessionLocal() as s:
            if _due(s, user_id, character_id, now) is None:
                return False
            from services.life_scene import welcome_back
            handled, line = welcome_back(s, user_id, character_id, now)
            s.commit()
        if handled and line:
            _track(user_id, character_id)
        return not handled
    except Exception:
        logger.exception('welcome back check failed user=%s character=%s', user_id, character_id)
        return False


def maybe_welcome_back(user_id: int, character_id: str, now: datetime | None = None,
                       line: str | None = None) -> str | None:
    """Put her welcome-back line into the dialog if it is still due. ``line`` is the one the model wrote; without it
    she uses her own «где ты» line. Returns what was written, or None. Fail-silent."""
    now = now or _now()
    try:
        with SessionLocal() as s:
            if _due(s, user_id, character_id, now) is None:
                return None
            from services.life_scene import welcome_back
            handled, offer = welcome_back(s, user_id, character_id, now)
            if handled:
                line = offer
            else:
                if not line:
                    from services import retention_features_service as retention
                    line = retention.tidy_fixed_text(retention.get_character_miss(character_id))
                s.add(Message(user_id=user_id, character_id=character_id, role='assistant', content=line,
                              sender_type='girl', origin=WELCOME_ORIGIN))
            s.commit()
        if line:
            _track(user_id, character_id)
        return line or None
    except Exception:
        logger.exception('welcome back failed user=%s character=%s', user_id, character_id)
        return None


async def live_welcome(telegram_id: int, user_name: str, language_code: str | None, user_id: int,
                       character_id: str) -> str | None:
    """Have the model write her line for the chat he has just opened, and put it into the dialog."""
    key = (int(user_id), character_id)
    if key in _WRITING:
        return None
    _WRITING.add(key)
    try:
        def _silence_hours():
            with SessionLocal() as s:
                last = _due(s, user_id, character_id, _now())
                return None if last is None else max(1, int((_now() - last.created_at).total_seconds() // 3600))

        hours = await asyncio.to_thread(_silence_hours)
        if hours is None:
            return None
        line = None
        try:
            from services.chat_service import proactive_reply
            line = await proactive_reply(telegram_id, user_name, hours, language_code=language_code,
                                         character_id=character_id, topic=True, persist=False, opened=True)
        except Exception:
            logger.warning('welcome line not generated user=%s character=%s', user_id, character_id, exc_info=True)
        # He may have written while she was typing — then nothing is due any more.
        return await asyncio.to_thread(maybe_welcome_back, user_id, character_id, None, line)
    finally:
        _WRITING.discard(key)

"""V3.82.0: no second identical proactive message while the first one is still unanswered.

The tail of the chat is read from the DB: if her last line is a push (origin push / life / digest),
no message from him came after it and it is younger than WINDOW_HOURS, a new push with the same
text (or any push of the silence rail, which checks before the LLM and before any TTS) is a duplicate.
`claim` runs the check and the save under one lock, so a parallel scheduler tick cannot slip a second copy in.
"""
from __future__ import annotations

import datetime as dt
import re
import threading

from sqlalchemy import select

from services.db import SessionLocal
from models.app_models import Message

WINDOW_HOURS = 6
_lock = threading.Lock()


def _norm(text: str) -> str:
    return re.sub(r'[\W_]+', ' ', (text or '').lower()).strip()[:80]


def unanswered_push_tail(user_id: int, character_id: str, hours: float = WINDOW_HOURS):
    """Her last line if it is a still unanswered push younger than `hours`, else None."""
    try:
        from services.life_backlog import PUSHED_ORIGINS
        with SessionLocal() as s:
            row = s.scalars(select(Message).where(Message.user_id == user_id, Message.character_id == character_id)
                            .order_by(Message.created_at.desc()).limit(1)).first()
        if not row or row.role != 'assistant' or (row.origin or '') not in PUSHED_ORIGINS:
            return None
        created = row.created_at
        if created is not None and created.tzinfo is not None:
            created = created.astimezone(dt.timezone.utc).replace(tzinfo=None)
        age = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) - created if created else None
        if age is None or age > dt.timedelta(hours=hours):
            return None
        return row
    except Exception:
        return None


def is_duplicate(user_id: int, character_id: str, text: str | None = None, hours: float = WINDOW_HOURS) -> bool:
    row = unanswered_push_tail(user_id, character_id, hours)
    if row is None:
        return False
    if text is None:
        return True
    return _norm(row.content) == _norm(text)


def claim(user_id: int, character_id: str, text: str, save) -> int | None:
    """Duplicate check + `save()` under one lock; None when it is a duplicate (nothing saved)."""
    with _lock:
        if is_duplicate(user_id, character_id, text):
            return None
        return save()

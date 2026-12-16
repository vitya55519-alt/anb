"""V3.116.10: «❤️ Близость» → «🧠 Что она помнит».

Up to 8 items of the three-layer memory, his own facts first (user_memories), then the story digest lines
(story_memory = SceneMemory.summary). Each item can be deleted; «✍️ Добавить факт о себе» writes a user fact
that she reads on every next turn ([USER LONG-TERM MEMORY]).
Item ids: ``u<id>`` — a user_memories row; ``s<n>`` — line n of the story digest.
"""
from __future__ import annotations

import re
import time

from sqlalchemy import delete, select

from models.app_models import SceneMemory, UserMemory
from services.db import SessionLocal

SHOW = 8
TEXT_MAX = 160
_BAD = re.compile(r'(?i)\b(?:школ|школьн|несовершеннолет|малолет|ребён|ребен|подрост)\w*|\b1[0-7]\s*(?:лет|год)')


def _story_lines(summary: str) -> list[str]:
    return [l.strip() for l in (summary or '').split('\n') if l.strip()]


def _clean_line(line: str) -> str:
    return re.sub(r'^[-•*\s]+', '', line).strip()


def items(user_id: int, character_id: str) -> list[dict]:
    from services import long_memory
    out = [{'id': f'u{r.id}', 'kind': 'user', 'text': r.fact_text}
           for r in long_memory.facts(user_id, character_id)][:SHOW]
    if len(out) < SHOW:
        with SessionLocal() as s:
            row = s.scalar(select(SceneMemory).where(SceneMemory.user_id == user_id,
                                                     SceneMemory.character_id == character_id))
            lines = _story_lines(row.summary if row else '')
        for n, line in enumerate(lines):
            text = _clean_line(line)
            if text:
                out.append({'id': f's{n}', 'kind': 'story', 'text': text[:200]})
            if len(out) >= SHOW:
                break
    return out


def add_fact(user_id: int, character_id: str, text: str) -> dict | str:
    """His own fact. Returns the item, or an error code: 'empty' / 'unsafe' / 'full'."""
    from services import long_memory
    t = ' '.join((text or '').split())[:TEXT_MAX]
    if len(t) < 2:
        return 'empty'
    if _BAD.search(t):
        return 'unsafe'
    with SessionLocal() as s:
        if len(long_memory._active(s, user_id, character_id)) >= long_memory.MAX_FACTS:
            return 'full'
        row = UserMemory(user_id=user_id, character_id=character_id, category='profile',
                         fact_key=f'manual_{int(time.time() * 1000)}'[:64], fact_text=t, importance=3)
        s.add(row)
        s.commit()
        return {'id': f'u{row.id}', 'kind': 'user', 'text': row.fact_text}


def delete_item(user_id: int, character_id: str, item_id: str) -> bool:
    item_id = str(item_id or '')
    if re.fullmatch(r'u\d+', item_id):
        with SessionLocal() as s:
            n = s.execute(delete(UserMemory).where(UserMemory.id == int(item_id[1:]),
                                                   UserMemory.user_id == user_id)).rowcount or 0
            s.commit()
        return bool(n)
    if re.fullmatch(r's\d+', item_id) and character_id:
        with SessionLocal() as s:
            row = s.scalar(select(SceneMemory).where(SceneMemory.user_id == user_id,
                                                     SceneMemory.character_id == character_id))
            if row is None:
                return False
            lines = _story_lines(row.summary)
            n = int(item_id[1:])
            if n >= len(lines):
                return False
            del lines[n]
            row.summary = '\n'.join(lines)
            s.commit()
        return True
    return False

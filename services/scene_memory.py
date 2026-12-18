"""V3.77.5: two-level dialogue memory.

Working window: the last WINDOW (40) lines go to the model as is. Everything older is
folded, in the background and never before the reply, into one short digest per
(user, character): participants, key events, promises and conditions, where they are,
where the relationship stands. The digest rides in the system prompt before the lines.
"""
from __future__ import annotations

import asyncio
from datetime import timezone
import logging

from sqlalchemy import select, func

from services.db import SessionLocal
from models.app_models import Message, SceneMemory

logger = logging.getLogger(__name__)

WINDOW = 16            # V3.112.0: lines of working memory (8 pairs; was 40)
UPDATE_EVERY = 8       # fold the digest when this many lines have left the window
MAX_WORDS = 300
MAX_CHARS = 800        # V3.116.10: story_memory — every 8 lines, at most 800 characters
_INPUT_CHARS = 7000

SUMMARY_PROMPT = (
    'Ты ведёшь краткую память сюжета переписки двух людей. Обнови выжимку: сохрани только опорные факты — '
    'кто участвует, ключевые события, обещания и условия, где они сейчас, на каком этапе отношения. '
    'Без цитат, оценок, пересказа каждой реплики и повторов. Пиши по-русски, нейтрально, в третьем лице, '
    'коротким списком строк через дефис, не больше 800 символов. '
    'Последней строкой «- Сейчас: …» — одно текущее действие сцены; прошлые действия не копи списком, '
    'старое «Сейчас» заменяй новым. Выводи только выжимку.'
)


def get(user_id: int, character_id: str) -> str:
    try:
        with SessionLocal() as s:
            row = s.scalar(select(SceneMemory).where(SceneMemory.user_id == user_id,
                                                     SceneMemory.character_id == character_id))
            return (row.summary or '').strip() if row else ''
    except Exception:
        logger.warning('scene memory read failed user=%s', user_id, exc_info=True)
        return ''


def block(summary: str) -> str:
    summary = (summary or '').strip()
    if not summary:
        return ''
    return ('[ДОЛГАЯ ПАМЯТЬ СЮЖЕТА] Что было раньше, до последних реплик ниже. Это уже случилось: '
            'помни и не противоречь, но не пересказывай без повода.\n' + summary)


def clip_chars(text: str, limit: int = MAX_CHARS) -> str:
    """Whole lines first; the last line that does not fit is cut on a word with «…»."""
    t = (text or '').strip()
    if len(t) <= limit:
        return t
    lines = t.split('\n')
    now = lines.pop() if len(lines) > 1 and 'Сейчас' in lines[-1] else ''   # the current action line stays
    room = limit - (len(now) + 1 if now else 0)
    out = ''
    for line in lines:
        if len(out) + len(line) + 1 > room:
            if not out:
                out = line[:max(1, room - 1)].rsplit(' ', 1)[0].rstrip(',;:—-') + '…'
            break
        out = (out + '\n' + line) if out else line
    return ((out + '\n' + now) if out and now else (out or now))[:limit]


def clip_words(text: str, limit: int = MAX_WORDS) -> str:
    words = (text or '').split()
    if len(words) <= limit:
        return (text or '').strip()
    return ' '.join(words[:limit]).rstrip(',;:—-') + '…'


def _pending(user_id: int, character_id: str):
    """Lines outside the window that the digest has not seen yet."""
    with SessionLocal() as s:
        row = s.scalar(select(SceneMemory).where(SceneMemory.user_id == user_id,
                                                 SceneMemory.character_id == character_id))
        done, old = (row.upto_message_id if row else 0), (row.summary if row else '')
        ids = s.scalars(select(Message.id).where(Message.user_id == user_id,
                                                 Message.character_id == character_id)
                        .order_by(Message.id.desc()).limit(WINDOW + 1)).all()
        if len(ids) <= WINDOW:
            return old, done, []
        edge = ids[WINDOW - 1]          # first id inside the window
        rows = s.execute(select(Message.id, Message.role, Message.content)
                         .where(Message.user_id == user_id, Message.character_id == character_id,
                                Message.id > done, Message.id < edge)
                         .order_by(Message.id)).all()
        return old, done, [(r[0], r[1], (r[2] or '').strip()) for r in rows if (r[2] or '').strip()]


def _save(user_id: int, character_id: str, summary: str, upto: int) -> None:
    with SessionLocal() as s:
        row = s.scalar(select(SceneMemory).where(SceneMemory.user_id == user_id,
                                                 SceneMemory.character_id == character_id))
        if row:
            row.summary, row.upto_message_id = summary, upto
        else:
            s.add(SceneMemory(user_id=user_id, character_id=character_id, summary=summary, upto_message_id=upto))
        s.commit()


async def maybe_update(user_id: int, character_id: str) -> bool:
    """Background worker. True when the digest was rewritten."""
    try:
        old, _done, fresh = await asyncio.to_thread(_pending, user_id, character_id)
    except Exception:
        logger.warning('scene memory pending failed user=%s', user_id, exc_info=True)
        return False
    if len(fresh) < UPDATE_EVERY:
        return False
    lines, used = [], 0
    for _id, role, text in fresh:
        line = ('Он: ' if role == 'user' else 'Она: ') + text[:400]
        if used + len(line) > _INPUT_CHARS:
            break
        lines.append(line)
        used += len(line)
    upto = fresh[len(lines) - 1][0]
    from services.llm_provider_service import generate_text
    try:
        r = await generate_text(
            [{'role': 'system', 'content': SUMMARY_PROMPT},
             {'role': 'user', 'content': 'Текущая выжимка:\n' + (old or '(пока пусто)')
              + '\n\nНовые реплики:\n' + '\n'.join(lines)}],
            max_tokens=700, temperature=0.3, purpose='scene_summary')
    except Exception:
        logger.warning('scene memory summary failed user=%s', user_id, exc_info=True)
        return False
    text = clip_chars(clip_words(getattr(r, 'text', '') or ''))
    if len(text) < 20:
        return False
    await asyncio.to_thread(_save, user_id, character_id, text, upto)
    return True


# V3.116.9: active_scene_state — the [SCENE: …] line from her last detailed scene
STATE_MAX = 400


def get_state(user_id: int, character_id: str) -> str:
    try:
        with SessionLocal() as s:
            row = s.scalar(select(SceneMemory).where(SceneMemory.user_id == user_id,
                                                     SceneMemory.character_id == character_id))
            return (getattr(row, 'scene_state', '') or '').strip() if row else ''
    except Exception:
        logger.warning('scene state read failed user=%s', user_id, exc_info=True)
        return ''


def get_state_at(user_id: int, character_id: str) -> tuple[str, float]:
    """V3.116.29: the pinned state and when its row was last written (unix seconds, 0 = unknown)."""
    try:
        with SessionLocal() as s:
            row = s.scalar(select(SceneMemory).where(SceneMemory.user_id == user_id,
                                                     SceneMemory.character_id == character_id))
            if not row:
                return '', 0.0
            at = getattr(row, 'updated_at', None)
            ts = at.replace(tzinfo=timezone.utc).timestamp() if at is not None and at.tzinfo is None else (
                at.timestamp() if at is not None else 0.0)
            return (getattr(row, 'scene_state', '') or '').strip(), float(ts)
    except Exception:
        logger.warning('scene state read failed user=%s', user_id, exc_info=True)
        return '', 0.0


def fresher_state(state: str, state_at: float, card: dict, card_at: float) -> str:
    """V3.116.29 (owner: «мы в машине едем в приют — что ты несёшь?»): the place of her latest scene card beats an
    older pinned [SCENE:] state — she does not jump back to the alley of an hour ago."""
    place = str((card or {}).get('place') or '').strip()
    if place and card_at and (not state or card_at > state_at + 1):
        who = ', рядом кто-то есть' if card.get('near') else ''
        return f'Сейчас она {place}{who} (последняя сцена разговора).'
    return state


def save_state(user_id: int, character_id: str, state: str) -> None:
    state = ' '.join((state or '').split())[:STATE_MAX]
    if not state:
        return
    with SessionLocal() as s:
        row = s.scalar(select(SceneMemory).where(SceneMemory.user_id == user_id,
                                                 SceneMemory.character_id == character_id))
        if row:
            row.scene_state = state
        else:
            s.add(SceneMemory(user_id=user_id, character_id=character_id, summary='', upto_message_id=0,
                              scene_state=state))
        s.commit()


def state_block(state: str) -> str:
    state = (state or '').strip()
    if not state:
        return ''
    return ('[ACTIVE SCENE STATE] Где вы сейчас и что на ней (закреплено прошлым описанием сцены, '
            'держись этого; если он зовёт или ведёт в другое место — вы переходите туда): ' + state)


def forget(user_id: int, character_id: str) -> None:
    with SessionLocal() as s:
        s.execute(SceneMemory.__table__.delete().where(SceneMemory.user_id == user_id,
                                                       SceneMemory.character_id == character_id))
        s.commit()

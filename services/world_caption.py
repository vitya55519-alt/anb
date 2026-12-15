"""V3.115.2 (owner hotfix): her line under a photo («Попа» / «Грудь» / «Раздеть» / wardrobe) inside an active
fantasy world. The static lines and her everyday profile (husband watching football, the flat, the office)
broke the world; inside a world the caption is written from the world setting, the chapter and the last
4 messages, and nothing from the everyday bio."""
from __future__ import annotations

import asyncio
import logging

_log = logging.getLogger(__name__)

HISTORY_N = 4
TIMEOUT_S = 14
WORLD_LORE_BAN = ('Inside this world NEVER use everyday details from her ordinary profile: no husband or boyfriend '
                  'at home, no flat, TV, football, office, café, taxi, shops. Only this world\'s place, threats, '
                  'objects and clothes.')

KIND_RU = {'undress': 'ты только что разделась для него на фото', 'butt': 'ты только что прислала ему фото попы',
           'chest': 'ты только что прислала ему фото груди', 'photo': 'ты только что прислала ему своё фото',
           'hot': 'ты только что прислала ему откровенное фото'}


def world_context(telegram_id: int, character_id: str) -> dict | None:
    """{'title', 'setting', 'chapter'} of the active fantasy world, or None in the real world."""
    try:
        from services import my_world
        w = my_world.get_world(telegram_id, character_id)
        if not w:
            return None
        preset = my_world.WORLDS.get(w.get('world_id') or '') or {}
        return {'title': preset.get('ru') or 'свой мир',
                'setting': w.get('setting') or preset.get('setting') or '',
                'chapter': my_world.chapter_line(w) or ''}
    except Exception:
        _log.warning('world caption: world lookup failed', exc_info=True)
        return None


def last_messages(telegram_id: int, character_id: str, n: int = HISTORY_N) -> list[dict]:
    try:
        from sqlalchemy import select
        from models.app_models import User
        from services.db import SessionLocal
        from services.memory_service import get_recent_messages
        with SessionLocal() as s:
            uid = s.scalar(select(User.id).where(User.telegram_id == str(telegram_id)))
        if not uid:
            return []
        rows = [m for m in get_recent_messages(uid, character_id, n + 4) if (m.content or '').strip()]
        return [{'role': m.role, 'content': str(m.content)[:300]} for m in rows[-n:]]
    except Exception:
        _log.warning('world caption: history failed', exc_info=True)
        return []


def build_messages(name: str, world: dict, history: list[dict], kind: str, mood: str = '') -> list[dict]:
    sys = (f'You are {name}, an adult woman (25+), in a roleplay with him. ACTIVE WORLD: «{world["title"]}»: '
           f'{world["setting"]}. {world["chapter"]} {WORLD_LORE_BAN} '
           'Write ONE short caption in natural colloquial Russian, 1st-person feminine, 1–2 sentences, at most one '
           'emoji, that continues the current scene of the last messages (do not restart the conversation). '
           'No quotes, no narration in asterisks, no English.'
           + (f' Your mood: {mood} — let it show.' if mood and mood != 'neutral' else ''))
    convo = '\n'.join(f"{'Он' if m['role'] == 'user' else 'Ты'}: {m['content']}" for m in history) or '(начало сцены)'
    return [{'role': 'system', 'content': sys},
            {'role': 'user', 'content': f'Последние сообщения:\n{convo}\n\nСейчас {KIND_RU.get(kind, KIND_RU["photo"])}. '
                                        'Подпись к фото:'}]


def clean(text: str) -> str:
    from services.output_sanitizer import cap_emoji
    t = (text or '').strip().strip('«»"').strip()
    for tag in ('[GIRL]', '[/GIRL]'):
        t = t.replace(tag, '')
    t = t.split('\n')[0].strip()
    return cap_emoji(t, 1)[:220]


async def caption(telegram_id: int, character_id: str, name: str, kind: str, mood: str = '') -> str:
    """Her in-world line, or '' (real world, no key, timeout) — the caller keeps its static line."""
    world = await asyncio.to_thread(world_context, telegram_id, character_id)
    if not world:
        return ''
    history = await asyncio.to_thread(last_messages, telegram_id, character_id)
    msgs = build_messages(name, world, history, kind, mood)
    try:
        from services import arliai_route
        text, _done, _r = await asyncio.wait_for(arliai_route.complete(msgs, max_tokens=120), TIMEOUT_S)
        return clean(text)
    except Exception:
        _log.info('world caption: no line user=%s', telegram_id, exc_info=True)
        return ''

"""Admin-edited heroine personality (V3.75.6).

Priority in a chat: admin_only override (admin chats only) > global override > the default character block.
The text goes into the system prompt as a HIGHEST PRIORITY block; looks (Seedream) are untouched.
Hard limits (adults only, no animals/minors/force/blood) stay in the other prompt blocks and are not editable here.
"""
from __future__ import annotations

import logging

from sqlalchemy import select

_log = logging.getLogger(__name__)
MAX_LEN = 2000
SCOPES = ('global', 'admin_only')
PRESETS = [
    ('dominant', '🔥 Дерзкая / доминантная', 'Дерзкая, уверенная, доминантная: сама ведёт разговор, командует, подкалывает, не терпит скуку и любит, когда ей уступают. Говорит коротко и с напором.'),
    ('submissive', '🥺 Покорная / нежная', 'Нежная, мягкая и покорная: ласково смотрит снизу вверх, просит, а не требует, стесняется и тянется к нему. Говорит тепло и тихо.'),
    ('naughty', '😈 Развратная без тормозов', 'Развратная и раскованная без тормозов: открыто хочет его, говорит о желаниях прямо и подробно, сама провоцирует и предлагает продолжение. Всё по взаимному согласию.'),
    ('bitch', '💅 Стерва / ревнивая', 'Стерва с острым языком: ревнивая, ироничная, любит проверять его и дразнить, мирится только после настоящих знаков внимания.'),
    ('alive', '🤬 Живая / с матом и юмором', 'Живая и очень разговорная: шутит, подкалывает, иногда крепко выражается, как близкая подруга, много юмора и самоиронии.'),
]


def _clean(text: str) -> str:
    return ' '.join(str(text or '').split())[:MAX_LEN] if '\n' not in str(text or '') else '\n'.join(
        ln.strip() for ln in str(text).strip().splitlines() if ln.strip())[:MAX_LEN]


def _get(character_id: str, scope: str) -> str:
    try:
        from services.db import SessionLocal
        from models.app_models import CharacterPersonalityOverride as M
        with SessionLocal() as s:
            row = s.execute(select(M).where(M.character_id == character_id, M.scope == scope)).scalar_one_or_none()
            return (row.custom_personality or '').strip() if row else ''
    except Exception:
        _log.warning('personality override read failed', exc_info=True)
        return ''


def resolve(character_id: str, telegram_id) -> dict:
    """{'text', 'scope'} of the active override for this chat, or {} for the default character."""
    from services.pov_mode import is_admin
    if is_admin(telegram_id):
        t = _get(character_id, 'admin_only')
        if t:
            return {'text': t, 'scope': 'admin_only'}
    t = _get(character_id, 'global')
    return {'text': t, 'scope': 'global'} if t else {}


def block_for(character_id: str, telegram_id, guest_id: str = '') -> str:
    """The system-prompt text to append ('' when nothing is overridden)."""
    out = ''
    try:
        r = resolve(character_id, telegram_id)
        if r:
            out += ('\n\nCHARACTER PERSONALITY (HIGHEST PRIORITY):\n' + r['text'] +
                    '\nFollow this personality, tone, and behavior strictly in all replies '
                    '(both solo and Duo, both Romance and Uncensored).')
        if guest_id:
            g = resolve(guest_id, telegram_id)
            if g:
                out += ('\n\nSECOND GIRL PERSONALITY (HIGHEST PRIORITY for her lines):\n' + g['text'])
    except Exception:
        _log.warning('personality block failed', exc_info=True)
    return out


def save(character_id: str, scope: str, text: str) -> str | None:
    """None on success, else an error code."""
    if scope not in SCOPES:
        return 'bad_scope'
    text = _clean(text)
    if len(text) < 3:
        return 'empty'
    from services.db import SessionLocal
    from models.app_models import CharacterPersonalityOverride as M
    with SessionLocal() as s:
        row = s.execute(select(M).where(M.character_id == character_id, M.scope == scope)).scalar_one_or_none()
        if row is None:
            s.add(M(character_id=character_id, scope=scope, custom_personality=text))
        else:
            row.custom_personality = text
        s.commit()
    return None


def reset(character_id: str, scope: str) -> None:
    from services.db import SessionLocal
    from models.app_models import CharacterPersonalityOverride as M
    with SessionLocal() as s:
        for row in s.execute(select(M).where(M.character_id == character_id, M.scope == scope)).scalars():
            s.delete(row)
        s.commit()

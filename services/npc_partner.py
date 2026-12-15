"""V3.116.1: «🎭 Партнёр участвует в диалоге» — the third person of her marital status speaks in the chat.

One switch per user + character (off by default) under «Семейное положение». Its caption, the
[NPC: …] tag and the scene follow the picked status and its «завязка»: Парень, Муж (best friend /
bored / away), Начальник, Отец (Мачеха), Бывший, Партнёр. Two scene formats: ``secret`` (behind his
back) and ``watching`` (right in front of him). «Свободна» (and «С тобой» / «Твоя жена», where the
user himself is the partner) has no block at all.

The NPC line is text only: it rides the [NPC: Имя]…[/NPC] split of services.npc_lines, never reaches
TTS (strip_npc_blocks) and never reaches a photo prompt (photos stay solo).
"""
from __future__ import annotations

import re

MODES = ('secret', 'watching')
DEFAULT_MODE = 'secret'
SUBTITLE = 'Будет отвечать текстом в чате (без голоса и фото)'
PILLS = {'secret': '🫣 Тайно за спиной', 'watching': '🔥 На его глазах'}
ROLE_NAMES = ('Муж', 'Парень', 'Отец', 'Начальник', 'Бывший', 'Партнёр')


def _cfg(label: str, tag: str, secret: str, watching: str, pills: dict | None = None) -> dict:
    return {'label': label, 'tag': tag, 'secret': secret, 'watching': watching, 'pills': dict(pills or PILLS)}


_BOYFRIEND = _cfg(
    '🎭 Парень участвует в диалоге', 'Парень',
    'Парень в соседней комнате или вот-вот вернётся домой; переписка и близость шёпотом, с риском спалиться.',
    'Парень в курсе: наблюдает со стороны, подначивает девушку или сам участвует в сцене.')
_BORING = _cfg(
    '🎭 Муж участвует в диалоге', 'Муж',
    'Муж в той же комнате или квартире — в наушниках или за ТВ — и не замечает, что происходит у него под носом.',
    'Муж устал и равнодушен, но смотрит со стороны или сам разрешает жене развлечься.')

# (status, sub_scenario id or None for «any / not picked yet») -> config
NPC_PARTNER_CONFIG: dict[tuple[str, str | None], dict] = {
    ('mar_boyfriend', None): _BOYFRIEND,
    ('mar_married', 'friends_wife'): _cfg(
        '🎭 Друг (муж) участвует в диалоге', 'Муж',
        'Муж — лучший друг пользователя — рядом: за стенкой, на кухне или на смене; максимальный риск предательства.',
        'Муж наблюдает, одобряет или сам подталкивает жену к своему лучшему другу.'),
    ('mar_married', 'bosses_wife'): _cfg(
        '🎭 Начальник (муж) участвует в диалоге', 'Начальник',
        'Начальник в соседнем кабинете или на объекте; риск увольнения и разоблачения.',
        'Начальник смотрит, контролирует процесс с позиции власти или подключается сам.'),
    ('mar_married', 'stepmom'): _cfg(
        '🎭 Отец участвует в диалоге', 'Отец',
        'Отец спит в соседней спальне или вышел во двор; страх, что он вот-вот зайдёт в комнату.',
        'Отец знает о происходящем, наблюдает или одобряет запретную близость.'),
    ('mar_married', 'boring_marriage'): _BORING,
    ('mar_married', 'husband_away'): _cfg(
        '🎭 Муж (звонки / приезд)', 'Муж',
        'Муж звонит по видео или телефону в самый пиковый момент или внезапно возвращается раньше срока.',
        'Муж смотрит по видеосвязи из командировки и комментирует происходящее.',
        {'secret': '📞 Звонки / внезапный приезд', 'watching': '📹 Смотрит по видеосвязи'}),
    ('mar_married', None): _BORING,
    ('mar_divorced', None): _cfg(
        '🎭 Бывший муж участвует в диалоге', 'Бывший',
        'Бывший муж ломится в дверь, звонит или заехал за вещами, пока вы вместе.',
        'Бывший муж случайно застаёт сцену или наблюдает — в рамках провокации или мести.'),
    ('mar_open', None): _cfg(
        '🎭 Партнёр участвует в диалоге', 'Партнёр',
        'Героиня нарушает договорённость: встречается втайне от партнёра, который где-то рядом.',
        'Свободный формат: партнёр рядом, смотрит, поощряет или участвует сам.'),
}


def config_for(status: str | None, sub_id: str | None = None) -> dict | None:
    """The switch config for her status + «завязка»; None = the block is hidden (Свободна etc.)."""
    st = status or 'mar_single'
    return NPC_PARTNER_CONFIG.get((st, sub_id or None)) or NPC_PARTNER_CONFIG.get((st, None))


def tag_name(status: str | None, sub_id: str | None = None) -> str:
    c = config_for(status, sub_id)
    return c['tag'] if c else ''


def norm_mode(mode: str | None) -> str:
    return mode if mode in MODES else DEFAULT_MODE


def ui(status: str | None, sub_id: str | None, enabled: bool, mode: str | None) -> dict:
    """What the Mini App draws: {'visible': False} for «Свободна»."""
    c = config_for(status, sub_id)
    if not c:
        return {'visible': False}
    m = norm_mode(mode)
    return {'visible': True, 'label': c['label'], 'subtitle': SUBTITLE, 'tag': c['tag'],
            'enabled': bool(enabled), 'mode': m,
            'modes': [{'id': k, 'title': c['pills'][k]} for k in MODES]}


def prompt_block(status: str | None, sub_id: str | None, enabled: bool, mode: str | None,
                 world_on: bool = False) -> str:
    """System-prompt block. '' when her status has no third person."""
    c = config_for(status, sub_id)
    if not c:
        return ''
    tag = c['tag']
    if not enabled:
        if world_on:   # side characters of the world still speak; only the partner stays silent
            return (f'[NPC PARTNER OFF] «{tag}» never speaks in this chat: no [NPC: {tag}] block, no line of his. '
                    'He may exist off-screen, as her status says.')
        return ('[NPC PARTNER OFF] Strictly one-on-one with her: never output any [NPC: …] block. '
                f'«{tag}» stays off-screen — physically near as her status says (another room, a call, '
                'on his way), the risk is felt, but he never writes in the chat himself.')
    m = norm_mode(mode)
    world = (' A world/setting is active — place him inside that world and its era, speaking its language.'
             if world_on else ' Adapt him to the current place and situation of the scene.')
    return (
        '[ACTIVE NPC PARTNER]\n'
        f'Role: {tag}. Scene format: {"behind his back" if m == "secret" else "right in front of him"} — {c[m]}\n'
        f'Every 2–4 messages, or at a sharp moment, add one short live line of his as a separate block '
        f'[NPC: {tag}] … [/NPC] (1st person, 1–2 phrases, no stage notes); her own line stays in [GIRL] … [/GIRL].'
        f'{world} He is text only: he is never in her photos and never speaks with her voice.\n'
        '[/ACTIVE NPC PARTNER]'
    )


_ROLE_RE = re.compile(r'(?i)^\s*(?:бывш\w*\s+)?(муж|парень|отец|папа|начальник|босс|бывший|партн[её]р)\b')


def is_partner_name(name: str | None) -> bool:
    return bool(_ROLE_RE.match(name or ''))


def filter_npcs(npcs: list[dict], status: str | None, sub_id: str | None, enabled: bool) -> list[dict]:
    """Server-side guard: with the switch off the partner never gets a bubble; on — his name is the tag."""
    c = config_for(status, sub_id)
    if not c or not npcs:
        return list(npcs or [])
    if not enabled:
        return [n for n in npcs if not is_partner_name(n.get('name'))]
    out = []
    for n in npcs:
        if is_partner_name(n.get('name')):
            n = {**n, 'name': c['tag']}
        out.append(n)
    return out


_NPC_BLOCK = re.compile(r'\[\s*NPC\b[^\]\n]{0,44}\][\s\S]*?(?:\[\s*/\s*NPC\s*\]|(?=\[\s*/?\s*GIRL\b)|\Z)', re.I)


def strip_npc_blocks(text: str) -> str:
    """Every [NPC: …]…[/NPC] block (any role, any spelling) is cut with its words — the TTS never reads him."""
    if not text or 'npc' not in text.lower():
        return text or ''
    return re.sub(r'[ \t]{2,}', ' ', _NPC_BLOCK.sub('', text)).strip()


# ── storage on the relationship row ──
def get(db_user_id: int, character_id: str) -> tuple[bool, str]:
    from sqlalchemy import select
    from models.relationship_models import UserCharacterRelationship as R
    from services.db import SessionLocal
    with SessionLocal() as s:
        row = s.execute(select(R.npc_partner_enabled, R.npc_partner_mode)
                        .where(R.user_id == db_user_id, R.character_id == character_id)).first()
    if not row:
        return False, DEFAULT_MODE
    return bool(row[0]), norm_mode(row[1])


def set_for(db_user_id: int, character_id: str, enabled: bool | None = None, mode: str | None = None) -> tuple[bool, str]:
    if mode is not None and mode not in MODES:
        raise ValueError('bad_mode')
    from sqlalchemy import select
    from models.relationship_models import UserCharacterRelationship as R
    from services.db import SessionLocal
    with SessionLocal() as s:
        row = s.scalar(select(R).where(R.user_id == db_user_id, R.character_id == character_id))
        if row is None:
            row = R(user_id=db_user_id, character_id=character_id, path_axis=0.0)
            s.add(row)
        if enabled is not None:
            row.npc_partner_enabled = bool(enabled)
        if mode is not None:
            row.npc_partner_mode = mode
        s.commit()
        return bool(row.npc_partner_enabled), norm_mode(row.npc_partner_mode)


def effective_status(db_user_id: int, character_id: str) -> str:
    """Her status as the app shows it: his pick, else the constructor's, else «Свободна»."""
    from sqlalchemy import select
    from models.relationship_models import UserCharacterRelationship as R
    from services.db import SessionLocal
    with SessionLocal() as s:
        cur = s.scalar(select(R.marital_status).where(R.user_id == db_user_id, R.character_id == character_id))
    if cur:
        return cur
    try:
        from services.custom_character_service import is_custom_character
        from services.webapp_service import _default_marital
        return _default_marital(character_id, is_custom_character(character_id)) or 'mar_single'
    except Exception:
        return 'mar_single'


def state(db_user_id: int, character_id: str) -> dict:
    """{'status', 'sub', 'enabled', 'mode'} for one pair — the chat turn and the Mini App read the same."""
    from services import sub_scenarios
    status = effective_status(db_user_id, character_id)
    sub = sub_scenarios.get(db_user_id, character_id)
    if sub_scenarios.status_of(sub) != status:
        sub = ''
    enabled, mode = get(db_user_id, character_id)
    return {'status': status, 'sub': sub, 'enabled': enabled, 'mode': mode}

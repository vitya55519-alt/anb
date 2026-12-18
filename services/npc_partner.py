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


# V3.116.2: worlds with no peaceful life — he never mentions a bath, a TV or the office there
_NO_PEACE = ('ванна', 'душ', 'телевизор', 'сериал', 'офис', 'работа в офисе', 'доставка', 'такси', 'интернет',
             'холодильник', 'магазин')


def _world_rule(world: dict | None) -> str:
    if not world:
        return ''
    title, setting = '', ''
    try:
        from services import my_world
        base = my_world.WORLDS.get(world.get('world_id') or '') or {}
        title = base.get('ru') or ('свой мир' if world.get('world_id') == 'custom' else '')
        no_civ = (world.get('world_id') or '') in getattr(my_world, 'NO_CIVILIZATION_WORLDS', ())
        everyday = (world.get('world_id') or '') in getattr(my_world, 'EVERYDAY_WORLDS', ())
    except Exception:
        no_civ = everyday = False
    setting = re.sub(r'\s+', ' ', str(world.get('setting') or '')).strip()[:300]
    rule = (f' WORLD LOCK: the scene is in the world «{title or "active world"}»'
            + (f' ({setting})' if setting else '')
            + ('. Every [NPC] line of his belongs 100% to this world and its twist (today\'s city: phones, '
               'offices and flats are normal here).' if everyday else
               '. Every [NPC] line of his belongs 100% to this world, its era, dangers and objects; '
               'he lives there, not in a modern flat.'))
    if no_civ or world.get('historical'):
        rule += (' He never mentions peaceful modern life: ' + ', '.join(_NO_PEACE) + ' — none of it exists here.')
    return rule


# V3.116.6: [WORLD + RELATIONSHIP ADAPTER] — her marital status lives inside the medieval world, not in a modern flat
_MEDIEVAL_ANACHRONISMS = 'offices, cars, phones, calls, TV, a bath with a tap, the internet, money transfers'
_MEDIEVAL_WHERE = {
    'tavern': 'drinks ale in the common room of the tavern one floor below',
    'hayloft': 'sees to the horses in the yard below the hayloft',
    'bathhouse': 'chops wood behind the bathhouse wall',
    'hearth_bedroom': 'sleeps behind the wooden partition by the hearth',
    'forest_stream': 'hunts nearby in the same forest, his horn can be heard',
    'manor': 'receives guests in the great hall of the manor',
}


def relationship_adapter(world: dict | None, status: str | None, sub_id: str | None) -> str:
    """'' unless the medieval / New World world meets a status with a third person."""
    if not world or world.get('world_id') not in ('medieval', 'new_world_colonies'):
        return ''
    c = config_for(status, sub_id)
    if not c:
        return ''
    if world.get('world_id') == 'new_world_colonies':   # V3.116.11: the [NPC] is a man of the current shore
        from services import new_world
        return new_world.npc_adapter(world, c['tag'], stepmom=(status == 'mar_married' and sub_id == 'stepmom'))
    try:
        from services import my_world
        loc = my_world.location_key(world)
    except Exception:
        loc = ''
    where = _MEDIEVAL_WHERE.get(loc) or _MEDIEVAL_WHERE['tavern']
    tag = c['tag']
    if status == 'mar_married' and sub_id == 'stepmom':
        who = ('She is the young wife of the tavern keeper / lord of the house, the user is his grown son (an adult man, '
               'no blood tie); they all live under one roof — the roadside tavern, the farmstead or the manor. '
               f'[NPC: {tag}] is the head of the tavern / house and stays near, by the distance rules: '
               f'right now he {where} (or he is busy with the horses in the yard, or asleep behind the wooden partition).')
    else:
        who = (f'«{tag}» lives in this medieval world as well (a knight, a tavern keeper, a lord, a farmer) and stays near: '
               f'right now he {where}.')
    return ('[WORLD + RELATIONSHIP ADAPTER] World «Средневековье». ' + who
            + f' No anachronisms in her lines or in [NPC: {tag}] lines: no {_MEDIEVAL_ANACHRONISMS}. '
              'They speak of ale, horses, candles, the hearth, the guard, the lord and the road.')


def prompt_block(status: str | None, sub_id: str | None, enabled: bool, mode: str | None,
                 world_on: bool = False, *, partner_name: str = '', world: dict | None = None,
                 awake: bool = False) -> str:
    """System-prompt block. '' when her status has no third person."""
    c = config_for(status, sub_id)
    if not c:
        return ''
    tag = c['tag']
    world_on = bool(world_on or world)
    if not enabled:
        if world_on:   # side characters of the world still speak; only the partner stays silent
            _ad = relationship_adapter(world, status, sub_id)
            return (f'[NPC PARTNER OFF] «{tag}» never speaks in this chat: no [NPC: {tag}] block, no line of his. '
                    'He may exist off-screen, as her status says.' + ('\n' + _ad if _ad else ''))
        return ('[NPC PARTNER OFF] Strictly one-on-one with her: never output any [NPC: …] block. '
                f'«{tag}» stays off-screen — physically near as her status says (another room, a call, '
                'on his way), but he never writes in the chat himself. Mention him RARELY: about once in '
                f'{RARE_EVERY} replies, one short phrase, never in two replies in a row, and not at all during '
                'intimacy or sex unless the user brings him up.')
    m = norm_mode(mode)
    who = f'{tag}' + (f' (his name is {partner_name})' if partner_name else '')
    if world_on:
        place = _world_rule(world) or ' A world/setting is active — place him inside that world and its era, speaking its language.'
        _ad = relationship_adapter(world, status, sub_id)
        if _ad:
            place += ' ' + _ad
    else:
        place = ' Adapt him to the current place and situation of the scene.'
    if m == 'watching':
        fmt = (' WATCHING: he is awake and present, he does not hide «asleep behind the door» — he reacts to what '
               'happens and to the user\'s provocations in his own character.')
    else:
        fmt = ''
    timeline = (' ONE TIMELINE: keep track of where he is and whether he is awake; once he has woken up or spoken, '
                'he stays awake and where he was — never call him asleep again unless the scene shows him falling asleep.')
    if awake:
        timeline += f' RIGHT NOW: {tag} spoke in the last messages — he is AWAKE and in the scene; do not say he sleeps.'
    return (
        '[ACTIVE NPC PARTNER]\n'
        f'Role: {who}. Scene format: {"behind his back" if m == "secret" else "right in front of him"} — {c[m]}{fmt}\n'
        f'Every 2–4 messages, or at a sharp moment, add one short live line of his as a separate block '
        f'[NPC: {tag}] … [/NPC] (1st person, 1–2 phrases, no stage notes); her own line stays in [GIRL] … [/GIRL]. '
        f'Tags are Latin letters only: [GIRL], [NPC: {tag}].'
        f'{place}{timeline} He is text only: he is never in her photos and never speaks with her voice.\n'
        '[/ACTIVE NPC PARTNER]'
    )


# ── V3.116.2: he speaks to the husband directly — «Артём, как спалось?» → the [NPC] block is mandatory ──
_ROLE_WORDS = r'муж|мужик|мужу|парень|отец|отец|папа|пап|батя|начальник|шеф|босс|бывший|партн[её]р'
_VOC_TAIL = r'\s*(?:[,!?]|$)'


def _name_forms(name: str) -> list[str]:
    n = (name or '').strip().lower().replace('ё', 'е')
    if len(n) < 3:
        return []
    return [re.escape(n)]


def addressed_partner(user_text: str, partner_name: str = '') -> bool:
    """True when he speaks TO the partner: «Артём, …», «Муж, ты где?», «эй, начальник», «…, Артем?»."""
    t = (user_text or '').strip().lower().replace('ё', 'е')
    if not t:
        return False
    words = _ROLE_WORDS.replace('ё', 'е').replace('[её]', 'е')
    alts = [words] + _name_forms(partner_name)
    who = '(?:' + '|'.join(alts) + ')'
    # at the very start or after a sentence break / «эй», followed by a comma, «!», «?» or the end
    if re.search(rf'(?:^|[.!?…]\s+|\bэй,?\s+|\bслышь,?\s+)(?:{who}){_VOC_TAIL}', t):
        return True
    # «…, Артём?» / «…, муж!» — a vocative at the end of a phrase
    return bool(re.search(rf',\s*(?:{who})\s*[!?]', t))


def direct_note(tag: str, partner_name: str = '') -> str:
    who = f'«{tag}»' + (f' ({partner_name})' if partner_name else '')
    return (f'[ОН ОБРАЩАЕТСЯ НАПРЯМУЮ К {who}. В ЭТОМ ХОДУ ОБЯЗАТЕЛЬНО: первым блоком [NPC: {tag}] … [/NPC] — '
            'его прямой ответ на вопрос, от первого лица, 1–2 живые фразы, в его характере и в текущем мире. '
            'Не пересказывай его реакцию своими словами. Потом, если к месту, твоя короткая реакция в [GIRL] … [/GIRL].]')


def partner_spoke_recently(db_user_id: int, character_id: str, last: int = 3) -> bool:
    """His [NPC] bubble is among the last few lines — he is awake and in the scene."""
    try:
        from sqlalchemy import select
        from models.app_models import Message
        from services.db import SessionLocal
        with SessionLocal() as s:
            rows = s.execute(select(Message.sender_type, Message.sender_name).where(
                Message.user_id == db_user_id, Message.character_id == character_id,
                Message.role == 'assistant').order_by(Message.id.desc()).limit(max(1, last) * 2)).all()
    except Exception:
        return False
    return any(st == 'npc' and is_partner_name(nm) for st, nm in rows[:last * 2])


def partner_name_for(character_id: str) -> str:
    try:
        from services.marital_arcs import partner_name
        return partner_name(character_id) or ''
    except Exception:
        return ''


_ROLE_RE = re.compile(r'(?i)^\s*(?:бывш\w*\s+)?(муж|парень|отец|папа|начальник|босс|бывший|партн[её]р)\b')


def is_partner_name(name: str | None) -> bool:
    return bool(_ROLE_RE.match(name or ''))


def filter_npcs(npcs: list[dict], status: str | None, sub_id: str | None, enabled: bool,
                partner_name: str = '') -> list[dict]:
    """Server-side guard: with the switch off the partner never gets a bubble; on — his name is the tag."""
    c = config_for(status, sub_id)
    if not c or not npcs:
        return list(npcs or [])
    pn = (partner_name or '').strip().lower().replace('ё', 'е')

    def _his(name):
        n = (name or '').strip().lower().replace('ё', 'е')
        return is_partner_name(name) or bool(pn and (n == pn or n.startswith(pn + ' ')))
    if not enabled:
        return [n for n in npcs if not _his(n.get('name'))]
    return [{**n, 'name': c['tag']} if _his(n.get('name')) else n for n in npcs]


from services.npc_lines import GIRL_W as _G, NPC_W as _N   # noqa: E402  (Latin + Cyrillic look-alikes)
_NPC_BLOCK = re.compile(rf'\[\s*{_N}\b[^\]\n]{{0,44}}\][\s\S]*?(?:\[\s*/\s*{_N}\s*\]|(?=\[\s*/?\s*{_G}\b)|\Z)', re.I)
_NPC_HINT = re.compile(_N, re.I)


def strip_npc_blocks(text: str) -> str:
    """Every [NPC: …]…[/NPC] block (any role, any spelling) is cut with its words — the TTS never reads him."""
    if not text or not _NPC_HINT.search(text):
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


# ── V3.116.28 (owner: «Муж муж заебал»): with the switch off he is a rare detail, not a refrain ──
# Every reply of the romance chat said «Олег в гостиной щёлкает пультом». Now: the prompt asks for a rare
# mention, a per-turn note forbids him right after a reply that named him, and a reply that still names
# him twice in a row loses that sentence. His own [NPC] lines (switch on) are not touched.
RARE_EVERY = 7          # «about once in RARE_EVERY replies»
_ROLE_FORMS = {
    'Муж': r'муж(?:а|у|ем|е|ья|ей|ьям)?|супруг(?:а|у|ом|е)?|благоверн\w*',
    'Парень': r'парень|парн(?:я|ю|ем|е)|бойфренд\w*',
    'Начальник': r'начальник\w*|шеф(?:а|у|ом|е)?|босс(?:а|у|ом|е)?',
    'Отец': r'отец|отц(?:а|у|ом|е)|папа|папы|папе|папу|папой|бат(?:я|и|е|ю|ей)',
    'Бывший': r'бывш(?:ий|его|ему|им|ем)',
    'Партнёр': r'партн[её]р(?:а|у|ом|е)?',
}


def _name_stem(name: str) -> str:
    n = (name or '').strip().lower().replace('ё', 'е')
    if len(n) < 3 or not n.isalpha():
        return ''
    return n[:-1] if n[-1] in 'аяйь' and len(n) > 3 else n


def mention_rx(status: str | None, sub_id: str | None, partner_name: str = ''):
    """Regex for her partner (role word or his name in any case form); None when her status has no partner."""
    c = config_for(status, sub_id)
    if not c:
        return None
    alts = [_ROLE_FORMS.get(c['tag'], '')]
    stem = _name_stem(partner_name)
    if stem:
        alts.append(re.escape(stem) + r'\w{0,3}')
    alts = [a for a in alts if a]
    if not alts:
        return None
    return re.compile(r'(?<![\w-])(?:' + '|'.join(alts) + r')(?![\w-])', re.I)


def _plain(text: str) -> str:
    return strip_npc_blocks(text or '').lower().replace('ё', 'е')


def mentions(text: str, rx) -> bool:
    return bool(rx and text and rx.search(_plain(text)))


def recent_mentions(replies: list[str], rx, last: int = 3) -> int:
    """How many of her last ``last`` replies named him."""
    return sum(1 for r in list(replies or [])[-last:] if mentions(r, rx))


def rare_note(status: str | None, sub_id: str | None, partner_name: str = '') -> str:
    tag = tag_name(status, sub_id) or 'Муж'
    who = f'«{tag}»' + (f' ({partner_name})' if partner_name else '')
    return (f'[{tag.upper()} — РЕДКО] Ты уже упоминала {who} недавно. В ЭТОМ ответе — ни слова о нём: не называй '
            'его, не говори, где он и что делает, никаких «он за стенкой / в гостиной / может зайти». '
            'Только ты, пользователь и то, что происходит между вами сейчас.')


_SENT = re.compile(r'[^.!?…]+(?:[.!?…]+|$)\s*')


def drop_mentions(text: str, rx) -> str:
    """Cut the sentences of her reply that name him; the reply stays as it was if too little would be left.
    [NPC: …] blocks are kept whole (his own line when the switch is on)."""
    if not text or not rx or _NPC_HINT.search(text):
        return text or ''
    parts = _SENT.findall(text)
    keep = [p for p in parts if not rx.search(p.lower().replace('ё', 'е'))]
    if len(keep) == len(parts):
        return text
    out = ''.join(keep).strip()
    if len(out) < max(40, int(len(text.strip()) * 0.45)):
        return text
    return out

"""V3.101.0: side characters of the scene (дед Коля in the zombie world, a taxi driver, a barman) speak in the
same GLM answer as the heroine: [GIRL]…[/GIRL] and [NPC: Имя]…[/NPC]. One request, two bubbles; the NPC
bubble is plain text — no voice (her TTS never reads a man's line), no avatar, no photo buttons."""
from __future__ import annotations

import re
import threading
import time

# compact rule for the GLM prompt (≈130 tokens)
RULE = (
    # V3.113.0: the same rule in English (fewer tokens, the model follows it closer); tags and examples stay
    'FORMAT: your own line always goes inside [GIRL] … [/GIRL]. Only when a third person is really in the scene '
    '(a partner in the fantasy world, a driver, a bartender) and his words heighten the moment, add his direct '
    'speech as a separate [NPC: Имя или роль] … [/NPC] block before or after yours; alone together — only [GIRL]. '
    'NPC: 1st person, 1–2 short live phrases, no stage notes; no part in intimacy unless HE led the plot there (если повёл — NPC участвует, как он задал). '
    'Never retell or quote someone else\'s words in your line («Коля бубнит: …») — не цитируй, the NPC says it in his own block.'
)

_ASK = re.compile(r'(?i)\b(ответь|ответьте|скажи|скажите|что скажешь|что думаешь|а ты что|говори|подтверди|объясни)\b')
_ADDR = re.compile(r'^\s*(?:((?i:дед|дедушка|дядя|тётя|тетя|бабка|бабушка|док|доктор|капитан|сержант))\s+)?([А-ЯЁ][а-яё]{1,20})\s*[,!:]')


def addressed(user_text: str, heroine: str = '') -> str:
    """«Дед Коля, ответь» → 'дед Коля'; '' when he speaks to her (or to nobody by name)."""
    t = (user_text or '').strip()
    m = _ADDR.match(t)
    if not m or not _ASK.search(t):
        return ''
    name = m.group(2)
    if heroine and name.lower()[:4] == str(heroine).strip().lower()[:4]:
        return ''
    return ((m.group(1).lower() + ' ') if m.group(1) else '') + name


def direct_note(name: str) -> str:
    return (f'[ОН ОБРАЩАЕТСЯ НЕ К ТЕБЕ, А К ПЕРСОНАЖУ СЦЕНЫ «{name}». Первым блоком ответь от его лица: '
            f'[NPC: {name}] … [/NPC] — 1–2 живые фразы от первого лица. Потом, если к месту, твоя короткая реакция '
            'в [GIRL] … [/GIRL]. Не отвечай за него своими словами.]')
NPC_PREFIX = 'Персонаж сцены — '
MAX_NPC = 2

# V3.101.2: GLM writes «[ GIRL ]», «[/ GIRL]», «[npc : Коля]» — spaces and case are tolerated
# V3.116.2: Qwen swaps Latin letters for Cyrillic look-alikes — «[ГIRL]», «[НPC: Муж]», «[/GІRL]»
GIRL_W = r'[GГ][IІ]RL'
NPC_W = r'[NН][PР][CС]'
_KIND = rf'(?:{GIRL_W}|{NPC_W})'
_TAG = re.compile(rf'\[\s*({_KIND})\s*(?::\s*([^\]\n]{{1,40}}?))?\s*\]([\s\S]*?)'
                  rf'(?:\[\s*/\s*{_KIND}\s*\]|(?=\[\s*/?\s*{_KIND}\b)|\Z)', re.I)
_STRAY = re.compile(rf'\[\s*/?\s*{_KIND}\b[^\]\n]{{0,44}}\]', re.I)
_ANY = re.compile(rf'\[\s*/?\s*{_KIND}\b|\[[A-Za-zА-Яа-яЁё ]{{2,24}}:[^\]\n]{{1,120}}\]', re.I)
_NPC_BODY = re.compile(rf'\[\s*{NPC_W}\b[^\]]*\][\s\S]*?(?:\[\s*/\s*{NPC_W}\s*\]|\Z)', re.I)


def _is_girl(kind: str) -> bool:
    return (kind or ' ')[0].upper() in 'GГ'


# V3.103.0: a leaked role card «[Роль: Снежана, помощница капитана…]» never reaches the bubble or the voice
_CARD = re.compile(r'\[[A-Za-zА-Яа-яЁё ]{2,24}:[^\]\n]{1,120}\]')


def _npc_clean(text: str) -> str:
    from services.output_sanitizer import strip_emoji, strip_service_tags
    t = re.sub(r'<think>[\s\S]*?</think>', '', text or '', flags=re.I)
    t = re.sub(r'\*[^*\n]{0,200}\*', '', t)                       # *ремарки*
    t = strip_service_tags(t)
    t = strip_emoji(t)
    t = re.sub(r'^[\s«"“„]+|[»"”\s]+$', '', t)
    t = re.sub(r'\s{2,}', ' ', t).strip()
    try:
        from services.text_sanitizer import restore_sentence_dots
        t = restore_sentence_dots(t)
    except Exception:
        pass
    from services.text_sanitizer import finish_bubble   # V3.116.2
    return finish_bubble(t[:400])


def split(raw: str) -> tuple[str, list[dict]]:
    """(her text, [{'name', 'text', 'pos': 'before'|'after'}]). No tags at all → the whole answer is hers."""
    raw = raw or ''
    if not _ANY.search(raw):
        return raw, []
    girl, npcs, seen_girl = [], [], False
    for m in _TAG.finditer(raw):
        kind, name, body = m.group(1), (m.group(2) or '').strip(), m.group(3)
        if _is_girl(kind):
            if body.strip():
                girl.append(_STRAY.sub('', body).strip())
                seen_girl = True
        else:
            text = _npc_clean(_STRAY.sub('', body))
            if text and len(npcs) < MAX_NPC:
                npcs.append({'name': (name or 'Персонаж')[:32], 'text': text,
                             'pos': 'after' if seen_girl else 'before'})
    her = '\n\n'.join(g for g in girl if g)
    if not her:   # tags but no hers: keep what is outside of the NPC blocks
        her = _STRAY.sub('', _NPC_BODY.sub('', raw)).strip()
    return her, npcs


def strip_tags(text: str) -> str:
    """Last guard: no [GIRL]/[NPC] marker ever reaches a bubble, the DB or the voice."""
    if not text or not _ANY.search(text):
        return text
    return re.sub(r'[ \t]{2,}', ' ', _CARD.sub('', _STRAY.sub('', text))).strip()


def history_line(name: str | None, text: str) -> str:
    """How an NPC line rides in the GLM history window."""
    return f'[{NPC_PREFIX}{name or "Персонаж"}]: {text}'


# ── hand-off from chat_service.reply() to the delivery layer (read once) ──
_PENDING: dict[tuple, tuple[float, list]] = {}
_LOCK = threading.Lock()


def note(telegram_id, character_id: str, npcs: list[dict]) -> None:
    with _LOCK:
        if not npcs:   # a turn without side lines clears what an earlier turn left unread
            _PENDING.pop((str(telegram_id), character_id), None)
            return
        _PENDING[(str(telegram_id), character_id)] = (time.monotonic(), list(npcs))


def take(telegram_id, character_id: str) -> list[dict]:
    with _LOCK:
        got = _PENDING.pop((str(telegram_id), character_id), None)
        now = time.monotonic()
        for k in [k for k, (t, _) in _PENDING.items() if now - t > 600]:
            _PENDING.pop(k, None)
    return got[1] if got and time.monotonic() - got[0] < 600 else []

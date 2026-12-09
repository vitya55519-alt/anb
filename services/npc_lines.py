"""V3.101.0: side characters of the scene (дед Коля in the zombie world, a taxi driver, a barman) speak in the
same GLM answer as the heroine: [GIRL]…[/GIRL] and [NPC: Имя]…[/NPC]. One request, two bubbles; the NPC
bubble is plain text — no voice (her TTS never reads a man's line), no avatar, no photo buttons."""
from __future__ import annotations

import re
import threading
import time

# compact rule for the GLM prompt (≈130 tokens)
RULE = (
    'ФОРМАТ ОТВЕТА: свою реплику всегда пиши внутри [GIRL] … [/GIRL]. Если в сцене реально рядом третий человек '
    '(напарник в мире фантазии, таксист, бармен, друг за рулём) и его фраза усиливает момент, добавь его прямую '
    'речь отдельным блоком [NPC: Имя или роль] … [/NPC] до или после своей реплики. Наедине — только [GIRL]. '
    'NPC говорит от первого лица, 1–2 короткие живые фразы, без ремарок и кавычек; NPC не трогает тебя и не '
    'участвует в близости, если он сам такого прямо не задал. Чужую прямую речь не пересказывай и не цитируй '
    'в своей реплике («Коля бубнит: …») — её говорит сам персонаж в своём блоке [NPC].'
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

_TAG = re.compile(r'\[(GIRL|NPC)(?:\s*:\s*([^\]\n]{1,40}))?\]([\s\S]*?)(?:\[/\1\]|(?=\[(?:GIRL|NPC)\b)|\Z)', re.I)
_STRAY = re.compile(r'\[/?(?:GIRL|NPC)(?:\s*:[^\]\n]*)?\]', re.I)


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
    return t[:400]


def split(raw: str) -> tuple[str, list[dict]]:
    """(her text, [{'name', 'text', 'pos': 'before'|'after'}]). No tags at all → the whole answer is hers."""
    raw = raw or ''
    if not re.search(r'\[(?:GIRL|NPC)\b', raw, re.I):
        return raw, []
    girl, npcs, seen_girl = [], [], False
    for m in _TAG.finditer(raw):
        kind, name, body = m.group(1).upper(), (m.group(2) or '').strip(), m.group(3)
        if kind == 'GIRL':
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
        her = _STRAY.sub('', re.sub(r'\[NPC[^\]]*\][\s\S]*?(?:\[/NPC\]|\Z)', '', raw, flags=re.I)).strip()
    return her, npcs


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

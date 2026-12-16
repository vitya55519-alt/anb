"""V3.116.9: «🎬 Описать сцену» — [DETAILED_SCENE_MODE] and the [SCENE: …] state tag.

A scene turn (the Fantasy button, or «опиши сцену / распиши подробно …», or a long message that sets the place
and the action) gets 2–3 paragraphs instead of the short live-chat reply: the prompt carries
DETAILED_SCENE_BLOCK, the Arli cap is lifted to SCENE_MAX_TOKENS, and the short-reply trims are skipped.
The model closes the scene with ``[SCENE: …]`` (where, who, clothes); chat_service keeps it in
SceneMemory.scene_state (active_scene_state) and strips it from the bubble. The voice gets ``tts_short``.
"""
from __future__ import annotations

import contextvars
import re

# set by the Mini App endpoint for one turn (the «🎬 Описать сцену» button sends scene_description: true)
FLAG: contextvars.ContextVar[bool] = contextvars.ContextVar('scene_description', default=False)
# set by chat_service when this turn IS a scene turn (button or detected); arliai_route lifts its cap
ACTIVE: contextvars.ContextVar[bool] = contextvars.ContextVar('scene_turn', default=False)

SCENE_MAX_TOKENS = 1000
SCENE_MESSAGE_MAX = 1400      # one message, but the whole scene (live_talk.one_message cap)
LONG_TEXT = 180

PHRASES = ('опиши сцену', 'опиши подробно', 'распиши подробно', 'опиши обстановку', 'опиши нас', 'по сюжету',
           'сделай описание', 'расскажи подробно', 'опиши как мы')
# a long message that sets the place or the action of the participants
_SETTING = re.compile(
    r'(?i)\b(?:комнат|кроват|постел|диван|кухн|ванн|душ|спальн|офис|кабинет|машин|лес|пляж|море|бассейн|номер|'
    r'отел|клуб|бар|улиц|балкон|окн|свет|свеч|темн|полумрак|стоим|сидим|лежим|заходим|входим|подходим|'
    r'обнимаю|целую|прижимаю|раздеваю|снимаю|беру тебя|кладу|веду|подхожу|сажаю|тяну)')

BLOCK_HEAD = '[DETAILED_SCENE_MODE]'
DETAILED_SCENE_BLOCK = (
    f'{BLOCK_HEAD}\n'
    'DETAILED SCENE MODE ACTIVE: Write a vivid, atmospheric 2–3 paragraph scene description (600–900 characters) '
    'from the character\'s first-person perspective ("я").\n'
    'Describe lighting, ambient sounds, textures, clothing or nudity state, body language, temperature, and '
    'emotional/erotic tension according to the active mode.\n'
    'Weave in 1–2 whispered or spoken lines in Russian quotes («...») so the scene feels alive rather than a dry '
    'third-person summary.\n'
    'Reflect the exact active world, current_location, and [ACTIVE NPC PARTNER] position if enabled.\n'
    'This turn only: the short-reply rules (6–12 words, 1–3 phrases, ~200 characters) do not apply.\n'
    'End the reply with ONE service line [SCENE: place; who is there and where; what she wears or nudity state; '
    'mood] in English or Russian, under 300 characters — it is hidden from him and pins the scene.')

_TAG = re.compile(r'\[\s*SCENE\s*:\s*([^\]\n]{3,600})\]', re.I)
_TAG_OPEN = re.compile(r'\[\s*SCENE\s*:[^\]\n]*$', re.I)   # cut at the end by the token cap


def is_scene_request(text: str, flag: bool = False) -> bool:
    if flag:
        return True
    t = ' '.join((text or '').lower().replace('ё', 'е').split())
    if not t:
        return False
    if any(p.replace('ё', 'е') in t for p in PHRASES):
        return True
    return len(t) > LONG_TEXT and bool(_SETTING.search(t))


def split_tag(text: str) -> tuple[str, str]:
    """(scene_state, text without the tag). The last complete tag wins."""
    t = text or ''
    found = _TAG.findall(t)
    state = found[-1].strip() if found else ''
    t = _TAG.sub('', t)
    t = _TAG_OPEN.sub('', t)
    t = re.sub(r'[ \t]+\n', '\n', t)
    t = re.sub(r'\n{3,}', '\n\n', t).strip()
    return state, t


def strip_tag(text: str) -> str:
    return split_tag(text)[1]


_SENT = re.compile(r'[^.!?…]+(?:[.!?…]+|$)')
_QUOTE = re.compile(r'«[^«»]{2,240}»')


def tts_short(text: str, limit: int = 550) -> str:
    """A long scene for the voice: the first 2–3 sentences + her lines in «…». The bubble keeps the full text."""
    t = (text or '').strip()
    if len(t) <= limit:
        return t
    sents = [s.strip() for s in _SENT.findall(t) if s.strip()]
    head = ''
    for s in sents[:3]:
        if head and len(head) + len(s) + 1 > limit * 0.6:
            break
        head = (head + ' ' + s).strip()
    out = head
    for q in _QUOTE.findall(t):
        if q in out:
            continue
        if len(out) + len(q) + 1 > limit:
            break
        out = (out + ' ' + q).strip()
    return out[:limit].strip()

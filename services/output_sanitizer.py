"""V3.73.4: the single exit filter for her text. Service lines (КАДР:, СЦЕНА:) never reach
a chat bubble (Telegram or Mini App), the stored message or the voice (TTS)."""
from __future__ import annotations

import re

# a line that starts with the tag (any case, optional markdown/quote marks before it)
_LINE_TAG = re.compile(r'(?im)^[ \t>*_\-–—]*(?:КАДР|СЦЕНА)[ \t*_]*[:：=][^\n]*')
# the tag in the middle of a line: only the shouted form, so «любимая сцена: ты» survives
_MID_TAG = re.compile(r'(?<![\w])(?:КАДР|СЦЕНА)[ \t*_]*[:：=][^\n]*')
# V3.78.0: DeepSeek glues the frame line right after a full stop, in any case («…лампы. Кадр: где=спальня
# рядом=нет кто= сцена=…»); the key=value tail marks it as service text, so plain «кадр:» words survive
_MID_FRAME = re.compile(r'(?i)(?<![\w])кадр[ \t*_]*[:：=][ \t]*(?:где|рядом|кто|сцена)[ \t]*=[^\n]*')
_KV_TAIL = re.compile(r'(?i)(?<![\w])где[ \t]*=[^\n]*?(?:рядом|кто|сцена)[ \t]*=[^\n]*')


_PIPES = re.compile(r'[ \t]*\|+[ \t]*')


def strip_pipes(text: str) -> str:
    """V3.73.8: the bubble separators | and || never reach a bubble, the DB or the voice."""
    t = text or ''
    if '|' not in t:
        return t
    return re.sub(r'[ \t]{2,}', ' ', _PIPES.sub(' ', t)).strip()


_CJK = re.compile(r'[\u4e00-\u9fff\u3400-\u4dbf]+')
_DUP_NAME = re.compile(r'(?im)^([^\W\d_][\w -]{1,24}?)[ \t]*:[ \t]*\1[ \t]*:[ \t]*')


def strip_cjk(text: str) -> str:
    """V3.74.0: stray Chinese characters in a Russian reply are cut («перед ним跪?» -> «перед ним?»)."""
    t = text or ''
    if not _CJK.search(t):
        return t
    t = _CJK.sub('', t)
    t = re.sub(r'[ \t]{2,}', ' ', t)
    return re.sub(r'[ \t]+([?!.,;:])', r'\1', t).strip()


def strip_dup_name(text: str) -> str:
    """«Милана: Милана: Не торопись» -> «Милана: Не торопись» (a duo line that repeats its speaker)."""
    t = text or ''
    for _ in range(3):
        n = _DUP_NAME.sub(lambda m: m.group(1) + ': ', t)
        if n == t:
            break
        t = n
    return t


def strip_service_tags(text: str) -> str:
    t = strip_dup_name(strip_cjk(strip_pipes(text or '')))
    if not re.search(r'(?i)кадр|сцена|где\s*=', t):
        return t.strip()
    t = _MID_FRAME.sub('', t)
    t = _KV_TAIL.sub('', t)
    t = _LINE_TAG.sub('', t)
    t = _MID_TAG.sub('', t)
    t = re.sub(r'[ \t]+\n', '\n', t)
    t = re.sub(r'\n{3,}', '\n\n', t)
    return t.strip()


def is_blank(text: str) -> bool:
    """Nothing speakable left: only spaces and punctuation."""
    return not re.search(r'\w', text or '')


def sanitize_for_output(text: str) -> str:
    """Text for a bubble or the voice; '' means do not send, do not speak."""
    t = strip_service_tags(text)
    return '' if is_blank(t) else t


_EMOJI = re.compile('[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\u2300-\u23FF\uFE0F\u200D]')


_EMOJI_ONE = re.compile('[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\u2300-\u23FF](?:\uFE0F|\u200D[\U0001F000-\U0001FAFF\u2600-\u27BF])*')


def cap_emoji(text: str, keep: int = 2) -> str:
    """V3.113.0: the bubble keeps its first `keep` emojis (Qwen likes to sprinkle five); the voice strips all."""
    n = 0

    def _one(m):
        nonlocal n
        n += 1
        return m.group(0) if n <= keep else ''
    t = _EMOJI_ONE.sub(_one, text or '')
    return re.sub(r'[ \t]{2,}', ' ', t).strip() if n > keep else (text or '')


def strip_emoji(text: str) -> str:
    """V3.73.7: hot replies carry no emoji (they also read badly in TTS)."""
    t = _EMOJI.sub('', text or '')
    return re.sub(r'[ \t]{2,}', ' ', re.sub(r'[ \t]+\n', '\n', t)).strip()

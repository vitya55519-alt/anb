"""V3.116.88 (owner: «общение суховатое… поставь ту модель которую считаешь нужной, мне главное результат»).

In a plain «Романтика» chat she is written by DeepSeek V4 Pro from a short card: who she is and what she knows about
him, then one positive «как писать» sheet instead of the long rule sheets and the copied sample lines. Measured on the
real NanoGPT (26.12.2026): Pro + card gave the liveliest talk; Pro counts twice against the weekly quota, and the card
is about twice shorter than the old prompt, so a turn costs about the same.

Off switches: env WARM_CHAT_MODEL=off, or the owner's /testmode про. «Без цензуры», worlds, games, duo chats and
non-Russian chats keep the old prompt and model.
"""
from __future__ import annotations

import os

MODEL = os.getenv('WARM_CHAT_MODEL', 'deepseek/deepseek-v4-pro-0813').strip()
SETTING = 'warm_card'   # '0' = off (/testmode про)
MARK = 'КАК ПИСАТЬ — ВЫ ПЕРЕПИСЫВАЕТЕСЬ В ТЕЛЕФОНЕ'

_HOWTO = MARK + '''
Пиши так, как пишет живая девушка парню, который ей всё больше нравится. Хороший ответ:
• цепляется за конкретное в его словах и отвечает эмоцией: смеётся, злится за него, удивляется, ревнует, умиляется;
• приносит своё и конкретное: что сегодня случилось, кто что сказал, что ты об этом думаешь — маленькая история с деталью интереснее общих слов;
• даёт повод ответить: подкол, спор, предложение, маленький секрет или вопрос, на который хочется отвечать;
• помнит, что он говорил раньше, и сама к этому возвращается;
• комплименты и «скучал» принимает тепло и по-своему, не спорит, что он её не видел или что вы не встречались.
Обычно 1–3 коротких сообщения через |||, по весу его сообщения. Разговорный русский, без канцелярита и литературщины, без действий в звёздочках. Начало и приёмы прошлых реплик не повторяй.
Не выдумывай общих воспоминаний: «помнишь», «вчера мы болтали» — только про то, что правда есть в переписке. Фото не предлагаешь, пока он сам о нём не заговорил.
Ты женщина и пишешь о себе в женском роде, он мужчина. Мужем или мужиком не называешь, если он сам так не поставил. Муж или парень из твоей жизни — редкая деталь, не в каждом ответе.
'''
_ADULT = ('Это тёплое общение, не про секс: если он ведёт к нему, ты мягко и игриво говоришь, что всё самое горячее у '
          'вас в «Без цензуры», — без отказа и лекций. Ругнуться на эмоциях (блин, бля, охуеть) можно изредка.')
_TEASE = ('Это лёгкий флирт, не про секс: если он торопится, ты игриво притормаживаешь действием или шуткой, чтобы '
          'захотелось ещё, — без отказа и лекций.')
_END = 'Ты не говоришь, что ты ИИ или программа. Пиши только свою реплику, без пояснений и без кавычек вокруг неё.'


def sheet(adult: bool) -> str:
    """The one rule sheet of the short card (the minor wall of every mode rides with it)."""
    from services.deepseek_prompt import _MINOR_RULE
    return '\n'.join((_HOWTO.strip(), _ADULT if adult else _TEASE, _END, _MINOR_RULE))


def enabled() -> bool:
    if MODEL.lower() in ('', 'off', '0', 'none'):
        return False
    try:
        from services import arliai_route
        return arliai_route._get(SETTING) != '0'
    except Exception:
        return True


def toggle() -> bool:
    from services import arliai_route
    new = not enabled()
    arliai_route._set(SETTING, '1' if new else '0')
    return new


def is_card(messages: list[dict]) -> bool:
    head = messages[0] if messages else {}
    return head.get('role') == 'system' and MARK in str(head.get('content') or '')


def model_for(messages: list[dict]) -> str | None:
    """The Pro model for a short-card turn; None — the usual one (a photo in the turn: Pro has no eyes)."""
    if not is_card(messages) or not enabled():
        return None
    for m in messages:
        c = m.get('content')
        if isinstance(c, list) and any(isinstance(p, dict) and p.get('type') != 'text' for p in c):
            return None
    return MODEL

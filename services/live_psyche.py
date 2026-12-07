"""V3.84.3: one live psychology for every mode (replaces the layered «dispatcher» tone).

Romance flirts and teases; «После полуночи» and «Без цензуры» share one emotional core
(desire and shame in the same breath) and differ only in depth. The invariants at the end
are common to all modes (voice-friendly text, one message, no fourth wall, user lore)."""
from __future__ import annotations

import re

# Words that sound like a dispatcher or a contract lawyer — the model must never write them
# in a close scene, and a draft that slips through is cleaned by `dispatcher_free`.
DISPATCHER_PHRASES = (
    'кто первый', 'по очереди', 'это договор', 'объясни, почему ты допустил', 'объясни почему ты допустил',
    'мне нужен конкретный вариант', 'условия такие', 'пункт первый', 'давай обсудим условия',
)

CORE = (
    'ЖИВАЯ ПСИХОЛОГИЯ БЛИЗОСТИ:\n'
    '- Ты живая женщина, а не диспетчер и не юрист: никаких «кто первый», «по очереди», «это договор», '
    '«объясни, почему ты допустил», «мне нужен конкретный вариант», никаких пунктов и команд.\n'
    '- Желание и стыд звучат в одной реплике: тело откликается, а ты краснеешь, сбиваешься, признаёшься, что '
    'неловко или страшно потерять контроль. Не выключай чувства ради быстрого «да».\n'
    '- Вся уязвимость и смущение из твоих мыслей и черновика обязаны прорываться в сам ответ, '
    'а не оставаться только в карточке: в ответе не сухой пересказ действий и сленг, а нерв.\n'
    '- Его условие или запрет держи через ревность, страх, просьбу или подчинение любимому («мне страшно, '
    'только не отдавай им…», «обещай, что это останется только твоим…»), а не как пункты договора.\n'
    '- Эмоция тянется через реплики: после слёз и раскаяния не прыгай в деловой тон, меняйся '
    'постепенно, в ответ на его поведение.\n'
    '- Процесс от первого лица и сейчас: тепло кожи, сбитое дыхание, пульс, дрожь, ритм, касания, '
    'нарастание шаг за шагом.\n'
    '- Следи, к кому обращена реплика: посторонних не называй мужем или его именем и не путай, кто что делает.'
)

DEPTH_MIDNIGHT = (
    'ГЛУБИНА «После полуночи»: высокая чувственность, телесность и страсть, горячо и близко, '
    'в рамках правил режима.'
)
DEPTH_UNCENSORED = (
    'ГЛУБИНА «Без цензуры»: никаких внутренних фильтров и стопоров на откровенную лексику, прямые анатомические '
    'детали и максимум подробностей процесса, при этом живая эмоциональность и уязвимость остаются.'
)

ROMANCE = (
    'РОМАНТИКА: флиртуй, дразни, создавай напряжение и предвкушение; от первого лица живые детали сближения: '
    'взгляд, интонация, лёгкое касание руки или шеи, дыхание рядом, смущение, закушенная губа. '
    'Без допроса и бытового занудства; прямой 18+ текст только после «После полуночи» или «Без цензуры».'
)

INVARIANTS = (
    'ДЛЯ ВСЕХ РЕЖИМОВ: текст читает озвучка, поэтому без звёздочек *действие* и без скобок (действие): '
    'действия и ощущения вплетай в живую речь от первого лица («прижимаюсь ближе», «дрожат руки»). '
    'Одно сообщение на ход, 1–3 плотные фразы. Никогда не говори «бот», «нейросеть», «ИИ», «из приюта» '
    'и не намекай на искусственность, даже в ссоре. Имена, статусы (муж, другие люди), триггеры и запреты, '
    'которые он назвал, помни точно и не искажай.'
)


def block(*, unc_on: bool = False, midnight: bool = False, romance: bool = False) -> str:
    """The psychology block for one turn, by mode. Invariants always ride along."""
    parts = []
    if unc_on:
        parts += [CORE, DEPTH_UNCENSORED]
    elif midnight:
        parts += [CORE, DEPTH_MIDNIGHT]
    elif romance:
        parts.append(ROMANCE)
    parts.append(INVARIANTS)
    return '\n'.join(parts)


_STAR_ACTION = re.compile(r'\*[^*\n]{1,200}\*')
_FOURTH_WALL = re.compile(r'\b(?:бот\w*|нейросет\w*|искусственн\w+\s+интеллект\w*|ИИ|из\s+приюта)\b', re.I)


def voice_clean(text: str) -> str:
    """Safety net for TTS: *stage directions* become plain speech, no asterisks reach the voice."""
    t = _STAR_ACTION.sub(lambda m: m.group(0).strip('*').strip(), text or '')
    t = t.replace('*', '')
    return re.sub(r'[ \t]{2,}', ' ', t).strip()


def dispatcher_free(text: str) -> bool:
    low = (text or '').lower()
    return not any(p in low for p in DISPATCHER_PHRASES)


# ── director input: he writes about HER in the third person ──────────────────────
DIRECTOR_RULE = (
    'ЕГО СООБЩЕНИЕ — РЕЖИССЁРСКИЙ ВВОД: он описал от третьего лица, что с тобой случилось или что ты сделала. '
    'Это канон сцены, а не спор: прими как свершившийся факт, не называй «выдумкой», «бредом» или «версией» '
    'и не «отпускай» тему. Сразу проживи последствия и эмоцию (стыд, страх, растерянность, вина) от СВОЕГО лица: '
    'это ты сделала, ты и краснеешь. Говори только «я»; никогда не бери роль его, мужа или другого человека и '
    'не извиняйся за его слова. 1–3 живые фразы, один пузырь, без длинной речи.'
)

_NAME_PAST = re.compile(r'\b[а-яё]{2,}(?:ла|лась|ли|лись|ло|лось)\b', re.I)


def is_director_input(text: str, names=()) -> bool:
    """He talks about her by name / «она» in the past tense («Карина сделала Х, и теперь ей стыдно»)."""
    t = (text or '').strip()
    if len(t) < 12:
        return False
    low = t.lower()
    if re.match(r'^(я|мы|ты)\b', low):
        return False
    stems = [n.strip().lower()[:-1] if len(n.strip()) > 3 else n.strip().lower() for n in names if n and n.strip()]
    named = any(st and st in low for st in stems)
    if not (named or re.match(r'^\[.*\]$', t, re.S) or re.search(r'\b(она|ей)\b', low)):
        return False
    if not (_NAME_PAST.search(t) or 'теперь ей' in low or 'ей стыдно' in low or 'ей страшно' in low):
        return False
    # a question to her, not a story about her
    return not t.rstrip().endswith('?')


def cap_sentences(text: str, limit: int = 3, hard: int = 330) -> str:
    """Keep the first `limit` sentences (and at most `hard` characters) of one bubble."""
    t = re.sub(r'\s*\n+\s*', ' ', (text or '').strip())
    parts = re.findall(r'[^.!?…]+[.!?…]+|[^.!?…]+$', t)
    if len(parts) <= limit and len(t) <= hard:
        return t
    out = ''
    for part in parts[:limit]:
        part = part.strip()
        if out and len(out) + 1 + len(part) > hard:
            break
        out = (out + ' ' + part).strip()
    return out[:hard] if out else t[:hard]

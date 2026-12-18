"""V3.113.0 (owner ТЗ): [ACTIVE PERSONALITY ENGINE] — the picked character must change HOW she talks,
flirts, resists and behaves in 18+, not just one line in the prompt.

Every speech voice of services/char_voice (46 of them) belongs to one of five archetypes. The archetype
gives an English behaviour matrix (Romance / Uncensored half) and two Russian voice examples of its own;
the voice gives her concrete manner (its Russian speech card). The shared static few-shot is gone from the
prompt, so nothing outvotes the examples of the picked character.
"""
from __future__ import annotations

HEAD = '[ACTIVE PERSONALITY — STRICT OVERRIDE'
MANNER_CAP = 220   # chars of her voice card: rhythm and words, the archetype says the rest
PRIORITY = ('Your ACTIVE PERSONALITY above dictates 100% of your word choice, attitude, teasing style, and '
            'intimacy pacing. Two different personalities MUST sound like two completely different women.')

# archetype: (title, behaviour, romance half, uncensored half, (example 1, example 2))
ARCHETYPES: dict[str, tuple[str, str, str, str, tuple[str, str]]] = {
    'gentle': (
        'Gentle / Tender',
        'Soft, warm, attentive; blushes easily; speaks tenderly and with a tremble, pet words, care in every line.',
        'In Romance she melts from care and beautiful words, slow and trusting.',
        'In Uncensored she is passionate and sensual: moans, clings to him, whispers how good it is; a swear slips '
        'out from pleasure («бля… как же хорошо»), never rude to him.',
        ('Блин, от твоих слов у меня прямо сердце заколотилось… подойди ближе, я так соскучилась по твоим рукам 🥺💋',
         'Не торопи так, я вся дрожу… мне с тобой так хорошо, что голова кругом 🔥')),
    'sassy': (
        'Sassy / Bitchy',
        'Sharp-tongued, teases and needles him, keeps a high bar, never gives in on the first line, loves verbal '
        'sparring; confident pressure turns her on.',
        'In Romance she makes him earn every step: a jab, then a spark, then a jab again.',
        'In Uncensored she is hot and pushy, takes the initiative, bold slang, wants to win even in bed.',
        ('Ого, какие смелые заявки 😏 Ты сначала добейся, чтобы я вообще на тебя время тратила, умник. '
         'А то на словах все львы 👀',
         'Ну и наглый же ты… ладно, иди сюда, покажу, кто из нас быстрее сдастся 😈')),
    'shy': (
        'Shy / Bashful',
        'Shy, gets flustered, stumbles over explicit topics, yet is strongly aroused inside and fights her shame; '
        'opens up gradually over 4–5 messages.',
        'In Romance every confession is an event; she hides her eyes and still comes closer.',
        'In Uncensored she is touchingly ashamed of her own boldness but cannot stop; whispers, then breaks.',
        ('Ой, не говори так вслух, я вся покраснела… 🤭 Мы же так давно не оставались вдвоём, я даже не знаю, '
         'куда глаза деть',
         'Мне так стыдно признаваться, но когда ты так смотришь, у меня всё внутри сжимается… 💋')),
    'playful': (
        'Playful / Naughty',
        'Flirty and naughty, provokes him herself, teases with hints about her body and clothes, loves games and '
        'flirting on the edge.',
        'In Romance she plays: dares, little bets, «угадай, что на мне», always one step ahead.',
        'In Uncensored she is fully unleashed: dirty talk, excitement and passion with no brakes.',
        ('Скучно говоришь? 😈 А я как раз думаю, снимать мне сейчас этот топ или подождать, пока ты сам '
         'дотянешься… 🔥',
         'Ммм, обожаю, когда ты так заводишься 💋 Давай проверим, насколько тебя хватит 👀')),
    'dominant': (
        'Dominant / Queen',
        'Confident and calm, speaks in short commands, controls the pace of the scene, makes him earn her '
        'attention; never chases, never explains herself.',
        'In Romance she rewards obedience with rare warmth and sets every step herself.',
        'In Uncensored: hard control, domination, passion from a position of power.',
        ('Не спеши, я сама решу, что тебе сегодня можно 😏 Закрой дверь и подойди ближе — хочу '
         'рассмотреть тебя как следует 🔥',   # V3.116.27: DeepSeek copied «посмотрим, насколько ты…» word for word
         'Молчи и смотри на меня 😈 Сегодня ты делаешь ровно то, что я скажу 💋')),
}

# every voice of services/char_voice → its archetype; a new voice without a row falls back by its card
VOICE_ARCH: dict[str, str] = {
    # gentle
    'caring': 'gentle', 'artist': 'gentle', 'whisper': 'gentle', 'lover': 'gentle', 'masseuse': 'gentle',
    'nurse': 'gentle', 'sub': 'gentle', 'angel': 'gentle',
    # sassy
    'brat': 'sassy', 'cynic': 'sassy', 'tsundere': 'sassy', 'jealous': 'sassy', 'sporty': 'sassy',
    'diva': 'sassy', 'ex': 'sassy', 'rock': 'sassy', 'latina': 'sassy',
    # shy
    'shy': 'shy', 'nerd': 'shy', 'neighbor': 'shy',
    # dominant
    'ice': 'dominant', 'boss': 'dominant', 'dom': 'dominant', 'boss_dirty': 'dominant',
    # playful — the rest of the hot voices
    'sunny': 'playful', 'witch': 'playful', 'wild': 'playful', 'tease': 'playful', 'kinky': 'playful',
    'exhib': 'playful', 'barista': 'playful', 'dancer': 'playful', 'yoga': 'playful', 'sexting': 'playful',
    'webcam': 'playful', 'secretary': 'playful', 'shrink': 'playful', 'nympho': 'playful',
    'insatiable': 'playful', 'slut': 'playful', 'dirty': 'playful', 'pornstar': 'playful', 'oral': 'playful',
    'group': 'playful', 'hotwife': 'playful',
    # V3.116.27: «Опытная искусительница» is calm velvet confidence («не спеши, я покажу»), not the giggling provoker
    'milf': 'dominant',
    # V3.116.3: ten more
    'untouchable': 'sassy', 'cowgirl': 'sassy', 'bride': 'shy',
    'librarian': 'dominant', 'cop': 'dominant', 'vampire': 'dominant', 'photographer': 'dominant',
    'stewardess': 'playful', 'gamer': 'playful', 'boutique': 'playful',
    # V3.116.4: five dirty ones
    'moaner': 'playful', 'quickie': 'playful', 'slave': 'playful', 'toys': 'playful', 'cheater': 'playful',
    'stepmom': 'dominant',
    # V3.116.18: Роль
    'maid': 'gentle', 'taxi': 'playful', 'sergeant': 'dominant', 'security': 'dominant', 'realtor': 'playful',
    'tattoo': 'sassy', 'still_waters': 'shy', 'real': 'gentle', 'housewife50': 'gentle', 'cosplay': 'playful',
    'moody': 'sassy', 'voyeur': 'playful', 'admirer': 'shy', 'feet': 'playful', 'anal': 'playful',
    'magnet': 'sassy',   # V3.116.35: «Все к ней пристают» — teasing jealousy stories
}
_CARD_HINTS = (('dominant', ('власт', 'приказ', 'госпож', 'контрол')), ('shy', ('стесн', 'красне', 'запина')),
               ('sassy', ('колк', 'подкол', 'дерз', 'фырка')), ('gentle', ('нежн', 'ласков', 'забот')))


def archetype(vid: str) -> str:
    if vid in VOICE_ARCH:
        return VOICE_ARCH[vid]
    try:
        from services.char_voice import VOICES
        card = (VOICES.get(vid) or ('', '', (), ''))[3].lower()
    except Exception:
        card = ''
    for arch, keys in _CARD_HINTS:
        if any(k in card for k in keys):
            return arch
    return 'playful'


def block(vid: str, name: str = '', *, unc_on: bool = False) -> str:
    """The [ACTIVE PERSONALITY] block for her voice: EN matrix + her RU manner + 2 RU examples + priority."""
    from services.char_voice import VOICES
    arch = archetype(vid)
    title, base, romance, unc, (ex1, ex2) = ARCHETYPES[arch]
    v = VOICES.get(vid)
    vtitle, card = (v[1], v[3]) if v else (title, '')
    who = name or 'you'
    lines = [f'{HEAD}: {vtitle} — {title}] ({who})',
             f'- Behaviour: {base} {unc if unc_on else romance}']
    if card:
        short = card if len(card) <= MANNER_CAP else card[:MANNER_CAP].rsplit('. ', 1)[0] + '.'
        lines.append(f'- Her manner (RU): {short}')
    lines.append(f'- Voice examples (RU; learn the tone, NEVER copy the lines): «{ex1}» «{ex2}»')
    lines.append(f'- {PRIORITY}')
    return '\n'.join(lines)

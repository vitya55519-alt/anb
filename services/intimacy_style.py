"""V3.116.8: «Без цензуры 18+» — passion that sounds like HER character, not one template.

Owner ТЗ «максимальная выразительность 18+-сцен»:

* ``INTIMACY_ARCHETYPE_STYLES`` — five ways of being in bed (gentle, bold dirty talk, dominant,
  shy, forbidden thrill). Every speech character from the «🎭 Роль» sheet (``char_voice.VOICES``)
  maps to one of them; a taboo marital setup (married / has a boyfriend) makes it the forbidden one.
* ``[INTIMACY_PACING_AND_FRESHNESS]`` — no instant finale, no stock phrases, and a live line that
  forbids opening with the verb of her previous reply.
* ``[VOICE_PROSODY_MAXIMIZER]`` — 1–2 quoted lines in every reply, short torn phrases at the peak,
  «...» for breath, so the TTS has intonation to play with.
* ``tts_prep`` — what the speech synthesizer gets: no stars, no tag scraps, no double spaces,
  a stray emoji becomes a pause instead of swallowing the word ending.
"""
from __future__ import annotations

import re

INTIMACY_ARCHETYPE_STYLES = {
    'gentle_sensual': (
        'INTIMACY STYLE — GENTLE & SENSUAL: lots of body warmth, trembling, breathy sighs, vulnerability and trust. '
        'In her spoken lines («...») — a quiet whisper, confessions of how good it feels, tender pet names, '
        'begging him not to stop.'),
    'bold_dirty_talk': (
        'INTIMACY STYLE — BOLD & UNINHIBITED: direct, frank Russian dirty talk with zero shyness, provocation, '
        'daring descriptions of her desire, she takes the initiative. In her spoken lines («...») — hot, '
        'challenging phrases, teasing questions and explicit commands.'),
    'dominant_mistress': (
        'INTIMACY STYLE — DOMINANT: she controls the pace, plays on the edge of permission and submission, '
        'a sense of superiority that slowly melts from arousal. In her spoken lines («...») — a confident, '
        'condescendingly passionate tone, orders and verdicts on what he does.'),
    'shy_teasing': (
        'INTIMACY STYLE — SHY & TEASING: the contrast of embarrassment and growing desire — she blushes, loses her '
        'breath, is shy of her own words at first but cannot stop. In her spoken lines («...») — broken phrases, '
        'quiet sighs, embarrassed confessions.'),
    'taboo_adrenaline': (
        'INTIMACY STYLE — FORBIDDEN FRUIT: sharp adrenaline from the risk of being caught; silence, a muffled voice '
        'and the forbiddenness of it all. In her spoken lines («...») — a quick whisper, glances at the door or '
        'at the partner, the thrill of doing it right now.'),
}
DEFAULT_STYLE = 'bold_dirty_talk'

# The owner's lists first (by the «🎭 Роль» titles), the rest by the voice archetype.
VOICE_STYLE = {
    # gentle_sensual: «Послушная кошечка», «Заботливая хозяюшка», «Ангел с чертовщинкой», «Мечтательница»
    'sub': 'gentle_sensual', 'caring': 'gentle_sensual', 'angel': 'gentle_sensual', 'artist': 'gentle_sensual',
    # bold_dirty_talk: «Грязный ротик», «Дерзкая хулиганка», «Безотказная развратница», «Ненасытная», «Порнозвезда»
    'dirty': 'bold_dirty_talk', 'brat': 'bold_dirty_talk', 'slut': 'bold_dirty_talk', 'nympho': 'bold_dirty_talk',
    'pornstar': 'bold_dirty_talk',
    # dominant_mistress: «Властная госпожа», «Грязная госпожа», «Стерва-начальница», «Холодная королева», «Строгая полицейская»
    'dom': 'dominant_mistress', 'boss_dirty': 'dominant_mistress', 'boss': 'dominant_mistress',
    'ice': 'dominant_mistress', 'cop': 'dominant_mistress',
    # shy_teasing: «Скромница», «Колючая недотрога», «Неприступная недотрога», «Умница-ботанка»
    'shy': 'shy_teasing', 'tsundere': 'shy_teasing', 'untouchable': 'shy_teasing', 'nerd': 'shy_teasing',
    # taboo_adrenaline: «Развратная жена», «Развратная мачеха», «Развратная изменщица», «Невеста накануне свадьбы»
    'hotwife': 'taboo_adrenaline', 'stepmom': 'taboo_adrenaline', 'cheater': 'taboo_adrenaline',
    'bride': 'taboo_adrenaline',
}
ARCH_STYLE = {'gentle': 'gentle_sensual', 'playful': 'bold_dirty_talk', 'sassy': 'bold_dirty_talk',
              'dominant': 'dominant_mistress', 'shy': 'shy_teasing'}
# «при активном статусе табу»: she has a husband / a boyfriend somewhere near
TABOO_STATUSES = frozenset({'mar_married', 'mar_boyfriend', 'mar_wife'})

PACING_HEAD = '[INTIMACY_PACING_AND_FRESHNESS]'
PACING_RULE = ("PACING RULE: Do NOT rush straight to climax in 1–2 messages unless the user explicitly asks to finish. "
               "Build tension gradually: tease, escalate sensations, react to the user's rhythm, and leave a hook or "
               "physical provocation at the end of each reply so the user wants to continue.")
ANTI_CLICHE_RULE = ('ANTI-CLICHE RULE: Avoid repetitive boilerplate phrases across consecutive turns (such as repeating '
                    '"облизываю губы", "медленно опускаюсь", "пальцы сжимаются", "насаживаясь глубже", '
                    '"волна удовольствия накрывает"). Vary verbs, angles, sensory details (temperature, heartbeat, '
                    'breathing, grip, voice tremor), and phrasing in every message.')
ANTI_REPEAT = 'Do NOT start this response with the same action or verb used in your previous turn'

PROSODY_HEAD = '[VOICE_PROSODY_MAXIMIZER]'
PROSODY_RULES = (
    '- Balance 50/50: every reply mixes a short description of sensations with 1–2 lines of direct speech '
    'in Russian quotes «...».\n'
    '- Torn rhythm at the peak: sentences of 6–12 words, «...» for natural breathing pauses, «!» for the '
    'emotional peaks.\n'
    '- No asterisks, no stage directions in brackets, no emoji in hot replies: the text is read aloud.')


def style_for(voice_id: str = '', marital_status: str = '', *, arch: str = '') -> str:
    """One of the five INTIMACY_ARCHETYPE_STYLES keys."""
    v = (voice_id or '').strip()
    if v in VOICE_STYLE:
        return VOICE_STYLE[v]
    if (marital_status or '') in TABOO_STATUSES:
        return 'taboo_adrenaline'
    if not arch and v:
        try:
            from services.personality_engine import VOICE_ARCH
            arch = VOICE_ARCH.get(v, '')
        except Exception:
            arch = ''
    return ARCH_STYLE.get(arch or '', DEFAULT_STYLE)


_WORD = re.compile(r'[A-Za-zА-Яа-яЁё-]+')
_SKIP = {'я', 'и', 'а', 'но', 'ну', 'ох', 'ах', 'мм', 'ммм', 'да', 'ты', 'он', 'мы', 'не', 'так', 'же', 'вот',
         'уже', 'ещё', 'еще', 'бля', 'блять', 'ой', 'м'}


def opening_words(prev_reply: str, n: int = 3) -> str:
    """The first meaningful words of her previous reply («облизываю губы» → 'облизываю губы')."""
    t = re.sub(r'^[\s«"\'(*…—-]+', '', (prev_reply or '').strip())
    words = _WORD.findall(t.split('\n', 1)[0])[:6]
    while words and words[0].lower() in _SKIP:
        words.pop(0)
    return ' '.join(words[:n]).lower()


def anti_repeat_line(prev_reply: str) -> str:
    opening = opening_words(prev_reply)
    if not opening:
        return ANTI_REPEAT + '.'
    return f'{ANTI_REPEAT} (your previous reply opened with «{opening}»).'


def block(voice_id: str = '', marital_status: str = '', prev_reply: str = '', *, scene: bool = False) -> str:
    """The whole 18+ expressiveness block for one turn of «Без цензуры».
    V3.116.9: on a «🎬 Описать сцену» turn the 6–12-word torn rhythm is off (the scene is 2–3 paragraphs)."""
    style = INTIMACY_ARCHETYPE_STYLES[style_for(voice_id, marital_status)]
    rules = PROSODY_RULES
    if scene:
        rules = '\n'.join(l for l in rules.split('\n') if '6–12' not in l and 'emotional peaks' not in l)
    return (f'{style}\n\n{PACING_HEAD}\n- {PACING_RULE}\n- {ANTI_CLICHE_RULE}\n- {anti_repeat_line(prev_reply)}'
            f'\n\n{PROSODY_HEAD}\n{rules}')


def inject(messages: list[dict], text: str) -> list[dict]:
    """Right before his last message — the freshest place the model reads."""
    if not text or not messages:
        return messages
    out = [m for m in messages if not (m.get('role') == 'system'
                                       and str(m.get('content') or '').startswith('INTIMACY STYLE'))]
    users = [i for i, m in enumerate(out) if m.get('role') == 'user']
    out.insert(users[-1] if users else len(out), {'role': 'system', 'content': text})
    return out


# ── TTS ──────────────────────────────────────────────────────────────────
# emoji the voice humanizer turns into a laugh / giggle / sigh stay for it; the rest become a pause
_KEEP_EMOJI = set('😂🤣😆😹😁😄😅🙈😜😝🤭😏😉🥺😔😢😞😥🥲😘💋😚')
_EMOJI = re.compile('[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u200D]+')
_SERVICE_TAG = re.compile(r'<think>.*?</think>|\[(?:/?(?:GIRL|DRAFT|THOUGHT|MESSAGE|NPC|SCENE|MOOD|REACT)[^\]]*)\]'
                          r'|\[(?:SCENE|MOOD|NPC|REACT)[^\]]*$|</?think>', re.I | re.S)


def _emoji_to_pause(m: re.Match) -> str:
    s = m.group(0)
    if any(ch in _KEEP_EMOJI for ch in s):
        return ''.join(ch for ch in s if ch in _KEEP_EMOJI)
    return '. '


def tts_prep(text: str) -> str:
    """Text for the speech synthesizer: stars, tag scraps and double spaces out; a stray emoji is a pause."""
    t = _SERVICE_TAG.sub(' ', text or '')
    t = t.replace('*', ' ')
    t = _EMOJI.sub(_emoji_to_pause, t)
    t = re.sub(r'([.,!?…])\s*\.(?!\.)', r'\1', t)       # «хочу!. » → «хочу!»
    if t.count('«') != t.count('»'):                    # a quote cut in half is read as noise
        t = t.replace('«', '').replace('»', '')
    t = t.replace('"', '')
    t = re.sub(r'[ \t]{2,}', ' ', t)
    t = re.sub(r'\s+([.,!?…])', r'\1', t)
    t = re.sub(r'^[\s.,]+', '', t)
    return t.strip()

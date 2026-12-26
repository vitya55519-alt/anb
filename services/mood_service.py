"""V3.72.8: live emotions. One mood score (-10..+10) per (user, heroine).

The model reports a hidden tag [MOOD:state|delta] at the very start of its
answer; the backend strips it before anything is shown, saved or voiced, moves
the score ($0, no extra call) and remembers the tier change for the UI.
No tag means the mood does not move. Safety rules are untouched by mood.
"""
from __future__ import annotations

import json
import logging
import re
import zlib
from datetime import datetime


def _utcnow():
    return datetime.utcnow()


from sqlalchemy import select

from models.app_models import Message, UserCharacterMood
from services.db import SessionLocal

_log = logging.getLogger(__name__)

import contextvars
PHOTO_MOOD: contextvars.ContextVar = contextvars.ContextVar('photo_mood', default=None)
STATES = ('angry', 'offended', 'calm', 'happy', 'aroused')
MIN_SCORE, MAX_SCORE = -10, 10
HISTORY_KEEP = 5
INERTIA_MSGS = 4          # quiet messages (delta 0) before the mood drifts one step to calm
MAX_STEP = 5              # one message never moves the score by more than this

_TAG = re.compile(r'\[\s*MOOD\s*:\s*([a-zA-Z]+)\s*\|\s*([+\-−]?\s*\d+)\s*\]', re.I)
_TAG_PARTIAL = re.compile(r'\[\s*MOOD\b[^\]\n]*$', re.I)

# V3.116.87: her reaction to his line — an optional second hidden tag, shown as an emoji on his bubble
REACTIONS = ('❤️', '😂', '🥰', '🔥', '😮', '🥺', '🙄', '😢')
REACT_GAP = 1   # never on two of his lines in a row, so it stays an event
_REACT = re.compile(r'\[\s*REACT\b\s*:?\s*([^\]\n]{0,24})\]', re.I)
_REACT_PARTIAL = re.compile(r'\[\s*REACT\b[^\]\n]*$', re.I)
REACT_ASK = (' Если его сообщение правда тебя задело (смешная шутка, комплимент, признание, важная новость, '
             'грубость), сразу следом можно поставить скрытый тег [REACT:эмодзи] — значок-реакцию на его сообщение, '
             'один из ❤️ 😂 🥰 🔥 😮 🥺 🙄 😢. На обычные реплики этот тег не ставь.')
_PENDING_REACT: dict[tuple[int, str], str] = {}

ARCHETYPES = ('gentle', 'sassy', 'passionate', 'playful')
# Four archetypes for every heroine: stable by id, playful is the default.
_ARCH_OVERRIDE: dict[str, str] = {}


def archetype_for(character_id: str) -> str:
    cid = (character_id or '').strip().lower()
    if cid in _ARCH_OVERRIDE:
        return _ARCH_OVERRIDE[cid]
    if not cid or cid.startswith(('custom', 'c_')):
        return 'playful'
    return ARCHETYPES[zlib.crc32(cid.encode()) % 4]


ARCH_LINES = {
    'gentle': 'Твой типаж: нежная. Грубость ранит тебя, ты быстро уходишь в обиду, тихая и короткая. '
              'Тает от комплиментов, кофе и цветов.',
    'sassy': 'Твой типаж: дерзкая. На грубость отвечаешь колкостью и быстрее злишься. '
             'Уважаешь уверенность и достойное примирение.',
    'passionate': 'Твой типаж: страстная. Смелый ролевой грязный разговор в режиме «Без цензуры» тебя не пугает, '
                  'ты быстрее заводишься. Ненавидишь скуку и тупую грубость.',
    'playful': 'Твой типаж: игривая. Первые уколы переводишь в шутку; при повторной грубости демонстративно дуешься. '
               'Легко возвращаешься к смеху и играм.',
}

THAW = (' Не зацикливайся: после искреннего извинения, подарка или примирения сразу оттай.')
STATE_LINES = {
    'angry': 'Ты зла: резко, холодно, прямо скажи, что не понравилось; флирт и интим жёстко отшивай, '
             'пока не помиритесь.' + THAW,
    'offended': 'Ты обижена: короткие сухие фразы («ладно», «понятно»), без встречных вопросов, флирт '
                'игнорируй, жди извинений.' + THAW,
    'calm': 'Ты спокойна: обычный характер без перекосов, ровное общение по контексту.',
    'happy': 'Ты рада ему: тепло, живо, развёрнуто, шути и сама задавай встречные вопросы.',
    'aroused': 'Ты заведена: смелый, дразнящий тон, сама уводишь на горячее, намекай на фото, фантазию, '
               'кружочек, видео или игру на раздевание.',
}


def state_for(score: int) -> str:
    s = int(score)
    if s <= -6:
        return 'angry'
    if s <= -2:
        return 'offended'
    if s <= 2:
        return 'calm'
    if s <= 6:
        return 'happy'
    return 'aroused'


EMOJI = {'angry': '😡', 'offended': '😒', 'calm': '😌', 'happy': '😊', 'aroused': '🔥'}
LABEL = {'angry': 'злится', 'offended': 'обиделась', 'calm': 'спокойна', 'happy': 'рада тебе', 'aroused': 'заведена'}
LABEL_EN = {'angry': 'angry', 'offended': 'offended', 'calm': 'calm', 'happy': 'happy to see you', 'aroused': 'turned on'}
NOTICE_EN = {'happy': '✨ Her mood got better · she likes it', 'aroused': '🔥 She is turned on',
             'offended': '💔 Your words hurt her', 'angry': '⚡ She got angry', 'calm': ''}
_BETTER = ('✨ Настроение улучшилось · ей приятно', '✨ Her mood got better · she likes it')


def _tr(ru: str, en: str) -> str:
    # V3.116.70: the app's language (es/it/fr/zh/ja/bn read the English line through the dictionary)
    try:
        from services import content_i18n
        return content_i18n.tr(ru, en)
    except Exception:
        return ru


NOTICE = {
    'happy': '✨ Настроение улучшилось · ей приятно',
    'aroused': '🔥 Она завелась',
    'offended': '💔 Она обиделась на твои слова',
    'angry': '⚡ Она разозлилась',
    'calm': '',
}

# V3.73.1: expression, gaze, pose and light only. Never a word about clothes:
# the wardrobe belongs to the request or the game round.
EXPRESSION = {
    'angry': 'furrowed brows, stern annoyed glare at camera, pursed lips, tense closed posture, '
             'sharp contrast lighting',
    'offended': 'pouting lips, looking slightly away from camera, closed posture with crossed arms, '
                'cool muted lighting',
    'calm': 'calm natural expression, slight relaxed half-smile, casual everyday posture',
    'happy': 'warm genuine smile, playful sparkling eyes, open relaxed posture, soft natural lighting',
    'aroused': 'dewy glowing skin, parted lips, seductive gaze directly at camera, leaning closer, '
               'warm dim atmospheric lighting',
}
MOOD_PHOTO_BLOCK = EXPRESSION
INTIMACY_BLOCKED = ('offended', 'angry')
INTIMACY_REFUSAL = ('Нет, я сейчас обижена, ни горячих фото, ни близости. Помирись со мной: '
                    '💐 Помириться · 50 🍑')


def blocks_intimacy(state: str | None) -> bool:
    return (state or '') in INTIMACY_BLOCKED


def intimacy_blocked(telegram_id: int, character_id: str) -> bool:
    """True while she is offended or angry (admins test freely, never blocked)."""
    try:
        from config import ADMIN_TELEGRAM_IDS
        if int(telegram_id) in ADMIN_TELEGRAM_IDS:
            return False
        from services.db import SessionLocal as _S
        from models.app_models import User
        with _S() as s:
            uid = s.scalar(select(User.id).where(User.telegram_id == str(telegram_id)))
        return bool(uid) and blocks_intimacy(get(uid, character_id)['state'])
    except Exception:
        return False


def expression_for(state: str | None) -> str:
    return EXPRESSION.get(state or '', '')


AROUSED_RAW = 'Ты заведена: смелый, дразнящий тон, сама ведёшь сцену на следующий шаг прямо в переписке.'


# «Романтика и Поддержка» (V3.116.86): turned on there is tenderness, never sex
AROUSED_WARM = ('Ты особенно нежная и игривая: соскучилась, тянешься к нему, хочется прижаться и подурачиться. '
                'Про секс не заводи.')


def prompt_block(character_id: str, state: str, *, roleplay_ok: bool, uncensored: bool = False,
                 warm: bool = False) -> str:
    if uncensored:
        # V3.73.7: no media upsell, no consent talk — the RAW layer owns hot scenes.
        rp = 'Грязные слова в сцене — часть игры, не обижайся и не ломай сцену (дельта 0 или плюс). '
        line = AROUSED_RAW if state == 'aroused' else STATE_LINES.get(state or '', STATE_LINES['calm'])
        return ('ЭМОЦИИ. ' + ARCH_LINES[archetype_for(character_id)] + ' ' + line + ' ' + rp
                + 'В самом начале ответа, до всего остального, поставь скрытый тег [MOOD:состояние|дельта], '
                'состояние одно из angry, offended, calm, happy, aroused; дельта целое число: комплимент или тепло +1..+2, '
                'сухость 0, прямое оскорбление вне сцены -4. Тег не объясняй и не упоминай.' + REACT_ASK)
    rp = ('Если в последних 3-5 репликах вы оба в откровенной ролевой сцене по взаимному согласию, '
          'грязные слова — часть игры, не обижайся и не ломай сцену (дельта 0 или плюс). ') if roleplay_ok else (
          'В обычном разговоре любая грубость и оскорбления («шалава», «шлюха» и т.п.) снижают настроение. ')
    line = AROUSED_WARM if warm and state == 'aroused' else STATE_LINES.get(state or '', STATE_LINES['calm'])
    return (
        'ЭМОЦИИ. ' + ARCH_LINES[archetype_for(character_id)] + ' ' + line + ' '
        + rp +
        'В самом начале ответа, до всего остального, поставь скрытый тег [MOOD:состояние|дельта], '
        'состояние одно из angry, offended, calm, happy, aroused; дельта целое число: комплимент или тепло +1..+2, '
        'сухость 0, мелкая грубость -2, прямое оскорбление её самой -4..-5. Мат и злость про третьих лиц (друг, начальник, работа) — не обида: 0 или +1, '
        'встань на его сторону. Сбитые слова диктовки читай по смыслу. Тег не объясняй и не упоминай.' + REACT_ASK
    )


def strip_tag(text: str) -> str:
    """Remove every [MOOD:..] and [REACT:..] tag (and a cut-off one) from a model answer."""
    t = _TAG.sub('', text or '')
    t = _REACT.sub('', t)
    t = _TAG_PARTIAL.sub('', t)
    t = _REACT_PARTIAL.sub('', t)
    return t.strip() if t != (text or '') else t


def parse_reaction(text: str) -> str | None:
    """The emoji of the first [REACT:..] tag — only one from the list above."""
    m = _REACT.search(text or '')
    if not m:
        return None
    got = m.group(1).replace('\ufe0f', '')
    return next((e for e in REACTIONS if e.replace('\ufe0f', '') in got), None)


def forget_reaction(uid: int, cid: str) -> None:
    _PENDING_REACT.pop((uid, cid), None)


def set_reaction(uid: int, cid: str, message_id: int | None, raw_text: str) -> str | None:
    """Keep her reaction on his line. Fail-silent, like the mood itself."""
    try:
        emoji = parse_reaction(raw_text)
        if not emoji or not message_id:
            return None
        with SessionLocal() as s:
            row = s.get(Message, message_id)
            if not row or row.user_id != uid or row.role != 'user':
                return None
            earlier = s.scalars(select(Message.reaction).where(
                Message.user_id == uid, Message.character_id == cid, Message.role == 'user',
                Message.id < message_id).order_by(Message.id.desc()).limit(REACT_GAP)).all()
            if any(earlier):
                return None
            row.reaction = emoji
            s.commit()
        _PENDING_REACT[(uid, cid)] = emoji
        return emoji
    except Exception:
        _log.exception('reaction failed')
        return None


def pop_reaction(uid: int, cid: str) -> str | None:
    """The reaction this turn produced, for the app (read once)."""
    return _PENDING_REACT.pop((uid, cid), None)


def parse_tag(text: str):
    """(state, delta) from the first tag, or None."""
    m = _TAG.search(text or '')
    if not m:
        return None
    st = m.group(1).lower()
    try:
        d = int(m.group(2).replace('−', '-').replace(' ', ''))
    except ValueError:
        return None
    if st not in STATES:
        st = 'calm'
    return st, max(-MAX_STEP, min(MAX_STEP, d))


def _row(s, uid: int, cid: str):
    r = s.scalar(select(UserCharacterMood).where(
        UserCharacterMood.user_id == uid, UserCharacterMood.character_id == cid))
    if r is None:
        r = UserCharacterMood(user_id=uid, character_id=cid, mood_score=0, mood_state='calm', history_json='[]')
        s.add(r)
        s.flush()
    return r


def get(uid: int, cid: str) -> dict:
    with SessionLocal() as s:
        r = s.scalar(select(UserCharacterMood).where(
            UserCharacterMood.user_id == uid, UserCharacterMood.character_id == cid))
        score = r.mood_score if r else 0
        return {'score': score, 'state': state_for(score), 'archetype': archetype_for(cid),
                'emoji': EMOJI[state_for(score)],
                'label': _tr(LABEL[state_for(score)], LABEL_EN[state_for(score)])}


def _scaled(delta: int, archetype: str, state_hint: str | None, passion: bool) -> int:
    d = delta
    if d < 0:
        if archetype == 'gentle':
            d = int(round(d * 1.5))
        elif archetype == 'sassy':
            d = int(round(d * 1.25))
        elif archetype == 'playful':
            d = d  # jokes off the first jab: handled by quiet counter, no extra penalty
    elif d > 0 and archetype == 'passionate' and (passion or state_hint == 'aroused'):
        d = int(round(d * 1.3))
    return max(-MAX_STEP - 2, min(MAX_STEP + 2, d))


def set_score(uid: int, cid: str, score: int, *, source: str = 'set') -> tuple[str, str, int]:
    """Hard set (gifts, admin). Returns (old_state, new_state, score)."""
    score = max(MIN_SCORE, min(MAX_SCORE, int(score)))
    with SessionLocal() as s:
        r = _row(s, uid, cid)
        old = state_for(r.mood_score)
        r.mood_score = score
        r.mood_state = state_for(score)
        r.quiet_msgs = 0
        hist = _hist(r)
        hist.append({'d': score - 0, 's': source})
        r.history_json = json.dumps(hist[-HISTORY_KEEP:])
        new = r.mood_state
        if new != old:
            r.pending_change = f'{old}>{new}'
        s.commit()
    if new != old:
        _event_changed(uid, cid, old, new, score)
    return old, new, score


def _hist(r) -> list:
    try:
        h = json.loads(r.history_json or '[]')
        return h if isinstance(h, list) else []
    except Exception:
        return []


def shift(uid: int, cid: str, delta: int, *, floor: int | None = None, source: str = 'msg',
          passion: bool = False, state_hint: str | None = None, raw: bool = False) -> tuple[str, str, int]:
    """Move the score. Messages go through the archetype; gifts pass raw=True."""
    arch = archetype_for(cid)
    d = int(delta) if raw else _scaled(int(delta), arch, state_hint, passion)
    with SessionLocal() as s:
        r = _row(s, uid, cid)
        old = state_for(r.mood_score)
        score = r.mood_score
        if d == 0:
            r.quiet_msgs = (r.quiet_msgs or 0) + 1
            if r.quiet_msgs >= INERTIA_MSGS and score != 0:
                score += -1 if score > 0 else 1   # inertia: drifts back to calm slowly
                r.quiet_msgs = 0
        else:
            r.quiet_msgs = 0
            score += d
        if floor is not None and d > 0:
            score = max(score, floor)
        score = max(MIN_SCORE, min(MAX_SCORE, score))
        r.mood_score = score
        r.mood_state = state_for(score)
        hist = _hist(r)
        hist.append({'d': d, 's': source})
        r.history_json = json.dumps(hist[-HISTORY_KEEP:])
        new = r.mood_state
        if new != old:
            r.pending_change = f'{old}>{new}'
        r.updated_at = _utcnow()
        s.commit()
    if new != old:
        _event_changed(uid, cid, old, new, score)
    return old, new, score


_THIRD = re.compile(r'\b(?:он|она|они|оно|друг|подруг\w*|начальник\w*|босс\w*|коллег\w*|сосед\w*|препод\w*|клиент\w*|'
                    r'работ\w*|ситуаци\w*|муж|парень|бывш\w*|мам\w*|брат\w*|сестр\w*|тип|мужик\w*|баба|тёлк\w*)\b', re.I)
_RUDE = r'(?:\w*(?:хуй|хуё|хуя|еб[аеёуи]|ёб|пизд|бля|сука|сучк|мудак|мудил|долбо|дебил|идиот|туп[аоы]\w*|дур[аеы]\w*|шлюх|шалав|тварь|козёл|козел|урод\w*|убог\w*|овц[аы]|корова))'
# an insult aimed at HER: «ты/тебя/тебе … <rude>» or «<rude> … ты», a bare name-calling or a shut-up order
_AT_HER = re.compile(r'\b(?:ты|тебя|тебе|тобой|твоя|твой|твою|твои|вы|вас)\b\W+(?:\w+\W+){0,3}' + _RUDE + r'|' + _RUDE +
                     r'\W+(?:\w+\W+){0,2}\b(?:ты|тебя|тебе)\b|\b(?:заткнись|отвали|отъебись|съебись|пошла\s+(?:ты\s+)?на|иди\s+на\s+(?:хуй|хер))|'
                     r'\b(?:шлюх\w*|шалав\w*|сучк\w*|дура\b|дурочка|тупая|тупица)\b', re.I)


def about_third_party(user_text: str) -> bool:
    """V3.83.0: his rant is about someone else («друг заебал, он баран»), not at her."""
    t = (user_text or '').strip()
    return bool(t and _THIRD.search(t) and not _AT_HER.search(t))


def clear_offense(uid: int, cid: str, *, source: str = 'gift') -> bool:
    """V3.83.0: a bought gift / «Помириться» ends the offence: offended or angry → calm-warm (+1)."""
    try:
        if get(uid, cid)['state'] in ('offended', 'angry'):
            set_score(uid, cid, 1, source=f'{source}:clear')
            return True
    except Exception:
        _log.exception('clear offense failed')
    return False


def apply_from_raw(uid: int, cid: str, raw_text: str, *, passion: bool = False, roleplay_ok: bool = False,
                   uncensored: bool = False, block_positive: bool = False, user_text: str = '') -> None:
    """Called once per answered turn with the RAW model text. Fail-silent."""
    try:
        got = parse_tag(raw_text)
        if not got:
            return
        st, d = got
        if roleplay_ok and d >= -2 and d < 0:
            d = 0   # dirty talk inside a mutual explicit scene never breaks it
        # V3.73.4: in «Без цензуры» or while she is aroused, rough or dominant dirty talk
        # never lowers the mood (no offended/angry, no 💔 plate); only warming passes.
        if d < 0 and (uncensored or get(uid, cid)['state'] == 'aroused'):
            d = 0
            if st in ('offended', 'angry'):
                st = None
        if block_positive and d > 0:
            d = 0      # V3.82.0: a blunt 18+ ask at level 1-2 in «Романтика» never warms her
            if st in ('happy', 'aroused'):
                st = None
        if d < 0 and user_text and about_third_party(user_text):
            d = 0      # V3.83.0: swearing about a friend / the boss is not an offence to her
            if st in ('offended', 'angry'):
                st = None
        shift(uid, cid, d, passion=passion, state_hint=st)
    except Exception:
        _log.exception('mood apply failed')


def pop_change(uid: int, cid: str) -> dict | None:
    """The tier change waiting for the UI (read once)."""
    try:
        with SessionLocal() as s:
            r = s.scalar(select(UserCharacterMood).where(
                UserCharacterMood.user_id == uid, UserCharacterMood.character_id == cid))
            if not r or not r.pending_change:
                return None
            old, _, new = r.pending_change.partition('>')
            r.pending_change = ''
            s.commit()
        text = _tr(NOTICE.get(new, ''), NOTICE_EN.get(new, '')) if NOTICE.get(new) else ''
        if new == 'calm':
            text = _tr(*_BETTER) if old in ('angry', 'offended') else ''
        return {'from': old, 'to': new, 'text': text} if text else None
    except Exception:
        return None


def _event_changed(uid, cid, old, new, score):
    try:
        from services.analytics_service import track_event
        track_event(uid, 'mood_tier_changed', character_id=cid,
                    metadata={'character_id': cid, 'archetype': archetype_for(cid),
                              'from_state': old, 'to_state': new, 'score': score})
    except Exception:
        pass


def set_photo_mood(telegram_id: int, character_id: str) -> None:
    """Pin her current mood for the photo about to be built (this task only)."""
    try:
        from services.db import SessionLocal as _S
        from models.app_models import User
        with _S() as s:
            uid = s.scalar(select(User.id).where(User.telegram_id == str(telegram_id)))
        PHOTO_MOOD.set(get(uid, character_id)['state'] if uid else None)
    except Exception:
        PHOTO_MOOD.set(None)

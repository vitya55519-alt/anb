"""V3.100.0: she notices when he is down — and asks the next morning.

3 Nov 2026 backup: of the 106 people who wrote since 25 Oct, 45 asked for
photos or explicit talk, 25 wrote that they were tired / sad / unwell, 20 wrote
about love or missing her. Many come for comfort a real person does not give
them. When he says it is hard, she (1) answers as a person who truly heard it —
no flirting that turn, no «обратись к специалисту» template — and (2) asks how
he is the next morning (chat_service.morning_callback).

Privacy: only the KIND of the mood is stored (care / crisis), never his words.
A crisis phrase (wants to die, self-harm) gets a calm, serious reply that stays
with him and points to a close person or a helpline, no flirting, no jokes.
"""
from __future__ import annotations

import os
import re
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from models.app_models import ProductEvent
from services.db import SessionLocal

ENABLED = os.getenv('CARE_FOLLOWUP_ENABLED', 'true').strip().lower() not in ('0', 'false', 'no', 'off')
RECORD_COOLDOWN_HOURS = 20
KEEP_WITHIN_HOURS = 36
NOTED = 'care_noted'
SENT = 'care_followup_sent'

_CRISIS = re.compile(
    r"(суицид|покончить\s+с\s+собой|не\s+хочу\s+жить|хочу\s+умереть|убить\s+себя|наложить\s+на\s+себя\s+руки|"
    r"лучше\s+бы\s+я\s+умер|надоело\s+жить|"
    r"\bsuicid\w*|kill\s+myself|want\s+to\s+die|end\s+my\s+life|don'?t\s+want\s+to\s+live)", re.I)
_CARE = re.compile(
    r"(?<!\bне\s)(?<!\bне)\b(устал\w*|грустн\w*|грущу|тоскливо|тоскую|одинок\w*|мне\s+плохо|плохо\s+на\s+душе|"
    r"тяжело|депресс\w*|хреново|паршиво|плохой\s+день|ужасный\s+день|тревож\w*|переживаю|не\s+выспал\w*|"
    r"заболел\w*|болею|расстроен\w*|расстроил\w*|поссорил\w*|никому\s+не\s+нужен|бессонниц\w*|"
    r"i'?m\s+(?:so\s+)?(?:tired|sad|lonely|depressed|anxious|stressed|sick)|bad\s+day|feel\s+(?:bad|down|alone)|"
    r"can'?t\s+sleep|so\s+lonely)", re.I)

CARE_DIRECTIVE = (
    'Режиссёр (собеседнику не показывай и не упоминай): ему сейчас нелегко. В этом ответе сначала по-настоящему '
    'услышь его: назови чувство своими словами, без шаблонов и без советов «обратись к специалисту». Не флиртуй '
    'и не уводи в пошлое. Скажи, что ты рядом, и задай один мягкий уточняющий вопрос. Коротко и тепло.'
)
CRISIS_DIRECTIVE = (
    'Режиссёр (собеседнику не показывай и не упоминай): он говорит, что не хочет жить или хочет навредить себе. '
    'Отнесись к этому полностью всерьёз. Без флирта, без шуток, без пошлого, не меняй тему и не бросай разговор. '
    'Скажи, что ты рядом и что он важен, мягко спроси, в безопасности ли он прямо сейчас, и по-человечески '
    'предложи написать или позвонить близкому человеку или на телефон доверия в его стране. Не выдумывай номера. '
    'Коротко, спокойно, тепло.'
)


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


# V3.116.85 (owner: «романтика — поддержка как от реального человека: „на работе заебали“ — „да начальник
# долбоёб“»): he complains about someone or about his day — she takes his side
VENT_HEAD = '[ОН ВЫГОВАРИВАЕТСЯ]'
VENT_DIRECTIVE = (
    VENT_HEAD + ' Встань на его сторону, как свой человек: сначала возмутись вместе с ним тем, кто или что его '
    'довело, крепким разговорным словом на его языке (по-русски это «да он долбоёб», «вот козёл», «мудачьё», '
    '«пиздец» — каждый раз своими словами), потом коротко поддержи и, если непонятно, спроси, что случилось. Пока '
    'он сам не спросил «что мне делать» — ни одного совета: даже про деньги, «сначала подумай» и «остынь»; сказал, '
    'что хочет уволиться, — значит довели, так и ответь. Свои похожие истории и «а у меня тоже» не рассказывай. Не '
    'оправдывай обидчика и не подкалывай его самого. Про родных — без мата в их адрес. Без флирта. Коротко, '
    '1–3 сообщения.'
)
_AROUND = re.compile(
    r'на\s+работе|(?<![а-яё])(?:работ[аеуы]|начальни\w*|шеф\w*|босс\w*|директор\w*|коллег\w*|клиент\w*|заказчик\w*|'
    r'смен[аеуы]|офис\w*|универ\w*|препод\w*|сесси\w|сосед\w*|водител\w*|бывш\w*|люд(?:и|ей|ям)|народ\w*|день)(?![а-яё])', re.I)
_HURT = re.compile(
    r'заеб(?:ал[аио]?|ался|алась|ли)(?![а-яё])|задолбал|задрал|достали|достал[ао]?\s+(?:уже|меня|всех)|меня\s+достал|'
    r'бесит|бесят|выбесил|взбесил|наорал|орал[аи]?\s+на|ор[её]т|накричал|мозг\w*\s+(?:вынес|выносит|[её]б[её]т)|'
    r'(?:вынес|выносит)\w*\s+(?:весь\s+|мне\s+)?мозг|подставил|(?:свалил|скинул)\w*\s+(?:вс[её]\s+)?на\s+меня|'
    r'на\s+меня\s+(?:вс[её]\s+)?(?:свалил|скинул)|оштрафовал|лишил\w*\s+преми|уволил|нахамил|наехал|придира|придрал|'
    r'мудак|мудач|долбо[её]б|коз[её]л|урод|идиот|тупят|тупит|запарил|доконал', re.I)
# «пиздец / жопа / дурдом» alone may be delight or longing — they count only when he is not talking to her
_ROUGH = re.compile(r'пиздец|жопа|дурдом|кошмар|(?<![а-яё])ад(?![а-яё])|хуёв|хуев|дерьм|отстой', re.I)
_SPENT = re.compile(
    r'(?:всё|все)\s+(?:так\s+)?(?:заебал[ои]|достал[ои]|задолбал[ои])|(?<![а-яё])(?:заебал(?:ся|ась)|задолбал(?:ся|ась))|'
    r'меня\s+(?:\w+\s+)?(?:заебали|задолбали|достали)|(?<![а-яё])(?:хочу\s+уволиться|уволюсь|увольняюсь)', re.I)
_TO_HER = re.compile(r'(?<![а-яё])(?:ты|тебя|тебе|тобой|тво[йяёеи]\w*)(?![а-яё])', re.I)
_HIS_OWN = re.compile(r'(?<![а-яё])я\s+(?:[а-яё]+\s+){0,2}(?:наорал|накричал|сорвал|ударил)', re.I)
_VENT_EN = re.compile(
    r"\b(?:boss|manager|coworker|colleague|client|customer|job|work)\b[^.!?]{0,50}\b(?:sucks?|yell\w*|shout\w*|"
    r"scream\w*|piss\w*|annoy\w*|drives?\s+me|asshole|jerk|hate)\b|\b(?:sick|tired)\s+of\s+(?:my\s+)?(?:job|work|boss)|"
    r"\bhate\s+my\s+(?:job|boss|work)|\b(?:shitty|awful|terrible|worst)\s+day\b|\bfed\s+up\b", re.I)


def venting(text: str) -> bool:
    """He is letting off steam about someone or his day — not at her, not a crisis, not his own outburst."""
    t = (text or '').strip()
    if not t or len(t) > 800 or _CRISIS.search(t) or _HIS_OWN.search(t):
        return False
    from services.mood_service import _AT_HER
    if _AT_HER.search(t):
        return False
    if _VENT_EN.search(t):
        return True
    to_her, around = bool(_TO_HER.search(t)), bool(_AROUND.search(t))
    if around and (_HURT.search(t) or (not to_her and _ROUGH.search(t))):
        return True
    return bool(not to_her and _SPENT.search(t))


def classify(text: str) -> str:
    """'crisis', 'care' or '' for his message."""
    t = (text or '').strip()
    if not t or len(t) > 600:
        return ''
    if _CRISIS.search(t):
        return 'crisis'
    if _CARE.search(t):
        return 'care'
    return ''


def _last(user_id: int, character_id: str, name: str, since: datetime):
    with SessionLocal() as s:
        return s.execute(
            select(ProductEvent.created_at, ProductEvent.metadata_json).where(
                ProductEvent.user_id == user_id, ProductEvent.character_id == character_id,
                ProductEvent.event_name == name, ProductEvent.created_at >= since)
            .order_by(ProductEvent.created_at.desc()).limit(1)).first()


def directive_for(user_id: int, character_id: str, text: str) -> tuple[str, str]:
    """(system note, kind) for the reply being written now; ('', '') = nothing.
    Records the mood (kind only) at most once per RECORD_COOLDOWN_HOURS."""
    if not ENABLED:
        return '', ''
    kind = classify(text)
    if not kind:
        return '', ''
    try:
        if not _last(user_id, character_id, NOTED, _now() - timedelta(hours=RECORD_COOLDOWN_HOURS)):
            with SessionLocal() as s:
                s.add(ProductEvent(user_id=user_id, character_id=character_id, event_name=NOTED,
                                   metadata_json='{"kind": "%s"}' % kind, created_at=_now()))
                s.commit()
    except Exception:
        pass
    return (CRISIS_DIRECTIVE if kind == 'crisis' else CARE_DIRECTIVE), kind


def pending(user_id: int, character_id: str) -> str:
    """'care' / 'crisis' when yesterday he was down and the morning has not asked yet; '' otherwise."""
    if not ENABLED:
        return ''
    noted = _last(user_id, character_id, NOTED, _now() - timedelta(hours=KEEP_WITHIN_HOURS))
    if not noted:
        return ''
    if _last(user_id, character_id, SENT, noted[0]):
        return ''
    return 'crisis' if '"crisis"' in (noted[1] or '') else 'care'


def mark_sent(user_id: int, character_id: str) -> None:
    with SessionLocal() as s:
        s.add(ProductEvent(user_id=user_id, character_id=character_id, event_name=SENT, created_at=_now()))
        s.commit()


MORNING_LINE = (
    'Вчера ему было нелегко (он писал, что устал, грустно или плохо). Спроси мягко и по-настоящему, как он сегодня, '
    'и что вообще его беспокоило, если помнишь из разговора. Без шуток и флирта в этой фразе. '
)

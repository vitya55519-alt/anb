"""V3.116.18: «🎭 Роль» sounds, not only writes. Owner: «голоса берутся со спайси, выбери голоса мягкие,
сексуальные и живые».

Every character of services/char_voice gets a voice family: a Gemini 3.8 voice on SpicyAPI (the same engine as her
voice notes, «гемини огонь») plus a delivery manner. When he picks a character for a girl, her voice notes use that
family; without a pick she keeps her own voice (voice_service.GEMINI_TTS_VOICES). Only soft female voices are used:
no announcer timbre, no shouting, always close to the microphone.

«▶» in the picker plays a short sample of the family; samples are cached per (family, language), so the whole list
costs at most len(FAMILIES) × 2 syntheses per process.
"""
from __future__ import annotations

import contextvars
import logging

_log = logging.getLogger(__name__)

# family: (Gemini voice, manner for the TTS instructions)
FAMILIES: dict[str, tuple[str, str]] = {
    'whisper': ('Achernar', 'soft and breathy, almost a whisper right into the microphone, slow and intimate, '
                            'a tender smile in her voice'),
    'velvet': ('Despina', 'a smooth velvety voice, slow and seductive, lingering on the words, a warm low purr'),
    'warm': ('Sulafat', 'warm, lively and affectionate, a natural little laugh in her voice, close and cosy'),
    'gentle': ('Vindemiatrix', 'gentle, quiet and caring, a little breathy, with soft pauses'),
    'mature': ('Gacrux', 'a mature woman: low, confident and unhurried, a lazy seductive smile in her voice'),
    'playful': ('Aoede', 'breezy, playful and flirty, little giggles, a lively natural rhythm'),
    'husky': ('Callirrhoe', 'relaxed and a little husky, teasing and easy-going, a late-night voice'),
    'command': ('Kore', 'calm, firm and low, measured pauses, quietly commanding and seductive, never shouting'),
    'bright': ('Laomedeia', 'bright, upbeat and lively, sparkling and quick, smiling all the time'),
    'shy': ('Leda', 'soft and shy, a little hesitant and breathy, blushing in her voice'),
}

# every character id of services/char_voice → its voice family
VOICE_FAMILY: dict[str, str] = {
    # the first fourteen
    'brat': 'husky', 'ice': 'command', 'shy': 'shy', 'sunny': 'bright', 'boss': 'command', 'artist': 'gentle',
    'jealous': 'velvet', 'sporty': 'bright', 'witch': 'velvet', 'caring': 'gentle', 'cynic': 'husky',
    'diva': 'velvet', 'nerd': 'shy', 'wild': 'playful',
    # sexy
    'tease': 'velvet', 'dom': 'command', 'sub': 'whisper', 'nympho': 'playful', 'milf': 'mature',
    'exhib': 'playful', 'lover': 'warm', 'tsundere': 'husky', 'kinky': 'velvet', 'whisper': 'whisper',
    'nurse': 'gentle', 'secretary': 'velvet', 'yoga': 'gentle', 'dancer': 'playful', 'neighbor': 'warm',
    'ex': 'husky', 'masseuse': 'whisper', 'angel': 'gentle', 'rock': 'husky', 'shrink': 'velvet',
    'barista': 'bright', 'latina': 'warm', 'untouchable': 'command', 'librarian': 'whisper',
    'stewardess': 'warm', 'cop': 'command', 'vampire': 'velvet', 'bride': 'shy', 'cowgirl': 'warm',
    'gamer': 'bright', 'photographer': 'husky', 'boutique': 'velvet',
    # V3.116.18: Роль
    'maid': 'whisper', 'taxi': 'husky', 'sergeant': 'command', 'security': 'command', 'realtor': 'velvet',
    'tattoo': 'husky', 'still_waters': 'whisper', 'real': 'warm', 'housewife50': 'gentle', 'cosplay': 'playful',
    'moody': 'playful', 'voyeur': 'velvet', 'admirer': 'shy',
    # dirty
    'dirty': 'velvet', 'pornstar': 'playful', 'webcam': 'playful', 'hotwife': 'mature', 'slut': 'playful',
    'sexting': 'whisper', 'boss_dirty': 'command', 'oral': 'whisper', 'group': 'playful', 'insatiable': 'velvet',
    'moaner': 'whisper', 'quickie': 'husky', 'slave': 'whisper', 'toys': 'playful', 'cheater': 'whisper',
    'stepmom': 'mature', 'feet': 'velvet', 'anal': 'velvet',
    'magnet': 'playful',   # V3.116.35
}

SAMPLE_LINE = {
    'ru': 'Привет, это я… Слышишь, как я улыбаюсь? Иди скорее ко мне — я так соскучилась.',
    'en': "Hey, it's me… can you hear me smiling? Come here, I missed you so much.",
}

# a voice sample in the picker plays this character, whoever the girl is
FORCE: contextvars.ContextVar[str] = contextvars.ContextVar('role_voice_force', default='')


def family(vid: str) -> str:
    return VOICE_FAMILY.get(vid or '', '')


def profile(vid: str) -> tuple[str, str] | None:
    """(Gemini voice, manner) of a character; None for an unknown id."""
    fam = family(vid)
    return FAMILIES[fam] if fam else None


def picked_for(telegram_id: int, character_id: str) -> str:
    """The character he picked for this girl ('' when she speaks as herself)."""
    if not telegram_id or not character_id:
        return ''
    try:
        from models.relationship_models import UserCharacterRelationship as _R
        from models.app_models import User
        from services import char_voice
        from services.db import SessionLocal
        with SessionLocal() as s:
            uid = s.query(User.id).filter(User.telegram_id == str(int(telegram_id))).scalar()
            if uid is None:
                return ''
            row = s.query(_R.persona_style).filter(_R.user_id == uid, _R.character_id == character_id).first()
        return char_voice.picked(row[0] if row else None)
    except Exception:
        _log.debug('role voice lookup failed', exc_info=True)
        return ''


def current(character_id: str | None) -> str:
    """The character whose voice her next voice note uses: a forced sample, else his pick for the turn's user."""
    forced = FORCE.get()
    if forced:
        return forced
    try:
        from services import spend_service
        tg = spend_service.spend_user()
    except Exception:
        tg = 0
    return picked_for(tg, character_id or '') if tg else ''


_SAMPLES: dict[tuple[str, str], bytes] = {}


async def sample(vid: str, lang: str = 'ru') -> bytes:
    """A short voice sample of a character's family (cached per family and language)."""
    fam = family(vid)
    if not fam:
        raise ValueError('unknown_voice')
    lang = 'en' if lang == 'en' else 'ru'
    key = (fam, lang)
    if key in _SAMPLES:
        return _SAMPLES[key]
    from services.voice_service import synthesize_bytes
    tok = FORCE.set(vid)
    try:
        audio = await synthesize_bytes(SAMPLE_LINE[lang], None, character_id='role_sample')
    finally:
        FORCE.reset(tok)
    if audio:
        _SAMPLES[key] = audio
    return audio

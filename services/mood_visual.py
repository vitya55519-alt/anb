"""V3.114.0: her mood decides the pose, body language and face on every photo (owner ТЗ).

Three layers per mood:
  full     — a frame where he did not fix the pose (chat, proactive, scene photos)
  undress  — «Раздеть»: the body stays open, hands never cover it, even when she sulks
  emotion  — he picked the pose himself (wardrobe constructor): his pose stays, only her face changes
"""
from __future__ import annotations

import random
import re

MOOD_VISUAL_MODIFIERS = {
    'aroused': {
        'full_pose_and_emotion': (
            'extremely seductive, provocative and uninhibited open pose, arching back or leaning provocatively '
            'toward camera, alluring bedroom eyes with sultry gaze, slightly parted lips, subtle warm flush on '
            'cheeks and chest, inviting confident body language'),
        'undress_pose_and_emotion': (
            'extremely seductive and uninhibited exposed pose, arching back or leaning provocatively toward camera, '
            'alluring bedroom eyes with sultry gaze, slightly parted lips, subtle warm flush on cheeks and chest, '
            'eager passionate body language'),
        'emotion_only': (
            'sultry aroused facial expression, half-lidded bedroom eyes looking intensely at camera, slightly parted '
            'lips, subtle warm blush, relaxed seductive body tension'),
    },
    'happy': {
        'full_pose_and_emotion': (
            'warm playful flirtatious pose, leaning slightly forward toward camera, soft genuine smile or light lip '
            'bite, one hand touching hair or resting on hip, bright sparkling eyes, open welcoming posture'),
        'undress_pose_and_emotion': (
            'playful flirtatious open pose, soft genuine smile with a teasing lip bite, one hand touching hair or '
            'resting on hip, bright sparkling eyes, warm confident exposed posture'),
        'emotion_only': (
            'warm happy flirtatious smile, sparkling affectionate eyes, soft playful head tilt, relaxed open body '
            'language'),
    },
    'neutral': {
        'full_pose_and_emotion': (
            'calm natural everyday standing or sitting pose, relaxed neutral posture, composed face with a subtle '
            'calm half-smile, steady natural eye contact, balanced unhurried stance'),
        'undress_pose_and_emotion': (
            'calm natural open pose, relaxed neutral posture, composed face with a subtle calm half-smile, steady '
            'natural eye contact, unhurried stance'),
        'emotion_only': 'calm composed facial expression, soft neutral gaze, relaxed natural posture',
    },
    'offended': {
        'full_pose_and_emotion': (
            'closed-off defensive pose turned slightly away from camera, arms crossed over chest or waist, looking '
            'aside avoiding eye contact, pouty lips, slightly furrowed brows, cold distant body language'),
        'undress_pose_and_emotion': (
            'reluctant open pose without covering body, hands resting loosely at sides or on hips, sulking pouty '
            'lips, slightly furrowed brows, looking sideways avoiding eye contact with an offended resentful '
            'expression, subtle blush of irritation, unwilling exposed posture'),
        'emotion_only': (
            'offended pouty expression, furrowed brows, looking away to the side, closed-off guarded body language'),
    },
    'angry': {
        'full_pose_and_emotion': (
            'tense annoyed stance, chin raised or torso pulled back, hands on hips or tightly crossed, stern '
            'piercing glare directly at camera, pressed lips, frowning brows, irritated strict attitude'),
        'undress_pose_and_emotion': (
            'defiant reluctant open pose without covering body, hands on hips, chin raised, stern piercing glare '
            'directly at camera, frowning brows, pressed irritated lips, grumpy annoyed attitude while exposed'),
        'emotion_only': (
            'angry irritated facial expression, frowning brows, stern piercing glare at camera, tense rigid posture'),
    },
}

LAYERS = {'full': 'full_pose_and_emotion', 'undress': 'undress_pose_and_emotion', 'emotion': 'emotion_only'}
SULKY = ('offended', 'angry')
# an undressed frame in a bad mood: she shows everything, she just is not happy about it
NO_COVER = 'arms away from her body, nothing covering her breasts or body, no hands over chest'

# «Попа» / «Грудь»: the camera angle stays, the look over her shoulder carries the mood
CLOSEUP_GAZE = {
    'aroused': 'glancing back over her shoulder with a sultry half-lidded look and parted lips',
    'happy': 'glancing back over her shoulder with a playful teasing smile',
    'neutral': 'glancing back over her shoulder with a calm composed look',
    'offended': 'glancing back over her shoulder with a sulky pouty look, furrowed brows',
    'angry': 'glancing back over her shoulder with a stern annoyed glare, pressed lips',
}

MOOD_LIFT_BUTTON = '🎁 Поднять настроение'
GRUMPY_LINES = (
    'Доволен? Только не думай, что я это от большой любви сделала… 😒',
    'На, смотри. Но я всё ещё обижена, понял? 😒',
    'Вот. Довольный, да? А мне вот совсем не весело 😤',
    'Сфоткала. Не думай, что этим всё и закончилось 😒',
)

# neutral poses that fight a mood pose in the same prompt
_CALM_POSES = re.compile(
    r',?\s*\b(?:standing calmly|natural relaxed pose|relaxed natural pose|casual everyday posture|'
    r'calm natural expression|slight relaxed half-smile|playful teasing smile|teasing look over her shoulder|'
    r'playful cheeky expression)\b', re.I)


def norm(mood: str | None) -> str:
    m = (mood or '').strip().lower()
    if m in ('calm', '', 'none'):
        return 'neutral'
    return m if m in MOOD_VISUAL_MODIFIERS else 'neutral'


def layer(mood: str | None, kind: str = 'full') -> str:
    text = MOOD_VISUAL_MODIFIERS[norm(mood)][LAYERS.get(kind, kind)]
    if kind == 'undress' and norm(mood) in SULKY:
        text += ', ' + NO_COVER
    return text


def strip_calm(prompt: str) -> str:
    """Drop the neutral poses that would argue with the mood pose."""
    return _CALM_POSES.sub('', prompt or '')


def closeup_gaze(mood: str | None) -> str:
    return CLOSEUP_GAZE[norm(mood)]


def is_sulky(mood: str | None) -> bool:
    return norm(mood) in SULKY


def grumpy_line(rng: random.Random | None = None) -> str:
    return (rng or random).choice(GRUMPY_LINES)


def mood_of(telegram_id: int, character_id: str) -> str:
    """Her current mood for this man (neutral when unknown)."""
    try:
        from sqlalchemy import select
        from services.db import SessionLocal as _S
        from models.app_models import User
        from services import mood_service
        with _S() as s:
            uid = s.scalar(select(User.id).where(User.telegram_id == str(telegram_id)))
        return norm(mood_service.get(uid, character_id)['state']) if uid else 'neutral'
    except Exception:
        return 'neutral'


def photo_line(mood: str | None, *, pose_fixed: bool = False) -> str:
    """The line for a regular photo prompt: full pose, or only the face when he chose the pose."""
    if pose_fixed:
        return f'HER MOOD (keep his chosen pose, change only the face): {layer(mood, "emotion")}.'
    return f'POSE AND EMOTION (her current mood): {layer(mood, "full")}.'


def gifts_markup():
    """Inline «🎁 Поднять настроение» → gifts in the Mini App."""
    try:
        from aiogram import types
        from config import PUBLIC_BASE_URL
        return types.InlineKeyboardMarkup(inline_keyboard=[[types.InlineKeyboardButton(
            text=MOOD_LIFT_BUTTON, web_app=types.WebAppInfo(url=f'{PUBLIC_BASE_URL}/webapp?open=gifts'))]])
    except Exception:
        return None

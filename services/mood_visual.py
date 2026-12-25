"""V3.114.0: her mood decides the pose, body language and face on every photo (owner ТЗ).

Three layers per mood:
  full     — a frame where he did not fix the pose (chat, proactive, scene photos)
  undress  — «Раздеть»: the body stays open, hands never cover it, even when she sulks
  emotion  — he picked the pose himself (wardrobe constructor): his pose stays, only her face changes
"""
from __future__ import annotations

import random
import re

# V3.116.35 (owner: «эмоция с губами одна и та же, эмоций больше»): the layers below are the pose and body only —
# her face (mouth, eyes, brows) comes from FACES, a fresh pick on every photo, so a happy week is not one lip bite.
MOOD_VISUAL_MODIFIERS = {
    'aroused': {
        'full_pose_and_emotion': (
            'extremely seductive, provocative and uninhibited open pose, arching back or leaning provocatively '
            'toward camera, subtle warm flush on cheeks and chest, inviting confident body language'),
        'undress_pose_and_emotion': (
            'extremely seductive and uninhibited exposed pose, arching back or leaning provocatively toward camera, '
            'subtle warm flush on cheeks and chest, eager passionate body language'),
        'emotion_only': 'sultry aroused facial expression, dewy glowing skin, relaxed seductive body tension',
    },
    'happy': {
        'full_pose_and_emotion': (
            'warm playful flirtatious pose, leaning slightly forward toward camera, one hand touching hair or '
            'resting on hip, open welcoming posture'),
        'undress_pose_and_emotion': (
            'playful flirtatious open pose, one hand touching hair or resting on hip, warm confident exposed posture'),
        'emotion_only': 'warm happy flirtatious expression, soft playful head tilt, relaxed open body language',
    },
    'neutral': {
        'full_pose_and_emotion': (
            'calm natural everyday standing or sitting pose, relaxed neutral posture, balanced unhurried stance'),
        'undress_pose_and_emotion': 'calm natural open pose, relaxed neutral posture, unhurried stance',
        'emotion_only': 'calm composed facial expression, relaxed natural posture',
    },
    'offended': {
        'full_pose_and_emotion': (
            'natural upright posture with clear neck and jawline, cold distant offended expression'),
        'undress_pose_and_emotion': (
            'natural upright posture with clear neck and jawline, completely nude, bare breasts, arms relaxed at '
            'sides without covering body, unamused offended expression, a sulky pout'),
        'emotion_only': 'offended expression, closed-off guarded body language',
    },
    'angry': {
        'full_pose_and_emotion': (
            'natural upright posture with clear neck and jawline, irritated strict expression'),
        'undress_pose_and_emotion': (
            'natural upright posture with clear neck and jawline, completely nude, bare breasts, arms at sides '
            'without covering body, annoyed grumpy facial expression'),
        'emotion_only': 'angry irritated facial expression, tense rigid posture',
    },
}

# Her face per mood: every entry has its own mouth and eyes (open laugh, smirk, wink, air kiss, tongue tip, bitten
# lip, gasp, pout, pressed lips…). Faces only — never a hand, never a posture word.
FACES = {
    'aroused': (
        'half-lidded bedroom eyes and slightly parted glossy lips',
        'biting her lower lip, a hungry gaze straight into the camera',
        'a slow knowing smirk with heavy-lidded eyes',
        'her mouth softly open as if catching her breath, dewy glowing skin, eyes locked on the camera',
        'the tip of her tongue touching her upper lip, a teasing look',
        'a sultry closed-lip smile, eyes narrowed with desire',
        'a confident seductive smile showing her teeth, a smouldering stare',
        'eyes almost closed in pleasure, lips relaxed and slightly apart, head tipped back a little',
        'a teasing pout with softly parted lips, looking up through her lashes',
    ),
    'happy': (
        'a wide bright smile showing her teeth, laughing eyes',
        'laughing mid-laugh with her mouth open and her eyes crinkled with joy',
        'a sweet closed-lip smile with dimples, soft shining eyes',
        'a sly one-sided smirk and one raised eyebrow, mischievous eyes',
        'a playful wink with a cheeky grin',
        'lips softly pursed in an air kiss toward the camera, smiling eyes',
        'a shy smile, eyes lowered for a moment, lashes fluttering',
        'the tip of her tongue peeking between her teeth in a playful grin',
        'a playful duck-face pout with sparkling eyes',
        'her nose scrunched in a bright giggle, eyes shining',
    ),
    'neutral': (
        'a calm composed face with a subtle half-smile, steady eye contact',
        'a relaxed soft smile, gentle friendly eyes',
        'a thoughtful look slightly past the camera, lips relaxed and closed',
        'a dreamy distant look, a faint smile at the corners of her mouth',
        'a curious look with slightly raised eyebrows and a small smile',
        'a calm serious model face, lips relaxed, a direct gaze',
        'chin lowered, a long soft look up into the camera with lips barely parted',
    ),
    'offended': (
        'pouty lips, slightly furrowed brows, looking aside',
        'lips pressed into a thin line, eyes turned away in mock annoyance',
        'an unimpressed raised eyebrow and a sulky pout',
        'cheeks slightly puffed in a sulk, glancing sideways at the camera',
        'a cold distant stare past the camera, unsmiling',
        'a hurt look with lowered eyes, lips pressed together',
    ),
    'angry': (
        'a stern piercing glare at the camera, pressed lips, frowning brows',
        'narrowed eyes and a tight jaw, unsmiling',
        'an irritated raised eyebrow, lips pursed tight',
        'a sharp annoyed look, nostrils slightly flared, frowning brows',
        'a cold unsmiling stare straight into the lens',
        'a fierce frown with her lips set in a hard line',
    ),
}

LAYERS = {'full': 'full_pose_and_emotion', 'undress': 'undress_pose_and_emotion', 'emotion': 'emotion_only'}
SULKY = ('offended', 'angry')
# V3.115.1: body/neck geometry stays natural; a bad mood changes only her face (the old torso/chin/hands tags
# collapsed her neck in Seedream close-ups)
NUDE_LEAD = 'completely nude, naked body, bare breasts, no bra, no lingerie, no clothes'
ANATOMY_GUARD = ('merged head and chest, missing neck, chin hidden behind chest, head sunk into shoulders, '
                 'cropped face, distorted anatomy')
_BODY_PART = re.compile(r'\b(?:posture|body language|body tension|head tilt|stance|pose)\b', re.I)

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


def face(mood: str | None, rng: random.Random | None = None) -> str:
    """V3.116.35: one face of her mood, a fresh pick on every photo."""
    return (rng or random).choice(FACES[norm(mood)])


def layer(mood: str | None, kind: str = 'full', *, face_text: str | None = None,
          rng: random.Random | None = None) -> str:
    """The pose/body layer plus her face. ``face_text=''`` leaves the face to another line of the prompt."""
    base = MOOD_VISUAL_MODIFIERS[norm(mood)][LAYERS.get(kind, kind)]
    f = face(mood, rng) if face_text is None else face_text
    return f'{base}, face: {f}' if f else base


def face_base(mood: str | None) -> str:
    """Her mood's expression words without posture/body words («offended expression»)."""
    return ', '.join(p.strip() for p in MOOD_VISUAL_MODIFIERS[norm(mood)]['emotion_only'].split(',')
                     if not _BODY_PART.search(p))


def face_only(mood: str | None, rng: random.Random | None = None) -> str:
    """The expression without any posture/body words: for «Грудь» / «Попа», where the camera angle is fixed."""
    return f'{face_base(mood)}, {face(mood, rng)}'


_SMILE_PART = re.compile(r'\b(?:smil\w*|grin\w*|laugh\w*|playful|cheeky|wink\w*|tender|sleepy)\b', re.I)


def mood_pose(pose: str, mood: str | None) -> str:
    """V3.116.35: a sulking girl does not smile — the pose keeps its body position, its smile/playful parts leave
    (the scene card's «a soft smile at the camera» fought «offended» on the same line)."""
    if not is_sulky(mood) or not pose:
        return pose
    kept = [p.strip() for p in pose.split(',') if p.strip() and not _SMILE_PART.search(p)]
    return ', '.join(kept) or pose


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


def photo_line(mood: str | None, *, pose_fixed: bool = False, face_text: str | None = None) -> str:
    """The line for a regular photo prompt: full pose, or only the face when he chose the pose."""
    if pose_fixed:
        return (f'HER MOOD (keep his chosen pose, change only the face): {layer(mood, "emotion", face_text=face_text)}. '
                f'AVOID: {ANATOMY_GUARD}.')
    return (f'POSE AND EMOTION (her current mood): {layer(mood, "full", face_text=face_text)}. '
            f'AVOID: {ANATOMY_GUARD}.')


def gifts_markup():
    """Inline «🎁 Поднять настроение» → gifts in the Mini App."""
    try:
        from aiogram import types
        from config import PUBLIC_BASE_URL
        return types.InlineKeyboardMarkup(inline_keyboard=[[types.InlineKeyboardButton(
            text=MOOD_LIFT_BUTTON, web_app=types.WebAppInfo(url=f'{PUBLIC_BASE_URL}/webapp?open=gifts'))]])
    except Exception:
        return None

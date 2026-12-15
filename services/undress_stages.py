"""V3.74.5: two-stage «Раздеть». Stage 1 = a teaser in the SAME place and the SAME clothes (top lifted, bottoms
pulled down or skirt lifted); stage 2 = fully nude in that same place and light. Prompts are English only and
go through the Seedream gate. State per photo: Message.undress_stage (0 plain, 1 partial, 2 nude) and
Message.undress_ctx (JSON: location, outfit, variant) so stage 2 repeats stage 1's place and variant."""
from __future__ import annotations

import json
import re
import random

from services import seedream_prompt

TOP_WORDS = ('top', 'tank', 't-shirt', 'tee', 'shirt', 'blouse', 'hoodie', 'sweater', 'jersey', 'crop', 'bralette')
BOTTOM_WORDS = ('leggings', 'pants', 'jeans', 'shorts', 'trousers', 'joggers', 'sweatpants')
SKIRT_WORDS = ('skirt', 'dress', 'sarafan', 'gown')

NO_LIMBS = ('two arms only, two hands total, natural anatomy, five fingers on each hand, both hands fully in the frame '
            'with visible wrists, no hand cut by the frame edge')
SAME_FRAME = ('same person, same face, same hair, same body, same camera angle, same framing, same '
              'location, same lighting as the reference photo')
EXTRA_NEGATIVE = ('Avoid: completely different location, different room, different background, new outfit, '
                  + seedream_prompt.UNIFIED_NEGATIVE)


def _has(text: str, words) -> bool:
    t = (text or '').lower()
    return any(w in t for w in words)


def pick_variant(outfit: str = '', rng: random.Random | None = None) -> str:
    """'top' | 'bottom' | 'skirt' — by the outfit when we know it, otherwise random between the two
    that work on any clothes."""
    rng = rng or random
    if _has(outfit, SKIRT_WORDS):
        return 'skirt'
    if _has(outfit, TOP_WORDS):
        return 'top'
    if _has(outfit, BOTTOM_WORDS):
        return 'bottom'
    return rng.choice(('top', 'bottom'))


def _place(location: str) -> str:
    loc = (location or '').strip().rstrip('.')
    return f'same {loc} background' if loc else 'same location and background as the reference photo'


def stage_prompt(stage: int, *, location: str = '', outfit: str = '', variant: str = '', mood: str | None = None) -> str:
    """Final English prompt for the edit. `location` / `outfit` are English fragments when the source frame
    carries them; otherwise the reference photo itself holds the place and the clothes."""
    place = _place(location)
    if stage >= 2:
        body = ('completely nude, fully naked, bare breasts and body, natural relaxed pose, '
                f'{place}, same lighting, {SAME_FRAME}, {NO_LIMBS}')
    else:
        v = variant if variant in ('top', 'bottom', 'skirt') else pick_variant(outfit)
        if v == 'top':
            act = ('lifting up her top with one hand to expose her bare breasts, topless flash, still wearing '
                   'her bottoms, playful teasing smile')
        elif v == 'bottom':
            act = ('pulling down her bottoms halfway to reveal lace panties and bare hips, still wearing '
                   'her top, teasing look over her shoulder')
        else:
            act = 'lifting up her skirt or dress high to flash underneath, playful cheeky expression'
        body = f'{act}, {place}, same lighting, same clothes as the reference photo, {SAME_FRAME}, {NO_LIMBS}'
    if mood is not None:
        # V3.114.0: her mood sets the pose and face; offended/angry she still shows everything, just grumpy
        from services import mood_visual as _mv
        if stage >= 2:
            # V3.115.1: the nude tags lead in every mood (a bad mood must not dress her in a corset)
            body = f'{_mv.NUDE_LEAD}, {_mv.strip_calm(body)}, {_mv.layer(mood, "undress")}'
        else:
            # stage 1 is a partial undress: only her face follows the mood
            body = f'{_mv.strip_calm(body)}, {_mv.face_only(mood)}'
        body += f'\nAlso avoid: {_mv.ANATOMY_GUARD}'
    return seedream_prompt.finalize(
        'EDIT THE REFERENCE PHOTO, keep everything except what is named below. Adult woman, 25+.\n'
        f'{body}\n{EXTRA_NEGATIVE}')


KEEP_SCENE = ('EDIT THE REFERENCE PHOTO: this is the same moment, not a new shoot. Keep the same woman, the same '
              'hairstyle exactly as it is (braids stay braids, a ponytail stays a ponytail, loose hair stays loose), '
              'the same place and lighting; nothing from any other portrait, no bedroom, no new outfit. Adult woman, 25+.')

# Focus per button. `mild` keeps her clothes (neckline pulled down / lowered strap), `open` is the explicit
# mode (topless); a frame that is already nude stays nude.
CLOSEUP_FOCUS = {
    'butt': {
        'mild': ('from behind, turned away and glancing back over her shoulder at the camera, close shot of her hips and '
                 'buttocks as the focus of the frame, the arch of her lower back, a confident sexy pose, the same clothes '
                 'hugging her, skirt or dress hem rising a little'),
        # V3.102.0: «Попа» never strips her, even in «Без цензуры» — full nudity is only «Раздеть»
        'open': ('view from behind focusing on curves, turned away and glancing back over her shoulder, close shot of her '
                 'hips and buttocks in tight shorts, a mini skirt or lace panties, the arch of her lower back, '
                 'no full nudity'),
        # the reference is already undressed (made by «Раздеть»): the close-up keeps it as it is
        'nude': ('from behind, turned away and glancing back over her shoulder, close shot of her bare hips and '
                 'buttocks, the arch of her lower back, a confident sexy pose'),
    },
    'chest': {
        'mild': ('a tight close-up of her chest and cleavage as the focus of the frame, framed from the collarbones to '
                 'the waist at most, her top or straps pulled down to show a deep plunging neckline and the swell of her '
                 'breasts, leaning toward the camera, face partly visible, no hands on hips, not a waist-up portrait'),
        # V3.102.0: «Грудь» is cleavage in a lace bra or low-cut top, never bare — only «Раздеть» undresses
        'open': ('close-up focusing on cleavage, wearing a stylish lace bra or a tight low-cut top, framed from the '
                 'collarbones to the waist at most, leaning toward the camera, face partly visible, no bare breasts, '
                 'no bare nipples'),
        'nude': ('a tight close-up of her bare breasts, topless as in the reference, framed from the collarbones to '
                 'the waist at most, leaning toward the camera, face partly visible'),
    },
}


def closeup_prompt(kind: str, *, location: str = '', outfit: str = '', explicit: bool = False,
                   nude: bool = False, mood: str | None = None) -> str:
    """«Попа» / «Грудь»: the same woman, hair, place and light, re-framed close. The mode decides how much is shown."""
    spec = CLOSEUP_FOCUS.get(kind, CLOSEUP_FOCUS['chest'])
    focus = spec['nude'] if nude else (spec['open'] if explicit else spec['mild'])
    if mood is not None:
        # V3.114.0: the camera angle stays, her look over the shoulder and her face carry the mood
        from services import mood_visual as _mv
        # V3.115.1: fixed camera angle — face only, no arm/torso tags from the mood
        focus += f', facial expression: {_mv.face_only(mood)}, natural neck and jawline clearly visible'
    if not nude:   # V3.102.0: only «Раздеть» shows her bare
        focus += ', no bare breasts, no bare nipples, no full nudity'
    wear = ('she is already undressed in the reference, keep it that way. ' if nude
            else (f'her outfit is {outfit.strip().rstrip(".")}. ' if (outfit or '').strip() else ''))
    guard = ''
    if mood is not None:
        from services import mood_visual as _mv
        guard = f'\nAlso avoid: {_mv.ANATOMY_GUARD}'
    return seedream_prompt.finalize(
        f'{KEEP_SCENE}\n{wear}Re-frame it as {focus}, {_place(location)}, natural anatomy, {NO_LIMBS}\n{EXTRA_NEGATIVE}{guard}')


def parse_ctx(raw) -> dict:
    try:
        d = json.loads(raw) if isinstance(raw, str) and raw else {}
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def dump_ctx(location: str = '', outfit: str = '', variant: str = '') -> str:
    return json.dumps({'location': location, 'outfit': outfit, 'variant': variant}, ensure_ascii=False)


def next_stage(current: int, nude: bool = False) -> int:
    """0 -> 1, 1 -> 2, 2 -> 2 (nothing left). An old nude frame without a stage counts as 2."""
    cur = 2 if nude else int(current or 0)
    return min(2, cur + 1)


def button(current: int, nude: bool = False) -> str:
    """UI contract: 'undress' at 0, 'undress_more' at 1, '' at 2."""
    cur = 2 if nude else int(current or 0)
    return {0: 'undress', 1: 'undress_more'}.get(cur, '')

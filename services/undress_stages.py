"""V3.74.5: two-stage «Раздеть». Stage 1 = a teaser in the SAME place and the SAME clothes (top lifted, bottoms
pulled down or skirt lifted); stage 2 = fully nude in that same place and light. Prompts are English only and
go through the Seedream gate. State per photo: Message.undress_stage (0 plain, 1 partial, 2 nude) and
Message.undress_ctx (JSON: location, outfit, variant) so stage 2 repeats stage 1's place and variant."""
from __future__ import annotations

import json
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


def stage_prompt(stage: int, *, location: str = '', outfit: str = '', variant: str = '') -> str:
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
    return seedream_prompt.finalize(
        'EDIT THE REFERENCE PHOTO, keep everything except what is named below. Adult woman, 25+.\n'
        f'{body}\n{EXTRA_NEGATIVE}')


CLOSEUP_FOCUS = {
    'butt': ('a close seductive back view, turned away with her head glancing over her shoulder at the camera, '
             'the arch of her lower back, hips and bottom as the focus of the frame, a confident sexy pose'),
    'chest': ('a close seductive front shot from the chest up, leaning slightly toward the camera, '
              'her cleavage and bust as the focus of the frame with her face still visible, a confident sexy pose'),
}


def closeup_prompt(kind: str, *, location: str = '') -> str:
    """«Попа» / «Грудь»: the same woman, clothes and place, re-framed closer. Nothing is removed."""
    focus = CLOSEUP_FOCUS.get(kind, CLOSEUP_FOCUS['chest'])
    return seedream_prompt.finalize(
        'EDIT THE REFERENCE PHOTO: keep the same woman, the same outfit (or lack of it), the same place and lighting. '
        'Adult woman, 25+.\n'
        f'Re-frame it as {focus}, {_place(location)}, natural anatomy, {NO_LIMBS}\n{EXTRA_NEGATIVE}')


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

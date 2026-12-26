"""V3.74.5: two-stage «Раздеть». Stage 1 = a teaser in the SAME place and the SAME clothes (top lifted, bottoms
pulled down or skirt lifted); stage 2 = fully nude in that same place and light. Prompts are English only and
go through the Seedream gate. State per photo: Message.undress_stage (0 plain, 1 partial, 2 nude) and
Message.undress_ctx (JSON: location, outfit, variant) so stage 2 repeats stage 1's place and variant.

V3.116.34: the ladder follows the zone. A «Грудь» / «Попа» close-up stores zone=chest|butt; «Раздеть» under it
takes off that zone one layer per step (top -> bra -> topless; bottoms -> panties -> bare). Plain «Раздеть» is the
'lingerie' variant: a new pose in a lace set, then nude in that same pose."""
from __future__ import annotations

import contextvars
import json
import re
import random

from services import seedream_prompt

TOP_WORDS = ('top', 'tank', 't-shirt', 'tee', 'shirt', 'blouse', 'hoodie', 'sweater', 'jersey', 'crop', 'bralette')
BOTTOM_WORDS = ('leggings', 'pants', 'jeans', 'shorts', 'trousers', 'joggers', 'sweatpants')
SKIRT_WORDS = ('skirt', 'dress', 'sarafan', 'gown')

NO_LIMBS = ('two arms only, two hands total, natural anatomy, five fingers on each hand, both hands fully in the frame '
            'with visible wrists, no hand cut by the frame edge')
# V3.116.88 (владелец: «на людях одета»): was the last set rendered in this task a public one — photo_service sets
# it, memory_service writes it on the frame
FRAME_PUBLIC: contextvars.ContextVar[bool] = contextvars.ContextVar('photo_frame_public', default=False)
PRIVATE_ROOM = 'private bedroom'
_PRIVATE_LINE = ('PRIVATE PLACE: she has left the public place — the background is now a private bedroom behind a '
                 'closed door with soft warm lamp light; she is there alone.')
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
    if stage < 2 and variant == 'lingerie':
        # V3.116.34: plain «Раздеть» — a new pose in her lingerie first, nude in that pose next
        return lingerie_prompt(location=location, outfit=outfit, mood=mood)
    if stage >= 2:
        if variant == 'lingerie':
            body = ('she takes off her bra and panties too: completely nude, fully naked, bare breasts and body, '
                    f'{place}, same lighting, {SAME_POSE}, {NO_LIMBS}')
        else:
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
        # V3.116.34: her own bottoms stay on, so «Раздеть» under this frame has something to take off
        'open': ('view from behind focusing on curves, turned away and glancing back over her shoulder, close shot of her '
                 'hips and buttocks in her own bottoms from the reference, tight across her curves, the lace waistband '
                 'of her panties peeking out, the arch of her lower back, no full nudity'),
        # the reference is already undressed (made by «Раздеть»): the close-up keeps it as it is
        'nude': ('from behind, turned away and glancing back over her shoulder, close shot of her bare hips and '
                 'buttocks, the arch of her lower back, a confident sexy pose'),
    },
    'chest': {
        'mild': ('a tight close-up of her chest and cleavage as the focus of the frame, framed from the collarbones to '
                 'the waist at most, her top or straps pulled down to show a deep plunging neckline and the swell of her '
                 'breasts, leaning toward the camera, face partly visible, no hands on hips, not a waist-up portrait'),
        # V3.102.0: «Грудь» is cleavage in a lace bra or low-cut top, never bare — only «Раздеть» undresses
        # V3.116.34: her own top stays on (pulled low), «Раздеть» then takes it off down to the bra
        'open': ('close-up focusing on cleavage, her own top from the reference still on and pulled low into a deep '
                 'plunging neckline, the edge of a lace bra peeking out, framed from the collarbones to the waist at '
                 'most, leaning toward the camera, face partly visible, no bare breasts, no bare nipples'),
        'nude': ('a tight close-up of her bare breasts, topless as in the reference, framed from the collarbones to '
                 'the waist at most, leaning toward the camera, face partly visible'),
    },
}


# V3.116.69 (owner: «когда пользователь нажимает грудь или попа то на фото должна быть главная в кадре грудь и попа»):
# the framing comes right after the edit line (prompts must start with «EDIT THE REFERENCE») — the zone is large, centred and sharp; her face and the place become secondary.
# Second message «в кадре сразу грудь и попа в разы больше»: zoomed in several times, ~3/4 of the frame, nearest the
# lens. Her real size stays the one «✨ Фигура» sets (body_fx): this changes the framing, not her body.
# The same-moment edit kept the reference's wide framing, and «neck and jawline clearly visible» / «cropped face»
# pulled the camera back to fit her whole face, so those two leave the close-ups.
CLOSE_FRAME = {
    'chest': ('CLOSE-UP FRAME: the viewpoint moves in very close at chest height, zoomed in several times compared '
              'with the reference. Her bust and cleavage are the main subject of the photo: centred, in sharp '
              'focus, nearest to the lens and filling about three quarters of the frame. Her face is secondary, only '
              'partly in the frame at the top edge. The background is a small softly blurred strip.'),
    'butt': ('CLOSE-UP FRAME: a low viewpoint very close behind her at hip height, zoomed in several times compared '
             'with the reference. Her buttocks and hips are the main subject of the photo: centred and in sharp '
             'focus, nearest to the lens and filling about three quarters of the frame. Her back, shoulders and her '
             'face glancing back are smaller, higher up in the frame. The background is a small softly blurred strip.'),
}
CLOSE_NEGATIVE = ('Also avoid: wide shot, full-body shot, distant viewpoint, the same framing as the reference, small '
                  'figure in the room, the face as the main subject, portrait framing, the {zone} small in the frame')
CLOSE_GUARD = 'merged head and chest, missing neck, chin hidden behind chest, head sunk into shoulders, distorted anatomy'


# V3.116.40 (owner: «может она свою грудь сжать? … что делает руками — давай рандомно»): every chest frame («Грудь»,
# «Раздеть» after it, the strip game's chest final) gives her hands one random job on her own breasts. Each pose names
# what BOTH hands do, so the edit draws two hands only. 'dressed' = over her top (or bra) fabric, 'bra' = in her lace bra,
# 'bare' = topless — the bare set is used only where the frame is already bare (paid «Раздеть» / the paid game final).
# V3.116.92 (владелец, «нажал на грудь» — three hands): every job stays at chest level. «Buried in her hair» could not
# fit a collarbones-to-waist crop with both hands in frame: the engine kept the hair hand and drew two more below.
CHEST_HANDS = {
    'dressed': (
        'both palms pressed against the sides of her breasts, squeezing them together into a deep cleavage through '
        'the fabric',
        'both hands cupping her breasts from below through the fabric and lifting them slightly, thumbs resting on top',
        'her right hand squeezing her left breast through the fabric, her left hand hooking a finger into her neckline '
        'and tugging it down',
        'her arms folded under her breasts and pushing them up, each hand holding the opposite side of her waist',
        'her left hand squeezing her right breast through the fabric, her right hand resting flat on her stomach just '
        'under her breasts',
    ),
    'bra': (
        'both palms pressed against the sides of her breasts, squeezing them together in her lace bra into a deep '
        'cleavage',
        'both hands cupping her breasts from below in her lace bra and lifting them slightly, thumbs resting on the lace',
        'her right hand squeezing her left breast in the lace bra, her left hand hooking a finger under the right bra '
        'strap and sliding it off her shoulder',
        'her arms folded under her breasts and pushing them up in the bra, each hand holding the opposite side of her '
        'waist',
        'her left hand squeezing her right breast in the lace bra, her right hand resting flat on her stomach just '
        'under her breasts',
    ),
    'bare': (
        'both palms pressed against the sides of her bare breasts, squeezing them together',
        'both hands cupping her bare breasts from below and lifting them slightly, her nipples above her fingers',
        'her right hand squeezing her left bare breast, her left hand resting on her collarbone, fingertips at her throat',
        'her arms folded under her bare breasts and pushing them up, each hand holding the opposite side of her waist',
        'her left hand squeezing her right bare breast, her right hand resting flat on her stomach just under her '
        'breasts',
    ),
}


def chest_hands(state: str = 'dressed', rng: random.Random | None = None) -> str:
    """One random «HANDS:» line for a chest frame (state: dressed | bra | bare)."""
    pose = (rng or random).choice(CHEST_HANDS.get(state) or CHEST_HANDS['dressed'])
    return (f'HANDS: {pose} — two hands in total, each with five natural fingers, attached to her own arms and fully '
            'inside the frame. Both her arms move from wherever they were in the reference into this pose, so these are '
            'the only hands in the picture.')


def closeup_prompt(kind: str, *, location: str = '', outfit: str = '', explicit: bool = False,
                   nude: bool = False, mood: str | None = None, rng: random.Random | None = None,
                   who=None) -> str:
    """«Попа» / «Грудь»: the same woman, hair, place and light, re-framed close. The mode decides how much is shown.
    ``who`` = (telegram_id, character_id): a «Попа» position does not repeat within her last few."""
    spec = CLOSEUP_FOCUS.get(kind, CLOSEUP_FOCUS['chest'])
    focus = spec['nude'] if nude else (spec['open'] if explicit else spec['mild'])
    butt_hands = ''
    if kind == 'butt':
        # V3.116.41 (owner: «Все фото сзади сделай разные позиции»): a random position and a job for both hands
        from services import rear_poses as _rp
        _tag, body, hands = _rp.pick(_rp.close_pool(nude, location), key=(tuple(who) + ('close',)) if who else None, rng=rng)
        focus = focus.replace('turned away', f'turned away, {body},', 1)
        butt_hands = '\n' + _rp.hands_line(hands)
    if mood is not None:
        # V3.114.0: the camera angle stays, her look over the shoulder and her face carry the mood
        from services import mood_visual as _mv
        # V3.115.1: fixed camera angle — face only, no arm/torso tags from the mood
        focus += f', facial expression: {_mv.face_only(mood)}'
    if not nude:   # V3.102.0: only «Раздеть» shows her bare
        focus += ', no bare breasts, no bare nipples, no full nudity'
    wear = ('she is already undressed in the reference, keep it that way. ' if nude
            else (f'her outfit is {outfit.strip().rstrip(".")}. ' if (outfit or '').strip() else ''))
    zone = 'buttocks' if kind == 'butt' else 'bust'
    guard = f'\n{CLOSE_NEGATIVE.format(zone=zone)}' + (f', {CLOSE_GUARD}' if mood is not None else '')
    hands = ('\n' + chest_hands('bare' if nude else 'dressed', rng)) if kind == 'chest' else butt_hands
    frame = CLOSE_FRAME['butt' if kind == 'butt' else 'chest']
    return seedream_prompt.finalize(
        f'{KEEP_SCENE}\n{frame}\n{wear}Re-frame it as {focus}, {_place(location)} softly blurred behind her, '
        f'natural anatomy, {NO_LIMBS}{hands}\n{EXTRA_NEGATIVE}{guard}')


def move_indoors(prompt: str) -> str:
    """The edit of a public frame: the undressing happens behind a closed door, not in the café or the street."""
    t = prompt.replace('same location and background as the reference photo', f'{PRIVATE_ROOM} background')
    t = t.replace('same location, same lighting as the reference photo', 'warm indoor light')
    t = t.replace('the same woman in the same place, her pose changes', 'the same woman indoors, her pose changes')
    t = t.replace('completely different location, different room, different background, ', '')
    head, _, rest = t.partition('\n')
    return f'{head}\n{_PRIVATE_LINE}\n{rest}'


def parse_ctx(raw) -> dict:
    try:
        d = json.loads(raw) if isinstance(raw, str) and raw else {}
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def dump_ctx(location: str = '', outfit: str = '', variant: str = '', zone: str = '', public: bool = False) -> str:
    d = {'location': location, 'outfit': outfit, 'variant': variant}
    if public:   # V3.116.88: a frame with people around — «Раздеть» moves her somewhere private
        d['public'] = True
    if zone in ZONES:   # V3.116.34: «Грудь» / «Попа» — the next «Раздеть» undresses that zone
        d['zone'] = zone
    return json.dumps(d, ensure_ascii=False)


def with_public(raw) -> str:
    """The same ctx, marked as taken with people around (V3.116.88)."""
    return json.dumps({**parse_ctx(raw), 'public': True}, ensure_ascii=False)


def zone_of(raw) -> str:
    z = parse_ctx(raw).get('zone')
    return z if z in ZONES else ''


def next_stage(current: int, nude: bool = False) -> int:
    """0 -> 1, 1 -> 2, 2 -> 2 (nothing left). An old nude frame without a stage counts as 2."""
    cur = 2 if nude else int(current or 0)
    return min(2, cur + 1)


def button(current: int, nude: bool = False) -> str:
    """UI contract: 'undress' at 0, 'undress_more' at 1, '' at 2."""
    cur = 2 if nude else int(current or 0)
    return {0: 'undress', 1: 'undress_more'}.get(cur, '')


# V3.116.34 (owner): the undress ladder follows the zone he looked at. «Грудь» then «Раздеть» takes her TOP off
# (a lace bra, then topless); «Попа» then «Раздеть» takes her BOTTOMS off (lace panties, then bare from behind);
# plain «Раздеть» is a NEW pose in her lingerie, then nude in that pose. The zone lives in Message.undress_ctx.
ZONES = ('chest', 'butt')
LACE_COLOURS = ('black', 'black', 'white', 'red', 'burgundy', 'beige')

# Plain «Раздеть», step 1: a different pose in the same place. No furniture is assumed: every pose works in a gym,
# a street, a kitchen or a bedroom.
UNDRESS_POSES = (
    'standing three-quarter turned to the camera, one hand in her hair, the other resting on her hip, weight on one leg',
    'standing with her back half turned to the camera, looking back over her shoulder, both hands on her hips',
    'standing facing the camera, stretching with both arms raised above her head, her back slightly arched',
    'standing side-on in profile, turning her face to the camera, one hand on her waist, the other on her thigh',
    'leaning her shoulder against the nearest wall, one knee bent, both arms relaxed along her body',
    'kneeling upright on the floor, both hands resting on her thighs, chest forward, chin slightly raised',
    'sitting on the nearest seat or edge, legs crossed, leaning back on both hands',
    'standing with her legs apart and her hands sliding down her own hips, head tilted, a slow teasing look',
    'kneeling side-on on the floor, sitting back on her heels, one hand in her hair and the other on her thigh, face turned to the camera',
    'bending forward toward the camera with both hands on her knees, looking up into the lens',
    'sitting on the floor with one leg folded under her and the other knee raised, one hand on the floor behind her, face to the camera',
)
POSE_CAMERA = ('a new shot of the same moment seen from about two metres away at eye level, '
               'her whole body from head to knees in the frame')
# the bra / panties are the one change of a zone step, so «new outfit» is not in this list
ZONE_NEGATIVE = ('Avoid: completely different location, different room, different background, different pose, '
                 'turning around, a different camera angle, ' + seedream_prompt.UNIFIED_NEGATIVE)
SAME_POSE = ('same person, same face, same hair, same body, the SAME POSE, same camera angle, same framing, same '
             'location, same lighting as the reference photo')

_ZONE_STEPS = {
    ('chest', 1): ('she has taken her top off: the top (or the upper part of her dress) is gone, now she wears only a '
                   '{lace} lace bra on her upper body, bare shoulders, bare arms and bare belly; everything below her '
                   'waist stays exactly as in the reference'),
    ('chest', 2): ('she has taken her bra off too: topless, bare breasts and nipples, nothing on her upper body; '
                   'everything below her waist stays exactly as in the reference'),
    ('butt', 1): ('seen from behind, she has taken her bottoms off: her trousers, leggings, shorts or skirt are gone '
                  '(a dress is pulled up above her waist), now she wears {lace} lace panties on her bare hips and '
                  'buttocks, bare legs; her top stays on exactly as in the reference'),
    ('butt', 2): ('seen from behind, she has taken her panties off too: bare buttocks and bare hips, nude from the '
                  'waist down, glancing back over her shoulder; her top stays exactly as in the reference'),
}


def zone_prompt(zone: str, stage: int, *, location: str = '', outfit: str = '', mood: str | None = None,
                rng: random.Random | None = None) -> str:
    """«Раздеть» after «Грудь» / «Попа»: the same frame, the same pose; only that zone loses one layer per step."""
    rng = rng or random
    zone = zone if zone in ZONES else 'chest'
    step = 2 if int(stage or 0) >= 2 else 1
    act = _ZONE_STEPS[(zone, step)].format(lace=rng.choice(LACE_COLOURS))
    chest = zone == 'chest'
    # V3.116.40: on the chest steps her body stays put and only her hands move (random job on her own breasts)
    same = SAME_POSE.replace('the SAME POSE', 'the same body position') if chest else SAME_POSE
    body = f'{act}, {_place(location)}, {same}, {NO_LIMBS}'
    tail = ''
    if mood is not None:
        from services import mood_visual as _mv
        body = f'{_mv.strip_calm(body)}, {_mv.face_only(mood)}'
        tail = f'\nAlso avoid: {_mv.ANATOMY_GUARD}'
    if chest:
        body += '\n' + chest_hands('bra' if step == 1 else 'bare', rng)
    body += tail
    if step == 1:
        body += ('\nShe is NOT naked yet: ' + ('no bare breasts, no bare nipples.' if zone == 'chest'
                                                else 'no bare buttocks, no genitals.'))
    neg = ZONE_NEGATIVE.replace('different pose, ', 'a different body position, ') if chest else ZONE_NEGATIVE
    return seedream_prompt.finalize(
        'EDIT THE REFERENCE PHOTO, keep everything except what is named below. Adult woman, 25+.\n'
        f'{body}\n{neg}')


def lingerie_prompt(*, location: str = '', outfit: str = '', mood: str | None = None,
                    rng: random.Random | None = None) -> str:
    """Plain «Раздеть», step 1: a NEW pose in the same place, her clothes off, a matching lace set on."""
    rng = rng or random
    lace = rng.choice(LACE_COLOURS)
    pose = rng.choice(UNDRESS_POSES)
    wear = (f'her clothes ({outfit.strip().rstrip(".")}) are off' if (outfit or '').strip()
            else 'her clothes from the reference are off')
    body = (f'{wear}, now she wears only a matching {lace} lace bra and lace panties, bare belly, bare legs; '
            f'NEW POSE: {pose}; {POSE_CAMERA}; {_place(location)}, same lighting, same person, same face, same hair, '
            f'same body, {NO_LIMBS}')
    if mood is not None:
        from services import mood_visual as _mv
        body = f'{_mv.strip_calm(body)}, {_mv.face_only(mood)}'
        body += f'\nAlso avoid: {_mv.ANATOMY_GUARD}'
    body += '\nShe is NOT naked yet: no bare breasts, no bare nipples, no genitals.'
    return seedream_prompt.finalize(
        'EDIT THE REFERENCE PHOTO: the same woman in the same place, her pose changes. Adult woman, 25+.\n'
        f'{body}\nAvoid: completely different location, different room, different background, '
        + seedream_prompt.UNIFIED_NEGATIVE)


# Her line under a zone frame (the world caption still wins inside a fantasy world).
ZONE_LINES = {
    ('chest', 1): ('кофточку сняла… дальше сам решай 🙈', 'верх долой — нравится кружево? 😏', 'вот так, только лифчик 🔥'),
    ('chest', 2): ('и лифчик тоже… смотри 🙈🔥', 'вся грудь твоя, милый 😏', 'сняла до конца, только тебе 🤫'),
    ('butt', 1): ('низ сняла… трусики остались 😏', 'вот так сзади нравится? 🙈', 'осталось только кружево 🔥'),
    ('butt', 2): ('и трусики тоже… 🙈🔥', 'вся попа твоя 😏', 'без ничего сзади — только тебе 🤫'),
    ('lingerie', 1): ('переставилась и разделась до белья 🙈', 'бельё для тебя выбирала 😏', 'вот так, в одном кружеве 🔥'),
}


def zone_line(zone: str, stage: int, rng: random.Random | None = None) -> str:
    rng = rng or random
    lines = ZONE_LINES.get((zone, 2 if int(stage or 0) >= 2 else 1))
    return rng.choice(lines) if lines else ''

"""V3.116.41 (owner: «Все фото сзади сделай разные позиции»): every photo of her from behind takes its own position.

Each position names what her body does and what BOTH hands do (so the engine draws two hands only) and keeps her face
visible over her shoulder or in profile (so she stays herself). Furniture is always «the nearest …»; a forest, a beach,
a park and a street lose the positions that need it, a car and a bath have their own, and the bed set is used only where the place of
the frame has a bed (services/place_fit.py). A position never repeats within her last few rear photos (per heroine).
"""
from __future__ import annotations

import random
import re
from collections import deque

from services import place_fit

# the auto rear shot (body_fx.rear_apply) — any place, dressed as the frame says
ANY = (
    ('walk', 'she walks away from the camera mid-step and glances back over her shoulder, both arms relaxed and '
             'swinging naturally at her sides; her whole figure from head to feet in the frame'),
    ('hip', 'she stands with her back three-quarters to the camera, her weight on one leg so her hip curves out, one '
            'hand resting on her hip and the other arm relaxed along her side, looking back over her shoulder; head '
            'to knees in the frame'),
    ('lean', 'she is bent forward over the nearest table, desk, counter or railing, her upper body low over it and '
             'both forearms resting flat on its top, her back arched and her hips pushed back toward the camera, '
             'looking back over her shoulder; head to knees in the frame'),
    ('wall', 'she stands close to the nearest wall or window with both palms flat on it at shoulder height, her back '
             'arched, her face turned back over her shoulder; head to knees in the frame'),
    ('reach', 'she stands on tiptoe and stretches both arms up above her head, her back long and arched, her face '
              'turned in profile back toward the camera; her whole figure from her raised hands to her feet in the frame'),
    ('bend', 'she is bent forward at the waist, her upper body leaning low toward the floor, legs straight, both hands '
             'resting on her knees, and she looks back over her shoulder; her whole figure from head to feet in the '
             'frame'),
    ('knee', 'she kneels with one knee on the nearest chair, bench or sofa seat and keeps the other foot on the floor, '
             'one hand on the backrest and the other hand on her hip, looking back over her shoulder; head to knees '
             'in the frame'),
    ('thumbs', 'she stands with her feet apart, both thumbs hooked into the waistband or hem at her hips, looking back '
               'over her shoulder with a teasing smile; head to knees in the frame'),
    ('hair', 'she stands with her back to the camera, both hands lifting her hair up off her neck, her face turned in '
             'profile over her shoulder; head to knees in the frame'),
    ('side', 'she stands side-on with her back arched, one palm on the nearest wall and the other hand smoothing her '
             'clothes over her butt, her face turned to the camera; head to knees in the frame'),
    ('step', 'she steps up onto the nearest step, kerb or low ledge, one foot higher than the other, one hand on the '
             'nearest railing or wall and the other arm relaxed at her side, glancing back over her shoulder; her '
             'whole figure from head to feet in the frame'),
    ('squat', 'she squats down low on her heels with her back to the camera, both hands resting on her knees, looking '
              'back over her shoulder; her whole figure from head to feet in the frame'),
    ('arms_wall', 'she stands with her back to the camera, both forearms resting on the nearest wall above her head, '
                  'her back arched, her face turned in profile over her shoulder; her whole figure from her raised '
                  'hands to her knees in the frame'),
)
# only where the frame is already in her bedroom / a hotel room (the bed is there)
BED = (
    ('stomach', 'she lies on her stomach across the bed, resting on both forearms with her hands together under '
                'her chin, her feet up and crossed behind her, '
                'looking back over her shoulder at the camera; her whole figure in the frame'),
    ('fours', 'she is on all fours on the bed, her back arched, both palms flat on the sheets, looking back over her '
              'shoulder at the camera; head to knees in the frame'),
    ('heels', 'she kneels upright on the bed with her back to the camera, sitting back on her heels, both hands in her '
              'hair, her face turned in profile over her shoulder; head to knees in the frame'),
    ('side_bed', 'she lies on her side on the bed with her back to the camera, her top knee drawn forward, her head '
                 'resting on one hand and the other hand on her hip, looking back over her shoulder; her whole '
                 'figure in the frame'),
    ('rug', 'she kneels on a soft rug beside the bed with her back to the camera, sitting back on her heels, both hands '
            'resting on her thighs, looking back over her shoulder; her whole figure in the frame'),
    ('rug_side', 'she sits on a soft rug beside the bed half turned away from the camera with her legs folded to one '
                 'side, one hand on the rug and the other on her hip, looking back over her shoulder; her whole figure '
                 'in the frame'),
)
# V3.116.78 (owner: «В лесу кровать»): a car and a bath have their own; nature has no tables and walls
CAR = (
    ('car_knee', 'she kneels on the car seat turned toward its backrest, both hands holding the headrest, looking back '
                 'over her shoulder at the camera; head to knees in the frame'),
    ('car_door', 'she stands by the open door of the car with her back to the camera, one hand on the roof and the other '
                 'on the door, looking back over her shoulder; head to knees in the frame'),
)
BATH = (
    ('bath_rim', 'she kneels in the bath with her back to the camera, both hands holding its rim, looking back over '
                 'her shoulder; head to hips in the frame'),
    ('bath_hair', 'she stands in the bath with her back to the camera, both hands lifting her wet hair, her face turned '
                  'in profile over her shoulder; head to knees in the frame'),
    ('bath_seat', 'she sits on the rim of the bath with her back to the camera, one hand on the rim and the other on '
                  'her thigh, looking back over her shoulder; head to hips in the frame'),
)
_NOT_THERE = {
    'wild': ('lean', 'wall', 'side', 'step', 'knee', 'arms_wall'),
    'green': ('lean', 'wall', 'side', 'arms_wall'),
    'shower': ('walk', 'lean', 'knee', 'step', 'side'),
    'street': ('lean', 'knee'),      # V3.116.87: no table and no chair on a crosswalk
}
_NOT_THERE_CLOSE = {'wild': ('lean', 'wall', 'knee'), 'green': ('lean', 'wall'), 'shower': ('lean', 'knee'),
                    'car': ('lean', 'bend', 'wall', 'hip'), 'bath': ('lean', 'knee', 'wall'),
                    'street': ('lean', 'knee')}


def rear_pool(text: str):
    """The auto rear shot for the place of this frame.
    V3.116.49: in a world the WORLD PLACE line alone decides (a «hotel room» in the world's list put her on all fours
    on a bed in the living room).
    V3.116.78: outside a world too only the place lines decide — the word «boudoir» in the 18+ rules put a bed in a
    forest."""
    place = place_fit.place_of(text)
    where = place_fit.kind(place)
    if where == 'car':
        return CAR
    if where == 'bath':
        return BATH
    pool = tuple(x for x in ANY if x[0] not in _NOT_THERE.get(where, ()))
    return pool + BED if place_fit.has_bed(place) else pool


# «Попа» close-up (undress_stages.closeup_prompt): mid-back to thighs, same place; (tag, body, hands)
CLOSE = (
    ('hip', 'standing with her weight on one leg so her hip curves out',
            'one hand rests on her hip and the other on her thigh'),
    ('lean', 'leaning forward with both forearms on the nearest table, counter or railing, her back arched and her '
             'hips pushed back', 'both forearms rest flat on the surface in front of her'),
    ('grab', 'standing with her back arched', 'one hand squeezes one of her own buttocks and the other rests '
                                                      'on her hip'),
    ('bend', 'bending forward from her hips with straight legs', 'both hands rest on her knees'),
    ('knee', 'kneeling with one knee on the nearest seat, the other foot on the floor',
             'one hand holds the backrest and the other rests on her hip'),
    ('wall', 'standing close to the nearest wall with her back deeply arched',
             'both palms lie flat on the wall at shoulder height'),
    ('hair', 'standing tall with her back arched', 'both hands lift her hair up off her neck'),
    ('palms', 'standing with her back arched and her weight on one leg',
              'both hands rest on her own buttocks, fingers spread'),
    ('thumbs', 'standing with her feet apart', 'both thumbs are hooked into her waistband at her hips, '
                                                           'tugging it a little lower'),
)
_CLOSE_NUDE_SKIP = ('thumbs',)     # a bare frame has no waistband

# the strip game's paid butt final: (tag, what she does) — her lower clothes are pulled down, the CLOTHES line says how
GAME = (
    ('stand', 'she stands up beside her seat and turns her back to him, one hand on her hip and the other resting on '
              'her thigh'),
    ('table', 'she stands up and leans forward with both palms flat on the low table between them, her back arched and '
              'her hips pushed back'),
    ('kneel', 'she kneels on her seat with her back to him, sitting up tall, both hands resting on her thighs'),
    ('palms', 'she stands up beside her seat and turns her back to him, both hands resting on her own bare buttocks'),
)

KEEP = 4                     # a position does not come back within her last KEEP rear photos
_LAST: dict = {}


def pick(pool, key=None, rng: random.Random | None = None):
    """One entry of ``pool`` she has not taken in her last ``KEEP`` rear photos (``key`` = (telegram_id, character_id)
    or any hashable; no key — plain random)."""
    rng = rng or random
    pool = tuple(pool)
    if key is None:
        return rng.choice(pool)
    seen = _LAST.get(key)
    if seen is None:
        seen = _LAST[key] = deque(maxlen=KEEP)
        if len(_LAST) > 5000:                    # a long-running process never grows without bound
            _LAST.pop(next(iter(_LAST)))
    fresh = [p for p in pool if p[0] not in seen] or list(pool)
    out = rng.choice(fresh)
    seen.append(out[0])
    return out


def close_pool(nude: bool, place: str = ''):
    skip = _NOT_THERE_CLOSE.get(place_fit.kind(place), ()) if place else ()
    return tuple(p for p in CLOSE if p[0] not in skip and not (nude and p[0] in _CLOSE_NUDE_SKIP))


def hands_line(hands: str) -> str:
    return (f'HANDS: {hands} — two hands in total, each with five natural fingers, attached to her own arms and fully '
            'inside the frame.')

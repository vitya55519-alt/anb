"""V3.116.9: «👁️ Кадр от 1-го лица (POV)» — an intimate photo through HIS eyes, one woman in the frame.

Seedream keeps the reference face and one body well, but two people in close contact come out with merged
limbs. So every intimate POV frame is solo: the camera is his eyes, he is never drawn.

``POV`` is set for one photo turn (the Fantasy button, or a photo request typed in «Без цензуры»);
``seedream_prompt.finalize`` calls ``build_pov_image_prompt`` and adds ``POV_NEGATIVE``.
"""
from __future__ import annotations

import contextvars
import re

POV: contextvars.ContextVar[dict | None] = contextvars.ContextVar('pov_photo', default=None)
# the Mini App sent pov_mode: true for this turn (the Fantasy button)
BUTTON: contextvars.ContextVar[bool] = contextvars.ContextVar('pov_button', default=False)
# frames that are private already (main.py marks these PRIVATE_SCENE); anything else becomes 'personal' in 18+
PRIVATE_SCENES = frozenset({'personal', 'lingerie', 'private_fashion', 'nude', 'tease', 'topless', 'shower', 'bath',
                            'bedroom_intimate', 'morning_nude', 'changing_room'})

CAMERA = ("first-person POV shot from viewer's perspective looking down at her, intimate medium close-up, "
          "looking straight up into the camera lens with intense eye contact, solo female subject only")
NUDE = 'completely nude, bare breasts, flushed warm skin, glistening sweat, natural body proportions'
DRESSED = ('wearing her current outfit or delicate lace lingerie, no full nudity, '
           'flushed warm skin, natural body proportions')
MOOD_FACE = {
    'aroused': 'sultry half-lidded bedroom eyes, slightly parted lips, breathy aroused expression, '
               'a warm glow on her chest',
    'happy': 'playful affectionate smile, biting lower lip, sparkling eyes looking up at camera',
    'offended': 'reluctant pouty lips, furrowed eyebrows, annoyed glare up at camera, '
                'arms relaxed, the body not covered by hands',
    'angry': 'reluctant pouty lips, furrowed eyebrows, annoyed glare up at camera, '
             'arms relaxed, the body not covered by hands',
    'calm': 'soft warm gaze up at the camera, relaxed lips, a faint inviting smile',
}
NEUTRAL_PLACE = 'a neutral intimate bedroom interior with soft warm evening light, blurred background'
POV_NEGATIVE = ('two people, man in frame, male body, male torso, extra hands, extra limbs, merged bodies, '
                'distorted face, missing neck, chin hidden behind chest, cropped eyes, '
                # V3.116.14: the kneeling POV came out as a selfie — an arm stretched to the lens on top of two hands on the thighs
                'selfie, selfie arm, arm extended toward the camera, outstretched arm reaching to the lens, holding a phone, '
                'third arm, three arms, three hands')
# V3.116.14: the viewer holds the camera — without this line the engine drew her own selfie arm as a third arm
ARMS = ('ARMS: exactly two arms and two hands, both attached to her shoulders and placed only where the pose says; '
        'NOT a selfie — neither arm reaches toward the camera, she holds nothing up to the lens, the viewer holds the camera.')
# lines that would put a second person, a full-body pose or a selfie arm into the frame
_DROP = ('CAMERA/POSE:', 'POSE NOTE:', 'FULL-BODY FRAME', 'POSE:', 'SHOT TYPE:', 'FRAMING:',
         # V3.116.14: a second hand gesture / a raised arm fights the POV pose and turns into a third arm
         'POSE AND EMOTION', 'HANDS: both hands are fully inside the frame')
_HAND_BUSY = re.compile(r'(?i)[;,]?\s*her hands are busy[^.\n]*')
_WITH_HIM = re.compile(r'(?i)\b(?:with (?:him|her (?:boyfriend|husband|man))|couple|two people|his (?:hand|hands|body))\b')
# V3.116.42: an act frame with him — sentences that keep her «completely alone» would fight the pose
_ALONE = re.compile(r'(?i)[^.\n]*\b(?:completely alone|alone in the (?:frame|room)|nobody else|nobody but her|'
                    r'no other (?:person|people)|solo female)\b[^.\n]*\.?')
ACT_FACE = 'dewy glowing skin, heavy-lidded eyes full of desire under long lashes, a warm glow on her chest'
ACT_PLACE = 'a bedroom with a wide bed and rumpled white sheets, soft warm evening light'
HER_ARMS = ('HER ARMS: exactly two arms and two hands, both attached to her shoulders and placed only where the pose '
            'says; NOT a selfie — the viewer\'s own eyes are the camera.\n'
            'ANATOMY: her two arms and his two hands, nothing more; natural anatomy, five fingers on each hand.')
# the solo frame's own anatomy / hands lines count only her hands — the act frame has its own
_ACT_DROP = _DROP + ('ANATOMY:', 'HANDS:')


# V3.116.78 (owner: «в лесу кровать»): the acts and the lying pose are written for a bed; where the place of the frame
# has none (a forest camp, a hayloft) the bed words leave the pose
_UNBED = (
    ('she bends over the edge of the bed, resting on her forearms on the sheets', 'she bends forward, resting on her forearms'),
    (', both hands gripping the pillow, cheek on the pillow', ', resting on both forearms, cheek turned'),
    (' gripping the sheets at her sides', ' resting at her sides'),
    (' gripping the sheet', ' resting at her side'),
    (' on the sheets beside her waist', ' beside her waist'),
    (' on the pillow', ''),
    (' on pillow', ''),
    (' at the edge of the bed', ''),
    (' on the edge of the bed', ''),
    (' on the bed', ''),
    (' on bed', ''),
)
# the photo's own place lines — the POV head names its own place, a second one only argues with it
_OWN_PLACE = ('SCENE:', 'PLACE LOCK:', 'PRIVATE PLACE OVERRIDE:')


def _fit_to_place(pose: str, base: str, scene: dict, world_place: bool, default: str) -> tuple[str, list[str]]:
    """(pose that fits the place of the frame, base prompt lines without the clashing ones)."""
    from services import place_fit
    place = place_fit.place_of(base) if world_place else (scene.get('place') or default)
    lines = (base or '').split('\n')
    if not world_place:
        lines = [l.replace('the place the SCENE or Location line names', 'the place the PLACE line names')
                 for l in lines if not l.startswith(_OWN_PLACE)]
    if place_fit.has_bed(place):
        return pose, [l for l in lines if not l.startswith('NO BEDDING:')]
    for old, new in _UNBED:
        pose = pose.replace(old, new)
    if place_fit.kind(place) in ('wild', 'green'):
        pose = pose.replace(' on the floor', ' on the ground')
    return pose, lines


def is_act(ctx: dict | None) -> bool:
    """This POV frame shows the act with him: an 18+ nude frame whose scene found an act."""
    return bool(ctx and ctx.get('nude') and (ctx.get('scene') or {}).get('act'))


def negative(ctx: dict | None) -> str:
    if is_act(ctx):
        from services import scene_photo
        return scene_photo.ACT_NEGATIVE
    return POV_NEGATIVE


def build_act_prompt(base: str = '', *, scene: dict, world_place: str = '') -> str:
    """V3.116.42 (owner: «вот так я хотел фантазию от первого лица»): the act through his eyes — his body at
    the edges of the frame, his face never."""
    from services import scene_photo
    act, base_lines = _fit_to_place(scene['act'], base, scene, bool(world_place), ACT_PLACE)
    head = (f"POV CAMERA (his eyes; overrides every pose, selfie and framing line): {act}.\n"
            f'EXPRESSION: {ACT_FACE}.\n'
            f"BODY: {scene.get('body') or NUDE}.\n"
            f'{scene_photo.HIS_BODY}\n' + HER_ARMS)
    if not world_place:
        head += f"\nPLACE: {scene.get('place') or ACT_PLACE}."
    lines = []
    for l in base_lines:
        if l.startswith(_ACT_DROP) or _WITH_HIM.search(l):
            continue
        l = ' '.join(_ALONE.sub('', _HAND_BUSY.sub('', l)).split())
        if l and not l.endswith(':'):
            lines.append(l)
    return head + ('\n' + '\n'.join(lines) if lines else '')


def wanted(flag: bool = False, *, uncensored: bool = False, photo_request: bool = False) -> bool:
    """The button always; a typed photo request only in «Без цензуры»."""
    return bool(flag or (uncensored and photo_request))


def build_pov_image_prompt(base: str = '', *, nude: bool = False, mood: str = '', world_place: str = '',
                           scene: dict | None = None) -> str:
    """The POV head + the base prompt without its own camera / pose lines.

    V3.116.12: ``scene`` (services/scene_photo.build_dynamic_scene_image_prompt) puts the pose, clothing and
    place happening in the chat right now in place of the static camera / body / place lines."""
    face = MOOD_FACE.get((mood or '').strip().lower(), MOOD_FACE['calm'])
    if (mood or '').strip().lower() in ('aroused', 'happy', 'calm', ''):
        # V3.116.35 (owner: «эмоция с губами одна и та же»): a fresh face of her mood on every POV frame
        try:
            from services import mood_visual as _mvf
            face = f'{_mvf.face(mood)}, looking up into the camera through long lashes'
        except Exception:
            pass
    scene = scene or {}
    camera = (f"{scene['pose']}, solo female subject only" if scene.get('pose') else CAMERA)
    camera, base_lines = _fit_to_place(camera, base, scene, bool(world_place), NEUTRAL_PLACE)
    if scene:
        body = scene.get('body') if nude else (scene.get('dressed') or DRESSED)
    else:
        body = NUDE if nude else DRESSED
    head = (f'POV CAMERA (overrides every pose, selfie and framing line): {camera}.\n'
            f'EXPRESSION: {face}.\n'
            f'BODY: {body}.\n'
            'NO MAN IN FRAME: the viewer is the camera; no male body, hands, torso or second person anywhere.\n'
            + ARMS)
    if not world_place:
        head += f"\nPLACE: {scene.get('place') or NEUTRAL_PLACE}."
    lines = [_HAND_BUSY.sub('', l) for l in base_lines if not l.startswith(_DROP) and not _WITH_HIM.search(l)]
    return head + ('\n' + '\n'.join(lines) if lines else '')


def apply(prompt: str, ctx: dict, *, world_place: bool = False) -> str:
    """finalize() step: the prompt gets the POV head; the negative is added by the caller."""
    if not ctx or not prompt or prompt.lstrip().startswith(('EDIT THE REFERENCE', 'POV CAMERA')):
        return prompt
    pos, sep, avoid = prompt.partition('\nAvoid')
    if is_act(ctx):
        return build_act_prompt(pos, scene=ctx['scene'], world_place=world_place) + (sep + avoid if sep else '')
    return build_pov_image_prompt(pos, nude=bool(ctx.get('nude')), mood=str(ctx.get('mood') or ''),
                                  world_place=world_place, scene=ctx.get('scene')) + (sep + avoid if sep else '')

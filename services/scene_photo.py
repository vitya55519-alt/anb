"""V3.116.12: a photo of the scene happening in the chat right now (dynamic POV + anti-repeat).

The POV frame (button «👁️ Кадр от 1-го лица (POV)» or a typed request in «Без цензуры 18+») used to be one
static template, and identical prompts came back from the cache. Now:

* ``build_dynamic_scene_image_prompt`` reads the last 3 messages, ``active_scene_state``, the world place,
  her outfit and mood, and turns her current action into solo-composition POV tags (``POSES`` map,
  else a short LLM extractor, ≤25 English words);
* every such frame gets a fresh random ``seed`` (``SCENE_SEED``) and never takes a cached / pooled picture.
"""
from __future__ import annotations

import contextvars
import logging
import os
import random
import re

logger = logging.getLogger(__name__)

# the random seed of this scene frame; 0 = an ordinary frame (cache and pool allowed)
SCENE_SEED: contextvars.ContextVar[int] = contextvars.ContextVar('scene_photo_seed', default=0)
SEED_MAX = 2_147_483_647
# SpicyAPI documents no seed field (an unknown field is a 400) — send it only when the env says the model takes it
SEND_SPICY_SEED_ENV = 'SPICYAPI_SEND_SEED'

POSE_KNEEL = ('first-person POV looking down at her kneeling on her knees, looking straight up into camera with sultry '
              'wet eyes and parted open lips, tousled hair, flushed warm skin, hands resting on thighs')
POSE_TOP = ('first-person POV looking up at her straddling and leaning forward over camera, arched back, hair falling '
            'over bare shoulders, intense passionate gaze')
POSE_BEHIND = ('first-person POV from behind, kneeling on all fours looking back over her shoulder at camera with '
               'parted lips and dewy glowing skin, arched lower back')
POSE_LYING = ('first-person POV looking down at her lying back on bed, head tilted back on pillow, flushed chest, '
              'half-lidded eyes looking up at viewer')
# order matters: all fours / behind is checked first because «на четвереньках» often comes with «колени»
POSES: list[tuple[str, re.Pattern]] = [
    ('behind', re.compile(r'(?i)(четверень|сзади|раком|прогнул\w* спин|doggy|from behind|all fours|бедра\w* к тебе спиной)')),
    ('kneel', re.compile(r'(?i)(на колен|на коленях|встал\w* на колени|опустил\w* на колени|минет|отсос|сосу|сосёт|'
                         r'сосет|в рот|губами обхват|облизыва\w* (?:его|член|головк)|blowjob|oral|kneel)')),
    ('top', re.compile(r'(?i)(сверху|наездниц|оседлал|оседлаю|верхом|сажусь на тебя|села на тебя|сяду на тебя|'
                       r'скачу на|riding|straddl|on top)')),
    ('lying', re.compile(r'(?i)(миссионер|лёжа|лежа|лежу на спине|легла на спину|ложусь на спину|раздвинул\w* ног|'
                         r'на спине|lying|missionary)')),
]
POSE_TAGS = {'behind': POSE_BEHIND, 'kneel': POSE_KNEEL, 'top': POSE_TOP, 'lying': POSE_LYING}

# V3.116.42 (owner, with a screenshot: «вот так я хотел фантазию от первого лица»): in «Без цензуры 18+» the act
# itself is the frame, seen through HIS eyes — his chest, belly, thighs and hands at the edges of the frame, his face
# never. Each act has a few compositions; every frame takes a random one. Her hands and his hands are always placed.
ACT_BED = 'a bedroom with a wide bed and rumpled white sheets, soft warm evening light'
ACTS: list[tuple[str, re.Pattern]] = [
    ('oral', re.compile(r'(?i)(минет|отсос|сосу\b|сосёт|сосет|сосать|взяла? (?:его )?в рот|беру (?:его )?в рот|в ротик|'
                        r'губами обхват|облизыва\w* (?:его|член|головк)|blowjob|blow job|\boral\b|suck)')),
    ('ride', re.compile(r'(?i)(скачу на|скачет на|скакать на|наездниц|оседлал|насаживаю|насадил|'
                        r'(?:сажусь|села|сяду|опускаюсь) на (?:тебя|него|твой член|член)|riding|cowgirl|ride you)')),
    ('behind', re.compile(r'(?i)(раком|по-собачьи|doggy|(?:бери|возьми|трахни|трахаешь|входишь|вошёл|вошел)\w* '
                          r'(?:меня )?сзади|сзади (?:в меня|меня трах|входишь)|from behind)')),
    ('missionary', re.compile(r'(?i)(миссионер|missionary|(?:войди|входи|войдёшь|войдешь|вошёл|вошел|входишь) в меня|'
                              r'раздвигаю (?:перед тобой )?ноги|раздвинула (?:перед тобой )?ноги|трахни меня|трахаешь меня|'
                              r'fuck me|inside me)')),
]
ACT_POSES: dict[str, tuple[str, ...]] = {
    'oral': (
        # the owner's screenshot
        'first-person POV of a man lying on his back on the bed, looking down along his own bare chest, belly and legs; '
        'she lies on her stomach on the bed between his thighs, propped on her elbows, her lower legs raised behind her '
        'with bare feet in the air; one hand wraps around his erect penis at her lips, her other hand rests on his '
        'thigh; her eyes look up at the viewer',
        'first-person POV of a man sitting on the edge of the bed, looking down past his bare chest at his thighs; she '
        'kneels on the floor between his knees, both hands on his thighs, her lips around his erect penis, her eyes '
        'looking up at the viewer',
        'first-person POV of a man lying on his back on the bed, looking down along his bare chest; she kneels beside '
        'his hips and leans over him, one hand holding her hair to one side, the other hand around his erect penis at '
        'her lips, her eyes on the viewer',
    ),
    'ride': (
        'first-person POV of a man lying on his back on the bed, looking up at her; she sits astride his hips, riding '
        'him, his bare belly at the bottom of the frame and his two hands on her waist; she leans back with both hands '
        'on his knees behind her, looking down at the viewer',
        'first-person POV of a man lying on his back on the bed, looking up at her; she sits astride him and leans '
        'forward, both hands flat on his bare chest at the bottom of the frame, her hair falling around her face, '
        'looking into the viewer\'s eyes',
        'first-person POV of a man lying on his back, looking down along his bare belly; she sits astride his hips '
        'facing away from him, her bare back and round hips toward the viewer, both hands on his knees, looking back '
        'over her shoulder at the viewer',
    ),
    'behind': (
        'first-person POV of a man kneeling behind her on the bed, looking down: she is on all fours in front of him, '
        'back arched, her round bare hips toward the viewer, his two hands holding her hips at the bottom of the frame; '
        'she looks back over her shoulder at the viewer',
        'first-person POV of a man standing behind her, looking down: she bends over the edge of the bed, resting on '
        'her forearms on the sheets, hips raised toward the viewer, his two hands on her waist; she looks back over '
        'her shoulder at the viewer',
        'first-person POV of a man kneeling behind her, looking down: she lies on her stomach with her hips slightly '
        'raised, both hands gripping the pillow, cheek on the pillow, looking back at the viewer; his two hands rest '
        'on the sheets beside her waist',
    ),
    'missionary': (
        'first-person POV of a man kneeling between her spread thighs, looking down at her: she lies on her back on '
        'the bed, knees bent and apart, his two hands holding her knees at the bottom of the frame, her arms resting '
        'above her head on the pillow, looking up at the viewer',
        'first-person POV of a man kneeling close to her, looking down: she lies on her back with her legs resting on '
        'his shoulders, his two hands holding her thighs, her hands gripping the sheets at her sides, looking up at '
        'the viewer',
        'first-person POV of a man standing at the edge of the bed, looking down: she lies on her back at the edge of '
        'the bed, his two hands on her hips, one of her hands on her breast and the other gripping the sheet, looking '
        'up at the viewer',
    ),
}
HIS_BODY = ('HIS BODY: only what his own eyes see — his bare chest, belly, thighs and his two hands where the pose says; '
            'his face and head stay outside the frame; exactly one man (the viewer) and one woman, nobody else.')
ACT_NEGATIVE = ('his face, his head, a second man, another woman, third person, extra penises, extra legs, extra hands, '
                'extra limbs, merged bodies, fused limbs, distorted face, missing neck, selfie, selfie arm, '
                'holding a phone, third arm, three arms, three hands')
# rollout: 'admin' (the owner checks the frames first), 'all' (every 18+ frame), 'off'
WITH_HIM_ENV = 'POV_WITH_HIM'

NUDE_TAGS = 'completely nude, bare breasts, glistening skin'
ROMANCE_TAGS = 'wearing her current outfit or lace lingerie, no full nudity'
# a garment named in the scene beats the nude tags
CLOTHING: list[tuple[re.Pattern, str]] = [
    (re.compile(r'(?i)(задрал\w* (?:плать|юбк)|подол|платье задран|юбк\w* задран)'),
     'lifted dress, exposed breasts, bare thighs'),
    (re.compile(r'(?i)(в чулках|чулк)'), 'only sheer stockings, bare breasts, glistening skin'),
    (re.compile(r'(?i)(спустил\w* бретел|бретельк|приспустил\w* (?:плать|топ|блуз))'),
     'dress straps slipped off shoulders, exposed breasts'),
    (re.compile(r'(?i)(расстегнул\w* (?:рубаш|блуз)|в твоей рубашке|рубашк\w* нараспашку)'),
     'unbuttoned shirt hanging open, bare breasts, bare thighs'),
    (re.compile(r'(?i)(в трусиках|трусики|отодвинул\w* трусик)'), 'only lace panties, bare breasts, glistening skin'),
    (re.compile(r'(?i)(в халат|халатик)'), 'silk robe falling open, bare breasts, bare thighs'),
    (re.compile(r'(?i)(в полотенц|полотенце)'), 'towel slipping off, bare shoulders, bare thighs'),
]
NEGATIVE = 'two people, man in frame, male body, extra hands, distorted face, missing neck'

# «покажи / скинь фото / хочу увидеть / сфоткай / покажи как ты это делаешь» — visualise the action
TRIGGER = re.compile(r'(?i)(покажи(?:сь)?\b|скинь\s+(?:фот|фотк|снимок|кадр)|хочу\s+(?:это\s+)?увидеть|'
                     r'сфоткай|сфотографируй|покажи\s+как\s+ты)')
MAX_WORDS = 25


def new_seed() -> int:
    return random.randint(1, SEED_MAX)


def start(seed: int | None = None) -> int:
    """Mark this turn as a live scene frame: fresh seed, no cache, no pool."""
    s = int(seed or new_seed())
    SCENE_SEED.set(s)
    return s


def active() -> bool:
    return bool(SCENE_SEED.get())


def spicy_seed_enabled() -> bool:
    return os.getenv(SEND_SPICY_SEED_ENV, '').strip().lower() in ('1', 'true', 'yes', 'on')


def triggered(text: str, *, uncensored: bool) -> bool:
    """A typed «покажи / скинь фото …» counts only in «Без цензуры 18+»."""
    return bool(uncensored and TRIGGER.search(text or ''))


def _texts(messages) -> list[str]:
    out = []
    for m in messages or []:
        c = m.get('content') if isinstance(m, dict) else getattr(m, 'content', m)
        c = str(c or '').strip()
        if c:
            out.append(c)
    return out[-3:]


def extract_pose(text: str) -> str:
    """The pose key from the Russian/English action; '' when nothing matches."""
    for key, rx in POSES:
        if rx.search(text or ''):
            return key
    return ''


def extract_act(text: str) -> str:
    """The act with him ('oral' / 'ride' / 'behind' / 'missionary'); '' when the line has none."""
    for key, rx in ACTS:
        if rx.search(text or ''):
            return key
    return ''


def act_pose(key: str, rng=None) -> str:
    return (rng or random).choice(ACT_POSES[key]) if key in ACT_POSES else ''


def with_him_allowed(telegram_id, is_admin: bool = False) -> bool:
    """Who gets the act frames with him: the env rollout switch (default: admins first)."""
    mode = (os.getenv(WITH_HIM_ENV, '') or 'admin').strip().lower()
    if mode in ('all', '1', 'on', 'true', 'yes'):
        return True
    if mode == 'admin':
        return bool(is_admin)
    return False


def clothing_tags(text: str) -> str:
    for rx, tags in CLOTHING:
        if rx.search(text or ''):
            return tags
    return ''


def location_background(world: dict | None) -> str:
    """The background prompt of the world's current place ('' outside place worlds)."""
    try:
        from services import my_world
        key = my_world.location_key(world)
        if not key:
            return ''
        places, _d = my_world.PLACE_WORLDS[world['world_id']]
        return str(places[key][2])
    except Exception:
        return ''


def _clip_words(text: str, n: int = MAX_WORDS) -> str:
    words = re.sub(r'[\r\n]+', ' ', text or '').replace('"', '').split()
    return ' '.join(words[:n]).strip(' .,;')


async def llm_pose(text: str) -> str:
    """Short English description of her current pose, hands, face and clothing (≤25 words); '' on failure."""
    if not (text or '').strip():
        return ''
    try:
        from services.llm_provider_service import generate_text
        res = await generate_text([
            {'role': 'system', 'content': (
                'You turn a roleplay line into image tags. Describe ONLY the woman: her current pose, hand position, '
                'facial expression and state of clothing, seen from the first-person POV of the viewer. One woman, '
                'no other person. English, at most 25 words, comma-separated tags, no sentences, no names.')},
            {'role': 'user', 'content': text[-900:]},
        ], max_tokens=80, temperature=0.4, purpose='scene_pose')
        out = _clip_words(getattr(res, 'text', '') or '')
        if re.search(r'(?i)\b(?:man|men|he|his|him|boy|girl|child|teen|school)\b', out):
            return ''
        return out
    except Exception:
        logger.debug('scene pose extractor failed', exc_info=True)
        return ''


def build_dynamic_scene_image_prompt(messages, scene_state: str = '', world: dict | None = None,
                                     outfit: str = '', mood: str = '', uncensored: bool = False,
                                     llm_tags: str = '', with_him: bool = False) -> dict:
    """The scene head for this frame.

    Returns ``{'pose', 'pose_key', 'body', 'place', 'negative', 'lines'}``; ``lines`` is the text block that
    ``pov_photo.apply`` puts into the prompt (it replaces the static camera/body lines).
    """
    texts = _texts(messages)
    joined = ' \n'.join(texts + ([scene_state] if scene_state else []))
    # her latest action wins: look at the newest message first, then the older ones and the scene summary
    key = ''
    for t in reversed(texts):
        key = extract_pose(t)
        if key:
            break
    if not key and scene_state:
        key = extract_pose(scene_state)
    pose = POSE_TAGS.get(key) or (f'first-person POV, {llm_tags}' if llm_tags else '')
    clothes = clothing_tags(joined)
    if uncensored:
        body = clothes or NUDE_TAGS
    else:
        body = (f'wearing {outfit}, no full nudity' if outfit else ROMANCE_TAGS)
    place = location_background(world)
    # V3.116.42: the act with him (18+ only, rollout-gated by the caller) — the newest line first
    act_key = ''
    if uncensored and with_him:
        for t in reversed(texts):
            act_key = extract_act(t)
            if act_key:
                break
        if not act_key and scene_state:
            act_key = extract_act(scene_state)
    act = act_pose(act_key)
    lines = []
    if pose:
        lines.append(f'SCENE POSE (from the chat, solo female subject only): {pose}.')
    lines.append(f'SCENE BODY: {body}.')
    if place:
        lines.append(f'SCENE PLACE: {place}.')
    if mood:
        lines.append(f'SCENE MOOD: {mood}.')
    return {'pose': pose, 'pose_key': key, 'body': body, 'place': place, 'negative': NEGATIVE,
            'dressed': (f'wearing {outfit}, no full nudity' if outfit else ROMANCE_TAGS),
            'act': act, 'act_key': act_key,
            'lines': '\n'.join(lines)}


def needs_llm(messages, scene_state: str = '') -> bool:
    texts = _texts(messages)
    return not any(extract_pose(t) for t in texts + ([scene_state] if scene_state else []))


async def prepare(uid: int, telegram_id: int, character_id: str, text: str = '', *, uncensored: bool = False,
                  mood: str = '', with_him: bool = False) -> dict:
    """Everything the chat knows right now → the scene dict for ``pov_photo`` (+ a fresh seed for this turn)."""
    import asyncio
    start()
    msgs: list = []
    state = ''
    world = None
    try:
        from services.memory_service import get_recent_messages
        msgs = _texts(await asyncio.to_thread(get_recent_messages, uid, character_id, 3))
    except Exception:
        logger.debug('scene photo: recent messages failed', exc_info=True)
    if text and (not msgs or msgs[-1].strip() != text.strip()):
        msgs = (msgs + [text])[-3:]
    try:
        from services import scene_memory
        state = await asyncio.to_thread(scene_memory.get_state, uid, character_id)
    except Exception:
        pass
    try:
        from services import my_world
        world = await asyncio.to_thread(my_world.get_world, telegram_id, character_id)
    except Exception:
        pass
    outfit = ''
    try:
        from services import my_world as _mw
        outfit = str((_mw.OVERRIDE.get() or {}).get('outfit') or '')
    except Exception:
        pass
    tags = ''
    if needs_llm(msgs, state) and not (uncensored and with_him and any(extract_act(m) for m in msgs + [state])):
        tags = await llm_pose(' \n'.join(msgs[-2:] + ([state] if state else [])))
    return build_dynamic_scene_image_prompt(msgs, state, world, outfit, mood, uncensored, llm_tags=tags,
                                            with_him=with_him)

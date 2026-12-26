"""V3.73.9: the last gate before a prompt leaves for Seedream 4.5 (fal or SpicyAPI).

1. English only: Russian wardrobe/location/story words become short English tags, names are
   transliterated, anything left is dropped, so the request never contains Cyrillic.
2. Framing: a waist-up / medium shot never names legs, stockings, garters or shoes (the model folds
   them behind the head); a full-body shot is told to stand upright or sit naturally.
3. One strengthened negative on every generation.
The function is idempotent and never raises."""
from __future__ import annotations

import re

CYR = re.compile(r'[а-яА-ЯёЁ]')

UNIFIED_NEGATIVE = (
    'contorted body, twisted torso, legs behind head, impossible pose, extra limbs, extra arms, extra hands, '
    'three arms, three hands, extra legs, extra fingers, mutated hands, deformed anatomy, fused limbs, '
    'awkward posture, bad proportions, flat chest, small breasts, uneven breasts, '
    'cropped hand, hand cut off by the frame edge, hand out of frame, missing hand, hand without wrist, '
    'floating hand, hand growing out of the hip, distorted hands, malformed fingers, long fingers, '
    'wrong number of fingers, bad wrist, stretched forearm, arm too long'
)
# V3.116.28 («убери уже 3 руки»): a pose that already places both hands gets no extra «free hand rests on the hip» —
# that third hand action is how the frame grew a third arm
HANDS_POSE_LINE = ('HANDS: both hands do exactly what the pose says and nothing else — two hands in total, each with five '
                   'natural fingers, a visible wrist and a normal forearm, attached to its own arm and fully inside the '
                   'frame.')
_POSE_LINE = re.compile(r'^(?:POSE|CAMERA/POSE|SHOT POSE|POSE NOTE)[^\n]*', re.M)
_BOTH_HANDS = re.compile(r'\b(?:both hands|both arms|(?:her |his )?hands (?:on|in|behind|resting|sliding|pressing|'
                         r'cupping|above|over|clasped|together)|arms (?:pressing|crossed|above|behind|around|raised)|'
                         r'one hand\b[^.;\n]*\bthe other)', re.I)


def pose_spends_hands(text: str) -> bool:
    return any(_BOTH_HANDS.search(m.group(0)) for m in _POSE_LINE.finditer(text or ''))


# V3.75.3: «что с руками» — a raised hand was cut by the image edge and the other grew out of the hip.
HANDS_LINE = ('HANDS: both hands are fully inside the frame with five natural fingers each, a visible wrist and a normal '
              'forearm; the free hand rests visibly on a named place (hip, thigh or the furniture) and is attached to '
              'its own arm; when one arm is raised, leave clear space above so the raised hand and fingers are not '
              'cut by the image edge.')

# longest phrases first
_RU_EN = [
    ('свадебное платье', 'wedding dress'), ('чулки', 'stockings'), ('подвязк', 'garter'), ('каблуки', 'heels'),
    ('туфли', 'shoes'), ('платье', 'dress'), ('юбка', 'skirt'), ('юбку', 'skirt'), ('футболк', 't-shirt'),
    ('джинсы', 'jeans'), ('шорты', 'shorts'), ('свитер', 'sweater'), ('рубашк', 'shirt'), ('топ', 'top'),
    ('бельё', 'lingerie'), ('белье', 'lingerie'), ('купальник', 'swimsuit'), ('халат', 'robe'),
    ('чёрн', 'black'), ('черн', 'black'), ('бел', 'white'), ('красн', 'red'), ('син', 'blue'),
    ('зелён', 'green'), ('зелен', 'green'), ('розов', 'pink'), ('жёлт', 'yellow'), ('желт', 'yellow'),
    ('кафе', 'cafe'), ('кофе', 'coffee'), ('парк', 'park'), ('пляж', 'beach'), ('море', 'sea'),
    ('спальн', 'bedroom'), ('кухн', 'kitchen'), ('улиц', 'street'), ('офис', 'office'), ('дом', 'home'),
    ('ночь', 'night'), ('вечер', 'evening'), ('утр', 'morning'), ('окн', 'window'), ('цветы', 'flowers'),
    ('букет', 'bouquet'), ('кольц', 'ring'), ('свадьб', 'wedding'), ('зеркал', 'mirror'),
    ('она', 'she'), ('заскочила', 'stopped by'), ('за', 'for'), ('у', 'by'),
]
_TR = dict(zip('абвгдеёжзийклмнопрстуфхцчшщъыьэюя',
               ['a', 'b', 'v', 'g', 'd', 'e', 'yo', 'zh', 'z', 'i', 'y', 'k', 'l', 'm', 'n', 'o', 'p', 'r', 's',
                't', 'u', 'f', 'kh', 'ts', 'ch', 'sh', 'shch', '', 'y', '', 'e', 'yu', 'ya']))


def _translit(word: str) -> str:
    out = ''.join(_TR.get(c.lower(), c) for c in word)
    return out[:1].upper() + out[1:] if word[:1].isupper() else out


# V3.116.41 (owner: «убери из промта фотоаппарат»): «a camera on a small tripod», «the camera propped on a shelf», «a
# countdown timer», «a photographer's camera» made the engine draw the device itself — a tripod or a camera in the
# room. Every frame now names only the viewpoint (how far, how high); camera_free() rewrites what the banks, the
# scene lines and the LLM still write, right before the prompt goes to the engine. «facing the camera» / «looking at
# the camera» stay — that is where she looks, not an object in the room.
_CAMERA_DEVICE = (
    (r"\b(?:a |the )?photographer[’']s camera(?:\s*,|\s+or)?\s*", ''),
    (r',?\s*(?:or |and )?(?:set|taken) (?:by|with) a (?:countdown |self-)timer', ''),
    (r',?\s*\bor (?:set by )?a (?:countdown |self-)timer\b', ''),
    (r'\b(?:a )?(?:countdown |self-)timer\b', 'candid'),
    (r'\bself-timer\b', 'candid'),
    # «photo from a camera propped on the table beside the sofa», «the camera stood on the sink below the mirror edge
    # and not visible in the reflection», «her camera propped on a park bench» — the whole placement clause
    (r'\b(?:from |with )?(?:a|the|her) camera (?:is |was )?(?:propped|stood|standing|fixed|set|placed|resting)'
     r'(?: up)?(?: (?:on|at|against|by|nearby|in)\b[^,.;:\n]*)?', 'seen from a short distance'),
    (r'\b(?:the |a )?camera (?:stands|sits|is|was) (?:fixed )?(?:on|in) (?:a|the) (?:small |tall |low )?'
     r'(?:tripod|stand|shelf|chair|table)\b', 'seen from'),
    (r'\bfrom a camera on a (?:small |tall |low )?(?:tripod|stand|shelf)\b', 'from a short distance'),
    (r'\b(?:a )?camera on a (?:small |tall |low )?(?:tripod|stand|shelf)\b', 'viewpoint'),
    (r'\s*\b(?:from|on|with|fixed on) a (?:small |tall |low )?tripod\b', ''),
    (r'\b(?:a )?tripod\b', 'a short distance'),
    (r'\b(?:a |the )?propped camera\b', 'a short distance'),
    (r'\bcamera propped\b', 'viewpoint'),
    (r'\b(?:camera|propped) (?=(?:photo|shot|picture|snap)s?\b)', ''),
    # a story scene line can still arrive in Russian («её спальня, камера на штативе», «комната со штативом»)
    (r',?\s*(?:камер\w*|телефон\w*)\s+на\s+штатив\w*', ''),
    (r'\s*\bсо\s+штативом\s+и\s+', ' с '),
    (r',?\s*(?:со\s+|с\s+|на\s+)?штатив\w*', ''),
)
_CAMERA_TIDY = ((r'[ \t]{2,}', ' '), (r'\s+([,.;])', r'\1'), (r',\s*,', ','), (r'\(\s*\)', ''))


def camera_free(text: str) -> str:
    """The device leaves the prompt; only the viewpoint stays."""
    t = text or ''
    if not t:
        return t
    for pattern, repl in _CAMERA_DEVICE:
        t = re.sub(pattern, repl, t, flags=re.IGNORECASE)
    for pattern, repl in _CAMERA_TIDY:
        t = re.sub(pattern, repl, t)
    return t


def to_english(text: str) -> str:
    """No Cyrillic in the result. Dictionary stems first, capitalised leftovers (names) transliterated,
    other leftover words dropped."""
    if not text or not CYR.search(text):
        return text

    def word(m: re.Match) -> str:
        w = m.group(0)
        low = w.lower()
        for stem, en in _RU_EN:
            if low == stem or (len(stem) > 2 and low.startswith(stem)):
                return en
        return _translit(w) if w[:1].isupper() else ''
    t = re.sub(r'[а-яА-ЯёЁ]+', word, text)
    t = re.sub(r'[ \t]{2,}', ' ', t)
    t = re.sub(r'\s+([,.;:])', r'\1', t)
    t = re.sub(r'([,;])\s*([,;.])', r'\2', t)
    return t


_WAIST_UP = re.compile(r'waist-up|waist up|medium shot|chest up|from (?:the )?chest|from (?:the )?waist|'
                       r'bust shot|half-length|upper body|head and shoulders', re.I)
_FULL_BODY = re.compile(r'full-body|full body|head to toe|whole dress|full length', re.I)
_LOWER = re.compile(r'\b(?:stockings?|garters?|garter belt|heels?|high heels|shoes?|sandals?|boots?|sneakers?|'
                    r'pumps|legs?|thighs?|knees?|calves|feet|foot|barefoot|skirt hem|skirt bottom|thigh-highs?)\b', re.I)
# identity text and the negative stay untouched; every other line loses its lower-body clauses
_KEEP_LINES = ('Avoid', 'BODY IDENTITY')


def _crop_line(line: str) -> str:
    if line.startswith('ANATOMY:'):
        return re.sub(r'\bthighs?, ', '', line)
    head, sep, body = line.partition(':')
    if not sep:
        head, body = '', line
    parts = re.split(r'(?<=[,;.])\s+|\s+—\s+', body.strip())
    kept = [p for p in parts if not _LOWER.search(p)]
    if len(kept) == len(parts):
        return line
    if not kept:
        return ''
    t = ((head + ': ') if sep else '') + ' '.join(kept)
    return t.rstrip(' ,;') + ('.' if not t.rstrip(' ,;').endswith('.') else '')


def crop_lower_body(prompt: str) -> str:
    out = []
    for line in prompt.split('\n'):
        if line.startswith(_KEEP_LINES) or 'BODY IDENTITY' in line or not _LOWER.search(line):
            out.append(line)
        else:
            out.append(_crop_line(line))
    return '\n'.join(out)


FULL_BODY_LINE = 'FULL-BODY FRAME: full-body shot, standing upright or sitting naturally on a chair, two arms only, natural proportions.'


import contextvars as _cv
TRYON_OUTFIT: _cv.ContextVar = _cv.ContextVar('tryon_outfit', default='')
TRYON_DROP = ('SCENE:', 'SEASON/WEATHER:', 'PUBLIC DRESS CODE:', 'OUTFIT FIT:', 'BASE TIER', 'TIER EXCLUSIONS',
              'RELATIONSHIP VISUAL PROGRESSION:', 'CAMERA/POSE:', 'Mainstream general-audience', 'WARDROBE:',
              'OUTFIT PRIORITY:')   # V3.116.28: a gift garment line fought the try-on look


WORLD_PLACE_DROP = ('SCENE:', 'SEASON/WEATHER:', 'PUBLIC DRESS CODE:', 'SHOT PLACE:', 'PLACE:', 'PLACE FROM HER MESSAGE:',
                    'TIME SETTING:', 'PLACE LOCK:', 'PRIVATE PLACE OVERRIDE:')
# V3.116.46 (owner: «причёски на Мирру не подставляются в режиме Life»): photo_tags gives one long line
# «SETTING: … OUTFIT (…): … HAIRSTYLE (…): … LOCATION: …»; the SpicyAPI length cap trims the longest line from its
# tail, so on a long prompt the world outfit and his «💇 Причёска» pick were cut off. Each piece gets its own line.
_TAG_SPLIT = re.compile(r' (?=(?:OUTFIT \(|HAIRSTYLE \(|LOCATION: |ERA STYLE: |BOTH WOMEN keep))')


def split_world_tags(pos: str) -> str:
    return _TAG_SPLIT.sub('\n', pos or '')


def finalize(prompt: str) -> str:
    try:
        t = prompt or ''
        if not t:
            return t
        t = to_english(t)
        # V3.116.38: while a butt effect acts, every 3rd–4th photo (and the first after a purchase) is a rear view —
        # decided (and counted) here once, applied at the end; a rear frame is never cropped to the waist
        _rear = False
        try:
            from services import body_fx as _bfr
            _rear = _bfr.rear_pick(t)
        except Exception:
            _rear = False
        positive = re.split(r'\nAvoid', t, maxsplit=1)[0]
        cam = [l for l in positive.split('\n') if l.startswith(('CAMERA/POSE:', 'POSE NOTE:'))]
        frame = '\n'.join(cam) or positive
        if _rear or 'REAR VIEW FRAME' in t:
            pass
        elif _WAIST_UP.search(frame) and not _FULL_BODY.search(frame):
            t = crop_lower_body(t)
        elif _FULL_BODY.search(frame) and FULL_BODY_LINE not in t:
            t = t.rstrip() + '\n' + FULL_BODY_LINE
        # V3.116.93: a «Грудь» edit has her arms behind her back — no anatomy or hands line, they would bring hands back
        if not re.search(r'^ARMS BACK:', t, re.M):
            if 'two arms only' not in t:
                t = t.rstrip() + '\nANATOMY: two arms only, two hands total, natural anatomy.'
            if 'HANDS: both hands' not in t and not re.search(r'^HANDS:', t, re.M):   # V3.116.28: one hands rule
                t = t.rstrip() + '\n' + (HANDS_POSE_LINE if pose_spends_hands(positive) else HANDS_LINE)
        extra_neg = ''
        try:
            from services import my_world
            _w = my_world.WORLD_CTX.get()
            if _w and 'SETTING:' not in t:
                _edit = t.lstrip().startswith('EDIT THE REFERENCE')
                if not _edit:
                    from services import my_world_wear
                    t = my_world_wear.scrub_modern(t, keep_outfit=_w.get('world_id') in my_world.KEEP_OUTFIT_WORLDS)
                    if not my_world.PRIVATE_SCENE.get():
                        # dressed scene: the level rules talk about lingerie outlines and bodycon dresses — the tier outfit replaces them
                        t = '\n'.join(l for l in t.split('\n') if not l.startswith(('Relationship visual level', 'LEVEL VISUAL')))
                _his = re.search(r'([^\n.:]*?) \(the place he asked for\)', t)
                _tok = None
                if _his and not _edit and not (my_world.OVERRIDE.get() or {}).get('location'):
                    _tok = my_world.OVERRIDE.set({**(my_world.OVERRIDE.get() or {}), 'location': _his.group(1).strip(' :')})
                try:
                    _pos, extra_neg = my_world.photo_tags(_w, edit=_edit, duo=('TWO WOMEN IN FRAME' in t or 'BOTH of them' in t))
                finally:
                    if _tok is not None:
                        my_world.OVERRIDE.reset(_tok)
                if _pos:
                    t = t.rstrip() + '\n' + split_world_tags(_pos)
                # V3.107.0 (owner: «фон фото не соответствует»): the world place was appended last, after the ordinary
                # scene, season and dress-code lines, and the model drew those. They leave; the world place leads.
                _loc = re.search(r'LOCATION: ([^\n]*?\.)(?= [A-Z]{3,}|$)', _pos or '')
                if _loc and not _edit:
                    t = '\n'.join(l for l in t.split('\n') if not l.startswith(WORLD_PLACE_DROP))
                    t = (f'WORLD PLACE (the only background of this photo, overrides every other place or season line): '
                         f'{_loc.group(1)}\n') + t
                    t = my_world.scrub_home(t)   # V3.116.17: no «her room», ring or bedroom framing in a world photo
                    if my_world.location_key(_w) in my_world.OUTDOOR_LOCATIONS and not (my_world.OVERRIDE.get() or {}).get('location'):
                        t = my_world.strip_indoor(t)   # V3.116.6: forest stream — no room / ceiling words
        except Exception:
            extra_neg = ''
        try:
            # V3.99.0 (owner: «сексуальная одежда одета как бабка»): the try-on of a bought outfit (the regular
            # wardrobe or a «Мой мир» one). The going-out scene, the winter season, the public dress code and the
            # level outfit drew a coat, scarf, tights and a bag over it; they leave, and the outfit is the first line.
            from services import my_world as _mw2
            # V3.102.0: «📸 Фото» step builder — his place, outfit and pose beat every scene/season/level line
            from services import photo_builder as _pb
            _spec = _pb.BUILDER_CTX.get()
            if _spec and 'PHOTO BUILDER' not in t and 'PHOTO SCENE (' not in t and not t.lstrip().startswith('EDIT THE REFERENCE'):
                t = '\n'.join(l for l in t.split('\n') if not l.startswith(
                    TRYON_DROP + ('WARDROBE:', 'LOCATION:', 'OUTFIT')
                    # V3.116.35: the head owns the pose — a pool «POSE NOTE: …against a sofa» fought the kitchen
                    + (('POSE NOTE:',) if _spec.get('pose') else ())
                    + (('HAIRSTYLE:', 'HAIRSTYLE (', 'HAIRCUT:', 'HAIR STYLING:') if _spec.get('hair') else ())))
                # V3.116.31: a short haircut (каре, пикси…) — her «very long hair» identity words leave the body
                _short_cut = _pb.is_short_cut(_spec.get('hair'))
                if _short_cut:
                    t = _pb.scrub_long_hair(t)
                    extra_neg = (extra_neg + ', ' if extra_neg else '') + _pb.SHORT_CUT_NEGATIVE
                # V3.116.78: a bare frame is moved into a private room — the scene head names that room, not the café too
                _moved = re.search(r'^PRIVATE PLACE OVERRIDE:[^\n]*?The real setting is ([^;\n]+);', t, re.M)
                if _moved and _spec.get('kind') == 'scene':
                    _spec = {**_spec, 'location': _moved.group(1), 'outdoor': False}
                t = _pb.prompt_head(_spec) + '\n' + t
                if _spec.get('kind') == 'scene':
                    # V3.116.23: a scene frame — outdoor loses the room words, solo / era / modest negatives
                    if _spec.get('outdoor'):
                        t = _mw2.strip_indoor(t)
                    if _spec.get('negative'):
                        extra_neg = (extra_neg + ', ' if extra_neg else '') + _spec['negative']
                    from services import wardrobe180 as _w180
                    t = _w180.match_time(t, _spec.get('scene_id', ''))
            _ov = TRYON_OUTFIT.get() or (( _mw2.OVERRIDE.get() or {}).get('outfit') if _mw2.WORLD_CTX.get() else '')
            if _ov and not _spec and 'WARDROBE TRY-ON' not in t and not t.lstrip().startswith('EDIT THE REFERENCE'):
                t = '\n'.join(l for l in t.split('\n') if not l.startswith(TRYON_DROP + ('OUTFIT (',)))
                t = (f'WARDROBE TRY-ON (overrides every other clothing line): she wears exactly this and nothing over it: {_ov}. '
                     'No coat, no jacket unless named, no scarf, no tights unless named, no bag, no winter layers. '
                     + ('Full-body photo in the WORLD PLACE named below' if _mw2.location_key(_mw2.WORLD_CTX.get()) else
                        'Full-body photo indoors at her place')
                     + ', a confident sexy pose that shows the outfit and her figure.\n') + t
        except Exception:
            pass
        try:
            from services import photo_looks
            _look = photo_looks.LOOK_CTX.get()
            if _look and 'LOOK (overrides' not in t and not t.lstrip().startswith('EDIT THE REFERENCE'):
                t = '\n'.join(l for l in t.split('\n') if not l.startswith(('WARDROBE:', 'UNDER-CLOTHING REALISM:')))
                t = t.rstrip() + '\nLOOK (overrides earlier outfit and place): ' + _look + '.'
        except Exception:
            pass
        try:
            # V3.116.33: «💇 Причёска» (24 h) picked a short haircut on an ordinary / 18+ / world frame — her «very long
            # hair» identity words leave the body like on a builder frame (never on a duo: the guest keeps her hair)
            from services import photo_builder as _pbc
            _cut = re.search(r'^HAIRCUT: (.+?)\. This new haircut overrides', t, re.M)
            if (_cut and _pbc.is_short_cut(_cut.group(1)) and _pbc.SHORT_CUT_NEGATIVE not in extra_neg
                    and 'TWO WOMEN' not in t):
                t = '\n'.join(l if l.startswith('HAIRCUT:') else _pbc.scrub_long_hair(l) for l in t.split('\n'))
                extra_neg = (extra_neg + ', ' if extra_neg else '') + _pbc.SHORT_CUT_NEGATIVE
        except Exception:
            pass
        try:
            # V3.116.9: «👁️ Кадр от 1-го лица (POV)» — his eyes are the camera, one woman in the frame
            from services import pov_photo
            _pov = pov_photo.POV.get()
            if _pov and not t.lstrip().startswith('EDIT THE REFERENCE') and 'TWO WOMEN IN FRAME' not in t:
                # nude only behind the private 18+ gate (PRIVATE_SCENE) or when the frame is already nude
                from services import my_world as _mw3
                _nude_ok = bool(_mw3.PRIVATE_SCENE.get() or re.search(r'(?i)(?<!no )(?<!not )\b(?:nude|naked|topless)\b', t.split('\nAvoid')[0]))
                _pov_eff = {**_pov, 'nude': bool(_pov.get('nude')) and _nude_ok}
                t = pov_photo.apply(t, _pov_eff, world_place='WORLD PLACE' in t)
                extra_neg = (extra_neg + ', ' if extra_neg else '') + pov_photo.negative(_pov_eff)
        except Exception:
            pass
        try:
            # V3.116.25: «✨ Фигура» — her figure today (underwear effect, world item, course, salon, clinic):
            # one fixed phrase per step right under BODY IDENTITY; the underwear itself is never named
            from services import body_fx
            t, _fx_neg = body_fx.apply_prompt(t)
            if _fx_neg:
                extra_neg = (extra_neg + ', ' if extra_neg else '') + _fx_neg
            if _rear:
                t = body_fx.rear_apply(t)
            else:
                t = body_fx.front_apply(t)   # V3.116.49: a butt effect no longer turns her around on its own
        except Exception:
            pass
        try:
            from services import looks_fx
            t = looks_fx.apply_looks(t)   # V3.116.91: the jewellery and lipstick he gave her
        except Exception:
            pass
        try:
            from services import place_fit
            t = place_fit.fit_world_frame(t)   # V3.116.78: the pose must fit the world's background
        except Exception:
            pass
        if 'contorted body' not in t:
            t = t.rstrip() + '\nAvoid: ' + UNIFIED_NEGATIVE + (', ' + extra_neg if extra_neg else '') + '.'
        elif extra_neg and extra_neg not in t:
            t = t.rstrip() + '\nAvoid: ' + extra_neg + '.'
        return t
    except Exception:
        return prompt

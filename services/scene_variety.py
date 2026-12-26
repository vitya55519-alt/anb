"""V3.72.5: photo defect guards and scene randomizer.

One entry point, enrich_scene_prompt(), is called from photo_service._build_prompt.
It maps every scene to one of 7 tags (SCENE_TAG_MAP), cleans the wardrobe
(baggy dresses, stockings over trousers, shoes that fight the venue), builds a
fresh outfit per tag (OutfitBuilder), picks one safe pose (SafePosePool),
fixes the footwear to the venue and adds the time-of-day setting. Pure
functions plus a small in-process anti-repeat memory: no DB, no LLM tokens.
"""
from __future__ import annotations

import random
import re
from collections import defaultdict, deque

from services import place_fit

TAG_SPORT = 'sport'
TAG_CASUAL = 'casual_street'
TAG_OFFICE = 'office'
TAG_EVENING = 'evening_out'
TAG_WATER = 'water_beach'
TAG_HOME = 'home_cozy'
TAG_FIXED18 = 'fixed_outfit_18'
TAGS = (TAG_SPORT, TAG_CASUAL, TAG_OFFICE, TAG_EVENING, TAG_WATER, TAG_HOME, TAG_FIXED18)

SCENE_TAG_MAP = {
    # sport
    'gym': TAG_SPORT, 'yoga': TAG_SPORT,
    # casual street / day
    'park': TAG_CASUAL, 'cafe': TAG_CASUAL, 'street': TAG_CASUAL, 'shop': TAG_CASUAL, 'car': TAG_CASUAL,
    'cinema': TAG_CASUAL, 'embankment': TAG_CASUAL, 'garden': TAG_CASUAL, 'bridge': TAG_CASUAL,
    'forest': TAG_CASUAL, 'library': TAG_CASUAL, 'outfit': TAG_CASUAL, 'selfie': TAG_CASUAL,
    'subway': TAG_CASUAL, 'rain': TAG_CASUAL, 'snow': TAG_CASUAL, 'sunset': TAG_CASUAL,
    'festival': TAG_CASUAL, 'mirror': TAG_CASUAL, 'gaming': TAG_HOME,
    # office
    'office': TAG_OFFICE,
    # evening out
    'restaurant': TAG_EVENING, 'evening': TAG_EVENING, 'bar': TAG_EVENING, 'karaoke': TAG_EVENING,
    'rooftop': TAG_EVENING, 'club': TAG_EVENING, 'concert': TAG_EVENING, 'fashion': TAG_EVENING,
    'night': TAG_EVENING, 'cosplay': TAG_EVENING,
    # water / beach
    'beach': TAG_WATER, 'pool': TAG_WATER, 'yacht': TAG_WATER, 'spa': TAG_WATER,
    # home / cozy
    'home': TAG_HOME, 'hotel': TAG_HOME, 'balcony': TAG_HOME, 'kitchen': TAG_HOME, 'bedroom': TAG_HOME,
    'morning': TAG_HOME,
    # fixed 18+ outfits: the cut stays, color/room/pose vary
    'personal': TAG_FIXED18, 'lingerie': TAG_FIXED18, 'private_fashion': TAG_FIXED18, 'peek': TAG_FIXED18,
    'dressing': TAG_FIXED18, 'nude': TAG_FIXED18, 'tease': TAG_FIXED18, 'shower': TAG_FIXED18,
    'bath': TAG_FIXED18, 'bedroom_intimate': TAG_FIXED18, 'morning_nude': TAG_FIXED18,
    'changing_room': TAG_FIXED18, 'topless': TAG_FIXED18, 'explicit': TAG_FIXED18,
}

# Only these scenes may keep a handheld selfie.
SELFIE_SCENES = frozenset({'selfie', 'mirror', 'car'})
_BARE_SCENES = frozenset({'nude', 'tease', 'shower', 'bath', 'bedroom_intimate', 'morning_nude', 'changing_room',
                          'topless', 'explicit'})


def tag_for(scene_id: str) -> str:
    return SCENE_TAG_MAP.get(scene_id or '', TAG_CASUAL)


def allow_selfie(scene_id: str, text: str = '') -> bool:
    if scene_id in SELFIE_SCENES:
        return True
    return scene_id == 'gym' and bool(re.search(r'mirror', text or '', re.I))


# ── global guards ─────────────────────────────────────────────────────────
ANATOMY_NEGATIVE = (
    'anatomically correct human body, strictly two legs and two arms, no extra legs, no extra limbs, '
    'no floating feet, no merged clothing, no distorted anatomy, '
    'no baggy dress, no shapeless maxi dress, no loose long jersey dress, no frumpy clothes'
)
CAMERA_POSITIVE = (
    'candid third-person photograph, medium full-body shot, shot on 35mm lens, eye-level natural camera angle, '
    'realistic indoor lighting, shallow depth of field, natural skin texture'
)
# V3.116.33: said positively — «no outstretched arm holding camera» read as an outstretched arm (the third one)
CAMERA_NEGATIVE = 'a candid third-person photograph seen from about two metres away, both her arms stay close to her own body'

_BAGGY = re.compile(r'\b(?:grey|gray) dress\b|\bcasual dress\b|\blong dress\b|\bmaxi dress\b|\bjersey dress\b', re.I)
_LEGWEAR_BLOCK = re.compile(r'\b(jeans|denim (?:pants|trousers)|trousers|pants|leggings|joggers|sweatpants|slacks|cargo)\b', re.I)
_SKIRTY = re.compile(r'\b(skirt|mini[- ]?dress|dress|sundress|sarafan|blazer|shirt|lingerie|bodysuit|set|robe|corset)\b', re.I)
_STOCKING = re.compile(r',?\s*[^,;.]*\b(stocking|stockings|garter|suspender|fishnet|tights|hold-?ups)\b[^,;.]*', re.I)
_SHOE = re.compile(r',?\s*[^,;.]*\b(boots?|sneakers?|heels?|stilettos?|sandals?|pumps|loafers?|mules?|wedges?|shoes?|barefoot)\b[^,;.]*', re.I)

_ANKLE_SOCKS = re.compile(r',?\s*white ankle socks', re.I)

BAREFOOT_SCENES = frozenset({'beach', 'pool', 'yacht', 'spa', 'yoga', 'bedroom', 'bath', 'shower',
                             'bedroom_intimate', 'morning_nude', 'morning'})
GYM_SCENES = frozenset({'gym'})
HEELS_SCENES = frozenset({'office', 'restaurant', 'evening'})

FOOTWEAR_BAREFOOT = ('barefoot, bare feet clearly visible; no boots, no shoes, no heels, no tights, no stockings')
FOOTWEAR_GYM = 'athletic sneakers on her feet'
FOOTWEAR_HEELS = 'elegant high heels or polished pumps on her feet'


def footwear_for(scene_id: str) -> str:
    if scene_id in BAREFOOT_SCENES:
        return FOOTWEAR_BAREFOOT
    if scene_id in GYM_SCENES:
        return FOOTWEAR_GYM
    if scene_id in HEELS_SCENES:
        return FOOTWEAR_HEELS
    return ''


def conflict_guard(wardrobe: str) -> str:
    """Outfit Conflict Guard: stockings / garter belt never ride over jeans,
    trousers or leggings; baggy-dress wording is dropped."""
    text = wardrobe or ''
    if _LEGWEAR_BLOCK.search(text) and not re.search(r'\bskirt\b|mini[- ]?dress', text, re.I):
        text = _STOCKING.sub('', text)
    text = _BAGGY.sub('fitted mini dress', text)
    return re.sub(r'\s{2,}', ' ', text).strip(' ,')


def lock_footwear(wardrobe: str, scene_id: str) -> str:
    foot = footwear_for(scene_id)
    if not foot:
        return wardrobe
    text = _SHOE.sub('', wardrobe or '')
    if scene_id in BAREFOOT_SCENES:
        text = _STOCKING.sub('', text)
        text = _ANKLE_SOCKS.sub('', text)   # V3.116.96: the home set goes barefoot in bed and in the morning
    return (text.strip(' ,') + ', ' + foot).strip(' ,')


# ── OutfitBuilder ─────────────────────────────────────────────────────────
_FABRIC = ['ribbed cotton', 'matte seamless', 'soft knit', 'washed denim', 'smooth stretch jersey', 'fine linen blend']
_COLORS = ['black', 'white', 'sage green', 'dusty rose', 'navy', 'cream', 'burgundy', 'graphite', 'sky blue', 'olive', 'lilac',
           'bright red', 'emerald green', 'electric blue', 'hot pink', 'sunny yellow']

_SPORT_FABRIC = ['ribbed stretch', 'matte seamless', 'smooth stretch jersey', 'glossy compression']
_SPORT_TOPS = ['cropped sports bra', 'fitted crop top', 'sports tank top', 'cropped tee', 'fitted zip hoodie over a sports bra']
_SPORT_BOTTOMS = ['matte seamless high-waist leggings', 'biker shorts', 'short tight sport shorts', 'pleated tennis skirt']
_CASUAL_TOPS = ['ribbed bodysuit', 'fitted tank top', 'fitted longsleeve top', 'open shirt over a bralette', 'short fitted cardigan', 'cropped hoodie']
_CASUAL_BOTTOMS = ['high-waist jeans', 'denim mini shorts', 'short pleated skirt', 'fitted pencil skirt', 'tapered joggers']
_CASUAL_SETS = [
    'a short fitted mini dress with a clean waist-defined cut',
    'a summer mini sundress with a flattering neckline',
    'a crop top with denim mini shorts',
    'a ribbed fitted bodysuit with high-waist jeans',
    'a short pleated skirt with a fitted waist-defined top',
]
_OFFICE = [
    'a fitted dark graphite blazer worn over bare skin with a black pencil skirt, sheer thin stockings',
    'a fitted dark blazer over a lace bralette with a black pencil skirt, thin stockings',
    'a white unbuttoned blouse with a short black mini skirt, thin stockings',
    'a white unbuttoned blouse with a navy skirt with a high slit, thin stockings',
    'a white tank top with a tight blue skirt and an open blazer, thin stockings',
    'a fitted white shirt tucked into a black high-waist pencil skirt, thin stockings',
    'a graphite blazer with matching mini skirt and a silk camisole, thin stockings',
]
_OFFICE_PLACES = ['at her desk', 'in a glass meeting room', 'by the panoramic window', 'in the office chair', 'leaning on the desk']
_WATER = [
    'an open string tie bikini', 'a micro triangle bikini', 'a cut-out one-shoulder bikini',
    'a bandeau bikini with high-cut bottoms', 'a halter bikini in a bold color', 'a sporty bikini set',
]
_SPA = ['a white spa robe', 'a fluffy towel wrapped around her body', 'a soft bathrobe loosely tied', 'a simple elegant bikini under a robe']
_EVENING = [
    'a tight satin mini dress', 'a black corset top with a mini skirt', 'a fitted jumpsuit with a deep neckline',
    'a sequin mini dress', 'a velvet wrap mini dress', 'a bodycon cocktail dress with thin straps',
    'a silk slip mini dress', 'a leather mini skirt with a fitted bustier top',
    'an off-shoulder fitted mini dress', 'a halter-neck evening mini dress',
]
_HOME = ['an oversized soft shirt over short lounge shorts', 'a ribbed tank top with soft shorts', 'a cozy knit crop with lounge shorts',
         'a silk pajama set', 'a fitted lounge set in soft cotton', 'a soft cardigan over a camisole and shorts',
         'a grey sleeveless crew-neck crop top with snug high-waisted grey stretch-knit shorts, white ankle socks']
_HOME_SEDUCTIVE = [
    'a lace lingerie set with a garter belt and thin stockings', 'a sheer bodysuit', 'a silk robe slipping off one shoulder over lace lingerie',
    "an open men's shirt over matching lingerie with stockings", 'a corset with a short mini skirt',
    'a blazer on bare skin with a mini skirt',
]
LINGERIE_COLORS = [
    'white ribbed sport cotton', 'grey melange cotton', 'emerald glossy silk satin', 'wine-burgundy sheer mesh',
    'seamless nude beige', 'soft pink satin', 'milk-white thin lace', 'deep blue satin', 'leopard print micro set',
    'red strappy', 'lavender tulle', 'champagne gold with thin stockings',
]
ROOMS = [
    'a bright morning kitchen with coffee', 'a living room with a floor lamp', 'a hotel room with city lights',
    'a bright bathroom with a vanity', 'a walk-in closet with a pouf', 'a balcony at sunset',
    'a loft studio with a rug', 'a light Scandinavian bedroom with beige linen', 'a bar counter with wine',
    'a plaid corner by a fireplace', 'an armchair by panoramic curtains', 'a terrace',
]

_recent: dict[tuple, deque] = defaultdict(lambda: deque(maxlen=5))


def _fresh(key: tuple, pool: list, rng) -> str:
    seen = _recent[key]
    options = [x for x in pool if x not in seen] or list(pool)
    pick = rng.choice(options)
    seen.append(pick)
    return pick


def _colored(look: str, user_id, character_id, rng) -> str:
    """V3.116.78 (owner: «в зале у всех одинаковая одежда и цвет»): an outfit without a colour of its own gets
    one — otherwise the image model paints its own favourite on every girl."""
    if re.search(r'\b(' + '|'.join(_COLORS) + r'|red|blue|green|pink|yellow|beige|grey|gold|silver|leopard)\b', look, re.I):
        return look
    color = _fresh((user_id, character_id, 'color'), _COLORS, rng)
    bare = re.sub(r'^(a|an)\s+', '', look)
    return f"{'an' if color[0] in 'aeiou' else 'a'} {color} {bare}"


def build_outfit(scene_id: str, tag: str, user_id=0, character_id='', *, passion: bool = False, rng=None) -> str:
    rng = rng or random
    key = (user_id, character_id, tag)
    if tag == TAG_SPORT:
        combo = _fresh(key, [f'{t}|{b}' for t in _SPORT_TOPS for b in _SPORT_BOTTOMS], rng)
        top, bottom = combo.split('|')
        return _colored(f'{rng.choice(_SPORT_FABRIC)} {top} with {bottom}', user_id, character_id, rng)
    if tag == TAG_CASUAL:
        pool = list(_CASUAL_SETS) + [f'a {t} with {b}' for t in _CASUAL_TOPS for b in _CASUAL_BOTTOMS]
        return _colored(_fresh(key, pool, rng), user_id, character_id, rng)
    if tag == TAG_OFFICE:
        return _fresh(key, _OFFICE, rng)
    if tag == TAG_WATER:
        if scene_id == 'spa':
            return _fresh(key, _SPA, rng)
        return _colored(_fresh(key, _WATER, rng), user_id, character_id, rng)
    if tag == TAG_EVENING:
        return _colored(_fresh(key, _EVENING, rng), user_id, character_id, rng)
    if tag == TAG_HOME:
        pool = _HOME_SEDUCTIVE if passion else _HOME
        return _fresh(key, pool, rng)
    return ''


# ── SafePosePool ──────────────────────────────────────────────────────────
_HANDS = 'both hands simply and naturally placed; five correct fingers on each hand; face clearly visible'
SAFE_POSES = [
    'standing relaxed with both hands on her hips, facing the camera',
    'standing in three-quarter view, one hand adjusting her hair, the other resting at her waist',
    'standing with both hands in her pockets, gentle smile',
    'leaning her shoulder on a wall, arms loosely crossed under her chest',
    'sitting on a sofa with her palms resting on the cushion beside her',
    'sitting on a chair with her hands folded in her lap, back straight',
    'sitting on the counter, both palms on the edge, legs hanging naturally',
    'walking toward the camera with a light step, arms swinging naturally',
    'standing with one hand on the back of a chair, the other relaxed at her side',
    'holding a mug in both hands, standing and looking at the camera',
    'holding a glass in one hand, the other resting at her waist, three-quarter view',
    'facing the camera with a slight turn of the hips, hands relaxed at her sides',
    'sitting cross-legged on the floor, hands resting on her knees',
    'standing with her weight on one leg, one hand fixing a strand of hair behind her ear',
    'leaning forward slightly with both palms on a table, looking up at the camera',
    'sitting on the edge of a bed, hands resting on the mattress at her sides',
    'standing by a window, one hand lightly touching the window frame, face turned to the camera',
    'standing tall with a hand running through her hair, other hand at her hip',
]
SPORT_POSES = {
    'yoga': [
        'a forward fold on the yoga mat seen from the side, face turned toward the camera',
        'a cat-cobra back arch on the mat, head up, face visible',
        'a deep lunge stretch on the mat, hands on the floor, looking at the camera',
        'a pilates reformer exercise with a straight back, face visible',
    ],
    'gym': [
        'a barbell squat in a power rack, side view, athletic toned legs, face turned toward the camera',
        'a Romanian deadlift with a straight back, side view, face visible',
        'a walking lunge with dumbbells, three-quarter view',
        'a glute bridge on a mat, side view',
        'working the leg press machine, side view, face visible',
    ],
}


def pick_pose(scene_id: str, user_id=0, character_id='', rng=None, place: str = '', nude: bool = False) -> str:
    rng = rng or random
    pool = SPORT_POSES.get(scene_id) or SAFE_POSES
    if place and scene_id not in SPORT_POSES:   # V3.116.78: no sofa or bed edge in a forest
        pool = list(place_fit.fit_poses(pool, place, nude=nude))
    return _fresh((user_id, character_id, 'pose', scene_id if scene_id in SPORT_POSES else ''), pool, rng) + '; ' + _HANDS


# ── time slots ────────────────────────────────────────────────────────────
def time_slot(hour) -> str:
    try:
        h = int(hour) % 24
    except (TypeError, ValueError):
        return 'day'
    if 6 <= h < 12:
        return 'morning'
    if 12 <= h < 18:
        return 'day'
    if 18 <= h < 23:
        return 'evening'
    return 'night'


# V3.116.78 (owner: «В лесу кровать»): the hour changes only the light — the old lines added a kitchen, a bath or a
# «cozy bedroom or hotel mood» to every scene, a forest included
SLOT_SETTING = {
    'morning': 'soft morning light',
    'day': 'bright natural daytime light',
    'evening': 'warm low evening light',
    'night': 'dim night light from lamps or the lights of the place itself',
}
SLOT_ROOMS = {
    'morning': [ROOMS[0], ROOMS[3], ROOMS[4]],
    'day': [ROOMS[1], ROOMS[6], ROOMS[10], ROOMS[11]],
    'evening': [ROOMS[1], ROOMS[5], ROOMS[8], ROOMS[9]],
    'night': [ROOMS[2], ROOMS[7], ROOMS[9], ROOMS[10]],
}


def hour_from_light(light: str):
    """Map photo_service's time-of-day light text to a representative hour."""
    low = (light or '').lower()
    if not low:
        return None
    if 'late night' in low or 'night' in low and 'evening' not in low:
        return 1
    if 'morning' in low:
        return 8
    if 'golden' in low or 'evening' in low or 'blue-hour' in low or 'blue hour' in low:
        return 19
    if 'midday' in low or 'daytime' in low or 'bright' in low:
        return 14
    return None


def _is_custom(request) -> bool:
    return bool(getattr(request, 'customized', False) or getattr(request, 'gift_outfit', False))


def sanitize_wardrobe(wardrobe: str, scene_id: str, *, user_id=0, character_id='', passion: bool = False,
                      replace: bool = True) -> str:
    """Wardrobe pass: rebuild the outfit for the 5 everyday tags, then run the
    conflict guard and footwear lock. Fixed 18+ outfits keep their cut."""
    tag = tag_for(scene_id)
    text = wardrobe or ''
    if tag != TAG_FIXED18 and replace:
        built = build_outfit(scene_id, tag, user_id, character_id, passion=passion)
        if built and (not text or _BAGGY.search(text) or tag in (TAG_SPORT, TAG_OFFICE, TAG_WATER, TAG_CASUAL)):
            text = built
    text = conflict_guard(text)
    if tag != TAG_FIXED18 or scene_id in BAREFOOT_SCENES:
        text = lock_footwear(text, scene_id)
    return text


def enrich_scene_prompt(scene_id, user_id, character_id, base_prompt, passion_mode=False, local_hour=None,
                        mood_state=None) -> str:
    """Append the variety/defect-guard block to a scene prompt. The block is
    one body position, one footwear rule, one room/time setting and the
    anti-defect negatives; everything else in base_prompt is untouched."""
    tag = tag_for(scene_id)
    slot = time_slot(local_hour) if local_hour is not None else ''
    lines = []
    base_prompt = base_prompt or ''
    if tag != TAG_FIXED18 and 'POSE NOTE:' in base_prompt:
        # one body position per prompt: the old pose note is replaced by the safe pool pick
        base_prompt = re.sub(r'POSE NOTE:[^\n]*\n?', '', base_prompt)
    elif tag == TAG_FIXED18 and 'POSE NOTE:' in base_prompt:
        lines.append('Keep exactly one body position as stated in the pose note; never merge two poses.')
        base_prompt = base_prompt
    # a private scene that names no place gets a room of its own (not when a pose note already decided what she does)
    place, room = place_fit.place_of(base_prompt), ''
    if slot and tag in (TAG_HOME, TAG_FIXED18) and 'POSE NOTE:' not in base_prompt and not place_fit.names_a_place(place):
        room = _fresh((user_id, character_id, 'room', slot), SLOT_ROOMS[slot], random)
    if tag != TAG_FIXED18 or 'POSE NOTE:' not in base_prompt:
        pose = pick_pose(scene_id, user_id, character_id, place=room or place, nude=scene_id in _BARE_SCENES)
        lines.append(f'SINGLE BODY POSITION: exactly one position for her whole body: {pose}. '
                     'Do not combine two different poses.')
    foot = footwear_for(scene_id)
    if foot:
        lines.append(f'FOOTWEAR LOCK: {foot}.')
    if slot:
        light = SLOT_SETTING[slot]
        if slot == 'day' and not place_fit.has_bed(room or place):
            light += ', no bed'      # a daytime frame is never staged on one
        lines.append(f'TIME SETTING: {light}; room: {room}.' if room else f'TIME SETTING: {light}.')
    if scene_id == 'yoga':
        lines.append('PLACE: a bright yoga or pilates studio with a wooden floor and a mat in daylight; no bed and no pillows.')
    if not allow_selfie(scene_id, base_prompt):
        lines.append(f'CAMERA: {CAMERA_POSITIVE}. {CAMERA_NEGATIVE}.')
    lines.append(f'AVOID: {ANATOMY_NEGATIVE}.')
    return (base_prompt or '').rstrip() + '\n' + '\n'.join(lines)

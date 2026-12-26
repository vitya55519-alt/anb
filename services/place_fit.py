"""V3.116.78 (owner: «В лесу кровать, ты тогда все промпты проверь»): a pose only uses what the place has.

The place of a frame and her pose are picked apart, so a pose bank could bring a bed into a forest, a sofa into a gym or a
cup into a shower. This module is the one answer to «is that thing there»: the ordinary, 18+ and «Наедине» pose banks and
the rear shot are all filtered through it, and a car, a shower and a bath get positions of their own.
"""
from __future__ import annotations

import random
import re


def _rx(pattern: str):
    return re.compile(pattern, re.I)


# ── where is the frame ────────────────────────────────────────────────────
_LOCATION_SEG = _rx(r'\bLocation:\s*(.*?)(?=\s+[A-Z][A-Z ]{2,20}:|$)')
_CARD = _rx(r'PLACE FROM HER MESSAGE:\s*([^\n]+)')
_OVERRIDE = _rx(r'PRIVATE PLACE OVERRIDE:[^\n]*?(?:The real setting is ([^;\n]+);|'
                r'The place her own words named — ([^\n]+?) — stays)')
_PLACE_LOCK = _rx(r'^PLACE LOCK: the photo is taken exactly here — ([^\n]*?)\. This place')
_PLACE_LINE = _rx(r'^(?:SCENE|PLACE|STRIP GAME SCENE)\b')
# «never swapped for a bedroom», «no bed and no pillows» name what is NOT there
_NEGATED = _rx(r'\b(?:no|never|not|without)\b[^,;.\n]*|\bflower beds?\b')


def place_of(prompt: str) -> str:
    """The words of a finished prompt that say where she is (the whole text when it has no place line)."""
    text = prompt or ''
    world = re.search(r'^WORLD PLACE[^\n]*', text, re.M)
    if world:
        return world.group(0)
    moved = _OVERRIDE.search(text)
    if moved:
        return moved.group(1) or moved.group(2)
    lock = re.search(_PLACE_LOCK.pattern, text, re.I | re.M)
    if lock:
        return lock.group(1)
    lines = text.split('\n')
    segments = [m.group(1) for line in lines for m in _LOCATION_SEG.finditer(line)]
    if segments:
        return '\n'.join(segments)
    card = _CARD.search(text)
    if card:
        return card.group(1)
    named = [line for line in lines if _PLACE_LINE.match(line)]
    return '\n'.join(named) if named else text


def clean(place: str) -> str:
    return _NEGATED.sub(' ', place or '')


# ── what the place is ─────────────────────────────────────────────────────
_CAR = _rx(r'\b(?:driver(?:\'s)? seat|(?:passenger|front|rear) seat|back ?seat|car seat|car interior|behind the wheel|steering wheel|'
           r'(?:inside|in) (?:a|her|the|his) (?:parked )?car)\b|в машине|салоне? машин')
_SHOWER = _rx(r'\bshower\b(?! of)|в душе\b|душев\w+')
_BATH = _rx(r'\b(?:bubble bath|bathtub)\b|\bin (?:(?:a|the|her) )?(?:warm |hot )?bath\b|\bbath with\b|в ванне\b')
_BED = _rx(r'\b(?:bed|beds|bedroom|hotel room|hotel suite)\b|спальн|кроват|постел')
_BOUDOIR = _rx(r'\bboudoir\b')
_NOT_A_BEDROOM = _rx(r'chang|wardrobe|closet|fitting|studio')
_HOME = _rx(r'\b(?:home|apartment|flat|penthouse|loft|living room|bedroom|boudoir|hotel|privacy|private)\b|'
            r'спальн|квартир|\bдома\b|гостин')
_INDOOR = _rx(r'\b(?:room|studio|kitchen|office|library|caf[eé]|restaurant|bar|club|lounge|shop|boutique|store|cinema|'
              r'gym|spa|sauna|salon|hall|hallway|corridor|lobby|closet|bathroom|karaoke|subway|station|mall|compartment)\b|'
              r'комнат|кухн|офис|кафе|ресторан')
_SEMI = _rx(r'\b(?:balcony|terrace|rooftop|deck|yacht|porch|veranda)\b|балкон|террас|яхт')
_WILD = _rx(r'\b(?:forest|woods|trail|beach|meadow|lavender|field|mountain|seaside|sea shore|lakeside|desert|waterfall|fjord)\b|'
            r'\bлес\w{0,3}\b|пляж|на природе|в горах')
_GREEN = _rx(r'\b(?:park|garden)\b|\bпарк\w{0,3}\b|\bсад[уе]?\b')
# V3.116.87 (owner: a chair on a crosswalk): a street passes its shops by — «shop windows» made it a room
_STREET = _rx(r'\b(?:street|streets|crosswalk|sidewalk|pavement)\b|улиц')
_VENUE = _rx(r'\b(?:room|studio|kitchen|office|library|caf[eé]|restaurant|bar|club|lounge|cinema|gym|spa|sauna|salon|'
             r'hall|hallway|corridor|lobby|closet|wardrobe|fitting|changing|dressing|bathroom|karaoke|mall|compartment|'
             r'tavern|pub|diner)\b|комнат|кухн|офис|кафе|ресторан')


def kind(place: str) -> str:
    """'car' | 'shower' | 'bath' | 'street' (in the open) | 'wild' (forest, beach) | 'green' (park, garden) | ''
    (rooms and the rest)."""
    p = clean(place)
    if _CAR.search(p):
        return 'car'
    if _SHOWER.search(p):
        return 'shower'
    if _BATH.search(p):
        return 'bath'
    if _STREET.search(p) and not any(rx.search(p) for rx in (_VENUE, _HOME, _SEMI, _WILD, _GREEN)):
        return 'street'
    if _INDOOR.search(p) or _HOME.search(p) or _SEMI.search(p):
        return ''
    if _WILD.search(p):
        return 'wild'
    return 'green' if _GREEN.search(p) else ''


_ROOM_NAMED = _rx(r'\b(?:room|bedroom|hotel|apartment|home|flat|kitchen|bathroom|closet|loft|penthouse|office|lounge)\b|'
                  r'комнат|спальн|квартир|кухн|\bдома\b')


def names_a_place(place: str) -> bool:
    """Does the text already say where she is («a boudoir portrait» and «in privacy» do not)."""
    p = clean(place)
    return any(rx.search(p) for rx in (_ROOM_NAMED, _SEMI, _WILD, _GREEN, _CAR, _SHOWER, _BATH))


def has_bed(place: str) -> bool:
    p = clean(place)
    if _CAR.search(p) or _SHOWER.search(p) or _BATH.search(p):
        return False
    return bool(_BED.search(p) or (_BOUDOIR.search(p) and not _NOT_A_BEDROOM.search(p)))


def offers(place: str) -> frozenset:
    """What a pose may lean on, sit on or hold in this place."""
    p = clean(place)

    def says(pattern: str) -> bool:
        return bool(re.search(pattern, p, re.I))

    bed, home, semi = has_bed(p), bool(_HOME.search(p)), bool(_SEMI.search(p))
    where = kind(p)
    indoor = home or (bool(_INDOOR.search(p)) and where != 'street')
    outside = where in ('wild', 'green')
    out = set()
    if bed:
        out |= {'bed', 'soft', 'lie'}
    if home or says(r'\b(?:lounge|karaoke|lobby|salon|penthouse|sofa|couch|settee|chaise|divan)\b|диван'):
        out |= {'soft', 'lie'}
    if (indoor or semi) and not says(r'\b(?:gym|sauna|subway|station|yoga)\b|спортзал'):
        out.add('chair')
    if says(r'\b(?:park|garden|embankment|station|square|sauna|bench|benches)\b|парк|набережн|сауна|бан[яе]'):
        out.add('bench')
    if not outside and (home or says(r'\b(?:caf[eé]|restaurant|bar|office|library|kitchen|dining|karaoke|club|lounge|'
                                     r'terrace|balcony|desk|table|tables|counter)\b|кафе|ресторан|офис|кухн')):
        out.add('table')
    if not outside and says(r'\b(?:kitchen|home|apartment|flat|bathroom|hotel|penthouse|loft)\b|кухн|квартир'):
        out.add('countertop')
    if indoor and not outside:
        out |= {'window', 'sill', 'wall', 'floor'}
    if says(r'window|окн'):
        out.add('window')
    if home or says(r'\b(?:door|doorway|hallway|bathroom)\b'):
        out.add('door')
    if semi:
        out.add('rail')
    if says(r'\b(?:street|city|embankment|bridge|alley|building|rooftop|wall)\b|улиц|город'):
        if not outside:
            out.add('wall')
    if says(r'\b(?:embankment|bridge|railing|pier|stairs)\b|набережн|мост'):
        out.add('rail')
    if home or says(r'\b(?:mirror|closet|changing|fitting|dressing|bathroom|locker|hallway|boutique|gym)\b|зеркал'):
        out.add('mirror')
    if says(r'\b(?:park|garden|meadow|field|lawn|festival|grass)\b|парк|луг|трав'):
        out.add('grass')
    mug = home or says(r'\b(?:kitchen|caf[eé]|office|library|balcony|terrace|morning|coffee|tea)\b|кухн|кафе')
    if mug:
        out.add('mug')
    if mug or says(r'\b(?:park|street|embankment|station|city)\b|парк|улиц'):
        out.add('cup')
    if home or says(r'\b(?:restaurant|bar|club|karaoke|rooftop|terrace|balcony|yacht|lounge|dinner|pool|party|kitchen|'
                    r'wine|cocktail)\b|ресторан|бар\b'):
        out.add('glass')
    if says(r'\b(?:beach|sand|meadow|lawn|grass|park|garden|pool|yacht|deck|yoga)\b|пляж'):
        out.add('lie')
    if says(r'\bpool\b|бассейн'):
        out.add('pool')
    return frozenset(out)


# ── what a pose needs ─────────────────────────────────────────────────────
# (words of the pose, any one of these in the place is enough); a matched phrase is consumed, so «bed or grass» is one
# need, not two
_NEEDS = tuple((_rx(words), need) for words, need in (
    (r'\bwall or railing\b', ('wall', 'rail')),
    (r'\bbed or grass\b', ('bed', 'grass')),
    (r'\bcountertop\b|\bsitting on the counter\b', ('countertop',)),
    (r'\b(?:bed|beds|bedding|mattress|duvet|sheets?)\b', ('bed',)),
    (r'\b(?:sofa|couch|cushions?|blanket|pillows?|throw)\b', ('soft',)),
    (r'\b(?:chair|armrest|stool)\b', ('chair',)),
    # words that sit her on something without naming it — the model draws a chair for them
    (r'\bseat(?:ed)?\b|\bsitting with legs crossed\b', ('chair', 'bench', 'soft')),
    (r'\bon a surface\b', ('table', 'countertop', 'rail')),
    (r'\bwindowsill\b', ('sill',)),
    (r'\b(?:table|counter|desk)\b', ('table',)),
    (r'\bwindow(?:sill)?\b', ('window',)),
    (r'\bdoor(?:frame|way)\b', ('door',)),
    (r'\bmirror\b', ('mirror',)),
    (r'\bwall\b', ('wall',)),
    (r'\brailing\b', ('rail',)),
    (r'\bfloor\b', ('floor',)),
    (r'\brug\b', ('floor',)),
    (r'\bpool\b', ('pool',)),
    (r'\bmug\b', ('mug',)),
    (r'\bcup\b', ('cup',)),
    (r'\bglass in\b|\ba glass\b', ('glass',)),
    (r'\b(?:lying|curled on her side|reclining|kneel\w*|on all fours)\b', ('lie',)),
))
# a bare frame has no clothes to hold and no things to carry
_DRESSED = _rx(r'\b(?:cup|mug|glass|bag|pocket|pockets|hem|sleeves?|collar|neckline|strap|top|panties|lingerie|'
               r'waistband|outfit|shirt|cardigan|bouquet|bra)\b|\btie a lace\b')

# ── places with positions of their own ────────────────────────────────────
CAR_POSES = (
    'sitting in her car seat turned toward the camera, one forearm resting on the back of the seat',
    'sitting back in her seat with her head against the headrest, a slow smile into the camera',
    'leaning toward the camera from her seat, one hand resting on her knee',
    'sitting sideways in the seat with her knees toward the camera, one hand lifting her hair',
    'sitting in the seat with both hands resting in her lap, looking over at the camera',
    'sitting in the seat, brushing her hair back with one hand, chin slightly lowered',
)
SHOWER_POSES = (
    'standing under the running water, both hands smoothing her wet hair back, eyes on the camera',
    'standing with water running over her shoulders, one hand on her hip and the other at her collarbone',
    'leaning her back against the tiled wall, face turned to the camera, a slow smile',
    'standing three-quarter to the camera under the spray, both hands in her hair, lips parted',
    'standing with her weight on one leg, one hand on the glass, looking into the camera',
)
BATH_POSES = (
    'reclining in the bath with her shoulders above the foam, both arms resting along the rim, a relaxed smile',
    'sitting up in the bath with her knees drawn up, chin resting on her knees, looking into the camera',
    'leaning on the rim of the bath toward the camera, arms folded on it, chin on her arms',
    'sitting in the water, both hands lifting her hair up, eyes on the camera',
)
_OWN_POSES = {'car': CAR_POSES, 'shower': SHOWER_POSES, 'bath': BATH_POSES}
# nothing named, nothing to conflict with
PLAIN_POSES = (
    'standing facing the camera with her weight on one hip, both arms relaxed, a warm smile',
    'arms loosely crossed with a relaxed confident stance',
    'tucking a strand of hair behind her ear, looking just past the camera with a small smile',
    'a hand resting lightly on her hip, the other arm relaxed at her side, facing the camera',
)


def fits(pose: str, place: str, *, nude: bool = False) -> bool:
    if nude and _DRESSED.search(pose):
        return False
    have, rest = offers(place), pose.replace('toward the floor', '')
    for words, need in _NEEDS:
        if words.search(rest):
            if not have.intersection(need):
                return False
            rest = words.sub(' ', rest)
    return True


def fit_poses(poses, place: str, *, nude: bool = False) -> tuple:
    """The poses of this bank that the place can hold, in the same order; a car, a shower and a bath have their own."""
    own = _OWN_POSES.get(kind(place))
    if own:
        return own
    kept = tuple(x for x in poses if fits(x, place, nude=nude))
    return kept or tuple(x for x in PLAIN_POSES if fits(x, place, nude=nude))


# clothes that are a thing of the house, and the other places that have them
_HOUSE_WEAR = tuple((_rx(words), _rx(also)) for words, also in (
    (r'\b(?:on the bed|pillows?|sheets?|duvet)\b', r'\bhotel\b'),
    (r'\btowel\b', r'\b(?:bathroom|shower|bath|sauna|spa|pool|beach|yacht|locker)\b'),
    (r'\b(?:apron|wool socks)\b', r'\b(?:kitchen|cabin|bedroom)\b'),
))


def garment_fits(garment: str, place: str) -> bool:
    """A sheet, a towel or an apron stays at home: a street has none of them."""
    p = clean(place)
    return all(has_bed(p) or _HOME.search(p) or also.search(p)
               for words, also in _HOUSE_WEAR if words.search(garment))


_POSE_LINE = re.compile(r'^(POSE NOTE: |POSE: |POSE AND EMOTION \(her current mood\): |POSE \(he chose it\): )'
                        r'(.+?)(?=, natural for this place|\. |\.$|$)', re.M)


def fit_world_frame(prompt: str) -> str:
    """A world names its background only when the frame is finished — her pose is checked against it here: what the
    place cannot hold (pillows in a tavern, a chair by a forest stream) gives way; his own pick only loses the bed."""
    world = re.search(r'^WORLD PLACE[^\n]*', prompt or '', re.M)
    if not world:
        return prompt
    place = world.group(0)

    def swap(m):
        head, pose = m.groups()
        if fits(pose, place):
            return m.group(0)
        if head.startswith('POSE (he chose'):
            return m.group(0) if has_bed(place) else head + pose.replace(' on the bed', '')
        return head + random.choice(fit_poses(PLAIN_POSES, place))

    t = _POSE_LINE.sub(swap, prompt)
    if kind(place) in ('wild', 'green') and not has_bed(place):   # a theme's own bed does not stand on a forest trail
        for words, ground in _OUTDOOR_BED:
            t = words.sub(ground, t)
    return t


_OUTDOOR_BED = tuple((_rx(words), ground) for words, ground in (
    (r'\b(?:the )?edge of (?:a |the |her )?bed\b', 'a fallen log'),
    (r'\bon (?:a |the |her )?(?:messy |unmade )?bed\b', 'on the grass'),
    (r'\bbedroom light\b', 'light'),
))


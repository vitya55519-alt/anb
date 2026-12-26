"""V3.102.0: «📸 Фото» in the Mini App chat — three steps: Location → Category / Outfit (opens by relationship level
1–5) → Pose. Outfits of levels 1–3 always keep underwear on (even in «Без цензуры»); «Ню» opens from level 4 in the
open mode only. A world («Османская империя» and others) replaces the modern places and clothes with its own.
Admins build new outfits right in the chat (top + bottom + level + category) and publish them to `custom_outfits`."""
from __future__ import annotations

import contextvars
import logging
import re
from datetime import datetime

from sqlalchemy import select

_log = logging.getLogger(__name__)

BUILDER_CTX: contextvars.ContextVar = contextvars.ContextVar('photo_builder', default=None)

UNDERWEAR = ('wearing bra and panties underneath, covered intimate areas, no bare breasts, no bare nipples, '
             'no full nudity')
MAX_LEVEL = 5

LOCATIONS = [
    ('bedroom', '🛏 Спальня', 'a cosy bedroom with soft bedding and warm lamp light'),
    ('bath', '🚿 Ванная / Душ', 'a modern bathroom with a glass shower, steam and soft light'),
    ('kitchen', '🍳 Кухня', 'a bright stylish kitchen, morning light'),
    ('mirror', '🪞 Гостиная у зеркала', 'a living room in front of a tall floor mirror'),
    ('balcony', '🌃 Балкон / Ночной город', 'a balcony at night with city lights behind her'),
    ('car', '🚗 Салон авто', 'the front seat of a luxury car, leather interior, evening light'),
    ('beach', '🏖 Пляж / Бассейн', 'a sunny beach by a pool, turquoise water, golden light'),
    ('fitting', '👗 Примерочная', 'a boutique fitting room with a curtain and a big mirror'),
    ('gym', '🏋️ Фитнес-зал', 'a modern gym with mirrors and equipment'),
]

POSES = [
    ('random', '🎲 На вкус героини', ''),
    ('mirror', 'Стоя в полный рост у зеркала', 'standing full-length in front of a mirror, the whole figure in frame'),
    ('mirror_selfie', '🤳 Селфи в зеркале', 'mirror selfie in front of a tall mirror'),
    ('sit', 'Сидя на краю кровати / дивана', 'sitting on the edge of the bed or sofa, legs crossed, leaning slightly forward'),
    ('belly', 'Лёжа на животе с прогибом', 'lying on her belly with an arched back, focus on the curve of her hips and buttocks'),
    ('back', 'Вид сзади вполоборота', 'seen from behind, turned half around, looking back over her shoulder'),
    ('knees', 'На коленях, взгляд снизу вверх', 'kneeling, looking up at the camera from below'),
    ('selfie', 'Крупный план: лицо и декольте',
     'close-up at eye level, focus on her face and neckline, both hands resting on her own body'),
    ('wall', 'Опершись руками о стену / перила', 'leaning with both hands on a wall or railing, back arched'),
]

CATEGORIES = [('casual', 'Повседневка'), ('evening', 'Вечернее и флирт'), ('lingerie', 'Бельё'), ('nude', 'Ню (18+)')]

# V3.116.25 (owner: «куда добавить новую одежду, причёски»): «💇 Причёска» step — the STYLING only; her hair colour and
# length are her identity and never change (the photo passport keeps them). Free, like the rest of the builder.
HAIRSTYLES = [
    ('own', '✨ Как обычно', ''),
    ('loose', 'Распущенные', 'hair worn loose and natural, falling over her shoulders'),
    ('waves', 'Лёгкие волны', 'soft glossy loose waves'),
    ('hollywood', 'Голливудская волна', 'glamorous Hollywood waves swept to one side'),
    ('sleek', 'Гладко и прямо', 'sleek, straight, glossy hair'),
    ('wet', 'Эффект мокрых волос', 'a wet-look hairstyle slicked back from the face'),
    ('pony_high', 'Высокий хвост', 'a high sleek ponytail'),
    ('pony_low', 'Низкий хвост', 'a low elegant ponytail'),
    ('messy_bun', 'Небрежный пучок', 'a messy bun with a few loose strands framing her face'),
    ('chignon', 'Вечерний пучок', 'an elegant low chignon'),
    ('half_up', 'Полураспущенные', 'a half-up, half-down hairstyle'),
    ('braid', 'Коса на плечо', 'one loose braid over her shoulder'),
    ('fishtail', 'Коса «рыбий хвост»', 'a soft fishtail braid'),
    ('two_braids', 'Две косы', 'two loose braids'),
    ('side_part', 'Косой пробор', 'a deep side part with volume'),
    ('tucked', 'За ухо', 'hair tucked behind one ear'),
    ('tousled', 'Взъерошенные «с постели»', 'tousled just-out-of-bed hair'),
    ('volume', 'Пышная укладка', 'a voluminous blow-out'),
    ('clip', 'Заколка-краб', 'hair twisted up with a claw clip'),
    ('scarf', 'Платок на волосах', 'a silk scarf tied in her hair'),
]
# V3.116.31 (owner: «причёски все длинные волосы — добавь и каре и подобные»): «✂️ Стрижки» — a haircut changes the
# LENGTH for this photo (her hair colour stays hers). (id, title, prompt, where the hair ends; '' = her length stays)
HAIRCUTS = [
    ('bob', 'Каре', 'a classic straight chin-length bob haircut with blunt ends', 'at her chin'),
    ('bob_bangs', 'Каре с чёлкой', 'a straight chin-length bob with full blunt bangs', 'at her chin'),
    ('lob', 'Удлинённое каре', 'a sleek long bob (lob) cut just above the shoulders', 'just above her shoulders'),
    ('wavy_bob', 'Каре с волнами', 'a textured wavy chin-length bob with soft tousled waves', 'at her chin'),
    ('french_bob', 'Французское каре', 'a short French bob at cheekbone-to-jaw length with soft wispy bangs',
     'at her jawline'),
    ('angled_bob', 'Каре с удлинением', 'an angled bob — short at the nape, longer toward the chin at the front',
     'at her chin in front and higher at the back'),
    ('stacked_bob', 'Боб', 'a short stacked bob, layered and rounded at the back, ending above the jaw',
     'above her jawline'),
    ('pixie', 'Пикси', 'a short textured pixie cut with a soft side-swept fringe', 'short above her ears and nape'),
    ('shoulder', 'До плеч', 'straight shoulder-length hair, cut evenly at the shoulders', 'at her shoulders'),
    ('shag', 'Шегги', 'a shoulder-length shaggy layered cut with curtain bangs', 'at her shoulders'),
    ('cascade', 'Каскад до ключиц', 'a layered cascade haircut at collarbone length with face-framing layers',
     'at her collarbones'),
    ('curtain_bangs', 'Чёлка-шторка', 'soft curtain bangs parted in the middle, framing her face', ''),
    ('blunt_bangs', 'Прямая чёлка', 'full straight blunt bangs to the brows', ''),
]
_HAIR = {i: p for i, _t, p in HAIRSTYLES}
_HAIR.update({i: p for i, _t, p, _e in HAIRCUTS})
_CUT_ENDS = {p: e for _i, _t, p, e in HAIRCUTS}
# a short cut: the long-hair words of her identity lines go, the negative names long hair
SHORT_CUT_NEGATIVE = ('long hair, hair below the shoulders, hair past the collarbones, ponytail, braid, hair extensions, '
                      'hair tucked into the clothes to look short')
_LONG_HAIR_WORDS = re.compile(
    r'\b(?:very |extra |super |extremely |really )?(?:long|waist[- ]length|hip[- ]length|mid[- ]back(?:[- ]length)?|'
    r'back[- ]length|chest[- ]length|floor[- ]length|shoulder-blade[- ]length)\b,?\s+(?=(?:[\w-]+,?\s+){0,5}?hair\b)',
    re.I)
_LONG_HAIR_TAIL = re.compile(
    r',?\s*(?:falling|flowing|cascading|reaching|spilling|tumbling)\s+(?:down\s+)?(?:to\s+|past\s+|over\s+)?'
    r'(?:her\s+)?(?:waist|hips|mid-back|back|chest|shoulder blades|lower back)\b', re.I)


def is_short_cut(p: str | None) -> bool:
    """A chosen haircut that changes her hair length (not just bangs)."""
    return bool(p and _CUT_ENDS.get(p))


def scrub_long_hair(text: str) -> str:
    """Drop «very long … hair» / «falling to her waist» from her identity lines when he picked a short cut."""
    if not text:
        return text
    return _LONG_HAIR_TAIL.sub('', _LONG_HAIR_WORDS.sub('', text))


def hair_clause(p: str | None) -> str:
    """The prompt line for a chosen styling / haircut ('' = her usual hair). Its own line, so the length cap of the
    image prompt never cuts it off the builder head (V3.116.31)."""
    if not p:
        return ''
    if p in _CUT_ENDS:
        ends = _CUT_ENDS[p]
        if not ends:
            return (f'\nHAIRCUT: {p} — the same hair colour and the same hair length as in her references; '
                    'only the bangs are new.')
        return (f'\nHAIRCUT: {p}. This new haircut overrides the hair length and cut in her reference images and in '
                f'every description of her: her hair now ends {ends} — no long hair, nothing below the '
                f'{"collarbones" if "collarbone" in ends else "shoulders"}, no ponytail, no braid. '
                'Her hair colour and her face stay exactly as in her references.')
    return (f'\nHAIR STYLING: {p} — the same hair colour and the same hair length as in her references, '
            'only the styling changes.')
OTTOMAN_CATEGORIES = [('harem', 'Повседневка гарема'), ('evening', 'Вечерний образ'), ('dance', 'Восточное бельё / танец'),
                      ('hammam', 'Хаммам'), ('nude', 'Ню гарема')]
# the gate scene each category rides on: every existing check (level, Premium, adult, price) stays the same
BASE_SCENE = {'casual': 'outfit', 'evening': 'outfit', 'harem': 'outfit', 'lingerie': 'lingerie', 'dance': 'lingerie',
              'hammam': 'lingerie', 'nude': 'personal'}

# (id, category, level, title, prompt)
BASE_OUTFITS = [
    ('c_sweater', 'casual', 1, 'Оверсайз-свитер и джинсы', 'an oversized soft knit sweater slipping off one shoulder and tight high-waist jeans'),
    ('c_rib', 'casual', 1, 'Топ в рубчик и шортики', 'a tight ribbed home crop top and tiny cotton shorts'),
    ('c_sport', 'casual', 1, 'Спортивный кроп-топ и леггинсы', 'a sports crop top and tight leggings'),
    ('c_sundress', 'casual', 1, 'Лёгкий летний сарафан', 'a light short summer sundress with thin straps'),
    ('c_pajama', 'casual', 1, 'Пижама: майка и шорты', 'cosy satin pajamas, a thin cami top and short shorts'),
    ('c_hoodie', 'casual', 1, 'Худи и велосипедки', 'an oversized hoodie and tight biker shorts'),
    ('c_turtle', 'casual', 2, 'Водолазка без рукавов и мини-юбка', 'a tight sleeveless turtleneck and a mini skirt'),
    ('c_shirt', 'casual', 2, 'Расстёгнутая рубашка и шорты', 'a shirt with the top buttons undone over a bra and short denim shorts'),
    ('e_mini', 'evening', 2, 'Мини-платье с глубоким декольте', 'a tight bodycon mini dress with a deep plunging neckline'),
    ('e_robe', 'evening', 2, 'Шёлковый халатик поверх белья', 'a short silk robe loosely tied over a lace bra and panties'),
    ('e_tennis', 'evening', 2, 'Теннисная юбка и топ', 'a short pleated tennis skirt and a tight crop top'),
    ('e_leather', 'evening', 2, 'Кожаная мини-юбка и боди', 'a leather mini skirt and a tight black bodysuit'),
    ('e_slip', 'evening', 2, 'Атласное платье-комбинация', 'a short satin slip dress with thin straps'),
    ('e_maid', 'evening', 3, 'Игривый костюм горничной', 'a playful short French maid costume with a white apron and stockings'),
    ('e_latex', 'evening', 3, 'Латексный комбинезон', 'a tight glossy black latex catsuit with a zip at the front'),
    ('e_wet', 'evening', 3, 'Мокрая белая майка и мини-шорты', 'a wet white tank top showing the bra through it and tiny shorts'),
    ('l_lace', 'lingerie', 3, 'Кружевной комплект', 'a matching lace bra and panties set'),
    ('l_negligee', 'lingerie', 3, 'Пеньюар поверх белья', 'a sheer short negligee over lace lingerie'),
    ('l_corset', 'lingerie', 3, 'Корсет и чулки на поясе', 'a lace corset, a garter belt and thigh-high stockings'),
    ('l_harness', 'lingerie', 4, 'Портупея поверх кружева', 'a leather body harness over a black lace lingerie set'),
    ('l_bikini', 'lingerie', 4, 'Микро-бикини на завязках', 'a tiny string micro bikini'),
    ('n_shirt', 'nude', 4, 'Мужская рубашка на голое тело', "an unbuttoned men's white shirt over her bare body, nothing underneath"),
    ('n_mesh', 'nude', 4, 'Прозрачная сетчатая туника', 'a see-through fishnet tunic over her bare body'),
    ('n_topless', 'nude', 5, 'Топлес, только кружевной низ', 'topless, only lace panties'),
    ('n_ribbons', 'nude', 5, 'Только ленты и украшения', 'nude except for silk ribbons and jewelry'),
]
OTTOMAN_LOCATIONS = [
    ('ot_harem', '🕌 Покои султана / Гарем', 'an Ottoman sultan harem chamber with marble arches, silk canopies, Persian carpets, embroidered cushions, candles and oil lamps'),
    ('ot_hammam', '♨️ Мраморный хаммам', 'a white carved marble Ottoman hammam with clouds of steam, copper bowls, water, wet skin, light falling from the dome'),
    ('ot_terrace', '🌊 Терраса у Босфора', 'an Ottoman palace terrace by the Bosphorus with marble columns, cypress trees, an oriental fountain, a view of the strait and minarets'),
    ('ot_night', '🌙 Покои фаворитки ночью', "the Ottoman favourite's chambers at night with velvet divans, gold trays of pomegranates, sheer curtains"),
    ('ot_garden', '🌹 Дворцовый сад с розами', 'an Ottoman palace rose garden with a carved gazebo, blooming roses and oriental lanterns'),
]
OTTOMAN_OUTFITS = [
    ('o_kaftan', 'harem', 1, 'Бархатный кафтан, корсет и шаровары', 'a velvet kaftan with gold embroidery, a fitted corset and silk harem trousers'),
    ('o_chiffon', 'evening', 2, 'Шифоновое платье наложницы', 'a sheer chiffon concubine gown with a deep neckline and a belt of gold coins'),
    ('o_dance', 'dance', 3, 'Лиф с изумрудами, вуаль и цепочки', 'a gold-embroidered bodice with emeralds, a sheer veil on the hips and gold chains'),
    ('o_hammam', 'hammam', 4, 'Мокрое шёлковое полотно', 'a thin wet silk cloth on her damp body and many gold bracelets'),
    ('o_nude', 'nude', 5, 'Только золотые цепочки и ленты', 'nude except for gold chains, jewelry and silk ribbons'),
]

TOP_PRESETS = ['Кроп-топ', 'Оверсайз-футболка', 'Шёлковая блузка', 'Кружевной бюстгальтер', 'Корсет',
               'Кожаная куртка поверх топа', 'Худи', 'Восточный расшитый лиф', 'Без верха']
BOTTOM_PRESETS = ['Джинсы с высокой талией', 'Кожаная мини-юбка', 'Джинсовые микро-шорты', 'Обтягивающие леггинсы',
                  'Кружевные трусики', 'Чулки с поясом', 'Шёлковые шаровары', 'Стринги', 'Без низа']
_TOP_EN = {'Кроп-топ': 'a crop top', 'Оверсайз-футболка': 'an oversized t-shirt', 'Шёлковая блузка': 'a silk blouse',
           'Кружевной бюстгальтер': 'a lace bra', 'Корсет': 'a corset',
           'Кожаная куртка поверх топа': 'a leather jacket over a tight top', 'Худи': 'a hoodie',
           'Восточный расшитый лиф': 'an embroidered oriental bodice', 'Без верха': 'topless'}
_BOTTOM_EN = {'Джинсы с высокой талией': 'high-waist jeans', 'Кожаная мини-юбка': 'a leather mini skirt',
              'Джинсовые микро-шорты': 'denim micro shorts', 'Обтягивающие леггинсы': 'tight leggings',
              'Кружевные трусики': 'lace panties', 'Чулки с поясом': 'stockings with a garter belt',
              'Шёлковые шаровары': 'silk harem trousers', 'Стринги': 'a thong', 'Без низа': 'nothing below the waist'}


def _is_ottoman(world: dict | None) -> bool:
    return bool(world) and world.get('world_id') == 'ottoman'


def _world_id(world: dict | None) -> str:
    return (world or {}).get('world_id') or 'default'


def locations(world: dict | None) -> list[dict]:
    if _is_ottoman(world):
        return [{'id': i, 'title': t, 'prompt': p} for i, t, p in OTTOMAN_LOCATIONS]
    if world:
        from services import my_world_wear
        return [{'id': x['id'], 'title': ((x.get('emoji') or '') + ' ' + x['name']).strip(), 'prompt': x['prompt']}
                for x in my_world_wear.scene_items(world)]
    return [{'id': i, 'title': t, 'prompt': p} for i, t, p in LOCATIONS]


def _custom_rows(world_id: str, character_id: str) -> list:
    try:
        from services.db import SessionLocal
        from models.app_models import CustomOutfit as M
        with SessionLocal() as s:
            rows = s.execute(select(M).where(M.world_id == world_id).order_by(M.id)).scalars().all()
            return [r for r in rows if not r.character_id or r.character_id == character_id]
    except Exception:
        _log.warning('custom outfits read failed', exc_info=True)
        return []


def outfits(world: dict | None, character_id: str = '') -> list[dict]:
    base = OTTOMAN_OUTFITS if _is_ottoman(world) else ([] if world else BASE_OUTFITS)
    out = [{'id': i, 'cat': c, 'level': lv, 'title': t, 'prompt': p, 'underwear': lv <= 3} for i, c, lv, t, p in base]
    if world and not _is_ottoman(world):
        # other worlds: their own wardrobe as one «образы мира» category by tier
        from services import my_world_wear
        for n, x in enumerate(my_world_wear.wardrobe_items(world)):
            if x.get('locked') or (x.get('paid_only') and not x.get('owned')):
                continue   # V3.116.26: a world look sold in Магазин shows here once it is his
            out.append({'id': 'mw_' + x['id'], 'cat': 'casual', 'level': min(3, 1 + n // 3), 'title': x['name'],
                        'prompt': x['prompt'], 'underwear': True})
    for r in _custom_rows(_world_id(world), character_id):
        out.append({'id': f'u{r.id}', 'cat': r.category, 'level': int(r.required_level), 'title': r.title,
                    'prompt': r.prompt_description, 'underwear': bool(r.enforce_underwear), 'custom': True})
    return out


def poses(world: dict | None) -> list[tuple]:
    """V3.116.79: «Селфи в зеркале» needs a phone — a themed world has none."""
    from services import wardrobe180
    return [p for p in POSES if p[0] != 'mirror_selfie' or not wardrobe180.modern_closed(world)]


def categories(world: dict | None) -> list[tuple]:
    return OTTOMAN_CATEGORIES if _is_ottoman(world) else CATEGORIES


def lock_note(need: int, have: int) -> str:
    return (f'Откроется на {need} уровне отношений (сейчас {have} ур.). '
            'Общайся чаще или подари подарок, чтобы открыть быстрее!')


def menu(world: dict | None, character_id: str, level: int, unc_on: bool, admin: bool = False) -> dict:
    items = outfits(world, character_id)
    cats = []
    for cid, title in categories(world):
        rows = []
        for o in items:
            if o['cat'] != cid:
                continue
            locked = o['level'] > level
            note = lock_note(o['level'], level) if locked else ''
            if not locked and cid == 'nude' and not unc_on:
                locked, note = True, 'Ню открывается в режиме «Без цензуры».'
            rows.append({'id': o['id'], 'title': o['title'], 'level': o['level'], 'locked': locked, 'note': note,
                         'custom': bool(o.get('custom'))})
        cats.append({'id': cid, 'title': title, 'items': rows})
    out = {'level': level, 'world': _world_id(world), 'locations': [{'id': x['id'], 'title': x['title']} for x in locations(world)],
           'categories': cats, 'poses': [{'id': i, 'title': t} for i, t, _ in poses(world)],
           'hairstyles': [{'id': i, 'title': t, 'group': 'style'} for i, t, _ in HAIRSTYLES]
           + [{'id': i, 'title': t, 'group': 'cut'} for i, t, _p, _e in HAIRCUTS]}
    if admin:
        out['admin'] = {'tops': TOP_PRESETS, 'bottoms': BOTTOM_PRESETS,
                        'mine': [{'id': o['id'], 'title': o['title'], 'cat': o['cat'], 'level': o['level']}
                                 for o in items if o.get('custom')]}
    return out


def custom_prompt(top: str, top_detail: str, bottom: str, bottom_detail: str) -> str:
    t = _TOP_EN.get(top, top or '')
    b = _BOTTOM_EN.get(bottom, bottom or '')
    t = (t + (f' ({top_detail.strip()[:80]})' if (top_detail or '').strip() else '')).strip()
    b = (b + (f' ({bottom_detail.strip()[:80]})' if (bottom_detail or '').strip() else '')).strip()
    return ', '.join(x for x in (t, b) if x)


def outfit_prompt(prompt: str, level: int, underwear: bool | None = None) -> str:
    """Levels 1–3 always keep underwear on — even in the open mode."""
    if (underwear if underwear is not None else level <= 3) or level <= 3:
        return f'{prompt}, {UNDERWEAR}'
    return prompt


def seat_pose(place: str) -> str:
    """V3.116.78 (owner: «в лесу кровать»): his «сидя» sits on what this place really has."""
    from services import place_fit
    special = {'car': 'back in her car seat', 'shower': 'on a small stool', 'bath': 'on the rim of the bath',
               'street': 'on a street bench'}
    seat = special.get(place_fit.kind(place))
    if place_fit.has_bed(place):
        seat = 'on the edge of the bed'
    elif not seat:
        have = place_fit.offers(place)
        seat = ('on a training bench' if re.search(r'\bgym\b', place) else 'on the edge of the sofa' if 'soft' in have
                else 'on a chair' if 'chair' in have else 'on a bench' if 'bench' in have else 'down')
    return f'sitting {seat}, legs crossed, leaning slightly forward'


def compose(world: dict | None, character_id: str, level: int, unc_on: bool, loc_id: str, outfit_id: str,
            pose_id: str, custom: dict | None = None, hair_id: str = '') -> dict:
    """{'scene', 'location', 'outfit', 'pose', 'nude'} or {'error': ...}."""
    loc = next((x for x in locations(world) if x['id'] == loc_id), None)
    if not loc:
        return {'error': 'bad_location'}
    if custom:
        lv = max(1, min(MAX_LEVEL, int(custom.get('level') or 1)))
        cat = str(custom.get('category') or 'casual')
        o = {'cat': cat, 'level': lv, 'underwear': lv <= 3,
             'prompt': custom_prompt(custom.get('top', ''), custom.get('top_detail', ''),
                                     custom.get('bottom', ''), custom.get('bottom_detail', ''))}
    else:
        o = next((x for x in outfits(world, character_id) if x['id'] == outfit_id), None)
        if not o:
            return {'error': 'bad_outfit'}
        if o['level'] > level:
            return {'error': 'locked', 'note': lock_note(o['level'], level)}
        if o['cat'] == 'nude' and not unc_on:
            return {'error': 'nude_needs_uncensored'}
    pose = next((p for i, _t, p in poses(world) if i == pose_id), '')
    pose_fixed = bool(pose)   # V3.114.0: his own pose keeps; the mood then changes only her face
    if not pose:
        import random
        from services import place_fit
        pose = random.choice(place_fit.fit_poses([p for i, _t, p in POSES if p and i != 'mirror_selfie'], loc['prompt']))
    elif pose_id == 'sit':
        pose = seat_pose(loc['prompt'])
    nude = o['cat'] == 'nude' and o['level'] >= 4 and not o['underwear']
    return {'scene': BASE_SCENE.get(o['cat'], 'outfit'), 'location': loc['prompt'],
            'outfit': outfit_prompt(o['prompt'], o['level'], o['underwear']), 'pose': pose, 'nude': nude,
            'ottoman': _is_ottoman(world), 'pose_fixed': pose_fixed, 'hair': _HAIR.get(str(hair_id or ''), '')}


# V3.116.35 (owner's screenshot: «👟 Спортивный костюм» on a kitchen stool — one leg in the track pants, the other
# thigh bare as if in shorts): full-length bottoms cover both legs, said in plain words on the outfit line.
_LONG_BOTTOMS = re.compile(r'\b(track ?pants|sweatpants|joggers|trousers|jeans|leggings|pants)\b', re.I)
_LEGS_OPEN = re.compile(r'\b(?:shorts|skirt|bikini|briefs|panties|thong|nude|naked|bare legs|no (?:pants|trousers|jeans))\b',
                        re.I)


def legs_clause(outfit: str) -> str:
    """' LEGS: …' when the outfit has full-length bottoms and nothing that bares the legs, else ''."""
    o = outfit or ''
    m = _LONG_BOTTOMS.search(o)
    if not m or _LEGS_OPEN.search(o):
        return ''
    # positive words only: «waist» would read as a waist-up crop (seedream_prompt._WAIST_UP), «bare» gets scrubbed
    return (f' LEGS: both of her legs are fully covered by the same full-length {m.group(1)} down to the ankles, '
            'the left leg and the right leg dressed exactly alike.')


def prompt_head(spec: dict) -> str:
    """The first line of the Seedream prompt: his three choices beat every scene/season/level outfit line."""
    if spec.get('kind') == 'scene':   # V3.116.23: «📸 Фото → Выбрать сцену»
        from services import wardrobe180
        return wardrobe180.prompt_head(spec)
    pose = spec['pose']
    try:   # V3.114.0: a random pose gives way to her mood pose; his own pose stays (the face follows the mood)
        from services import mood_service as _ms, mood_visual as _mv
        _m = _ms.PHOTO_MOOD.get()
        if _m is not None:
            pose = (f"{_mv.mood_pose(pose, _m)}; {_mv.layer(_m, 'emotion')}" if spec.get('pose_fixed')
                    else _mv.layer(_m, 'full'))
    except Exception:
        pass
    head = (f"PHOTO BUILDER (overrides every other place, clothing and pose line): LOCATION: {spec['location']}. "
            f"OUTFIT: she wears exactly {spec['outfit']}.{legs_clause(spec['outfit'])} POSE: {pose}.")
    if spec.get('ottoman'):
        from services.my_world import OTTOMAN_POSITIVE, OTTOMAN_NEGATIVE
        head += f' ERA STYLE: {OTTOMAN_POSITIVE}. STRICTLY: {OTTOMAN_NEGATIVE}.'
    head += hair_clause(spec.get('hair'))   # V3.116.31: its own line, last
    return head


# ── admin constructor ──
def save_custom(*, title: str, category: str, level: int, top: str, top_detail: str, bottom: str, bottom_detail: str,
                world_id: str = 'default', character_id: str | None = None) -> dict:
    title = ' '.join(str(title or '').split())[:60]
    if len(title) < 3:
        return {'error': 'title'}
    lv = max(1, min(MAX_LEVEL, int(level or 1)))
    if category == 'nude' and lv < 4:
        lv = 4
    if top == 'Без верха' and lv < 4:
        return {'error': 'top_needs_level4'}
    if bottom == 'Без низа' and lv < 5:
        return {'error': 'bottom_needs_level5'}
    from services.db import SessionLocal
    from models.app_models import CustomOutfit as M
    with SessionLocal() as s:
        row = M(character_id=character_id or None, world_id=world_id or 'default', category=category[:16], title=title,
                top_item=f'{top} {top_detail}'.strip()[:200], bottom_item=f'{bottom} {bottom_detail}'.strip()[:200],
                prompt_description=custom_prompt(top, top_detail, bottom, bottom_detail)[:400],
                required_level=lv, enforce_underwear=lv <= 3, created_at=datetime.utcnow())
        s.add(row)
        s.commit()
        return {'id': f'u{row.id}', 'level': lv}


def delete_custom(outfit_id: str) -> bool:
    try:
        rid = int(str(outfit_id).lstrip('u'))
    except ValueError:
        return False
    from services.db import SessionLocal
    from models.app_models import CustomOutfit as M
    with SessionLocal() as s:
        row = s.get(M, rid)
        if not row:
            return False
        s.delete(row)
        s.commit()
        return True

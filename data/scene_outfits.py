"""V3.116.23: what the heroine wears when the user taps «📸 Фото → Выбрать сцену».

``SCENE_PHOTO_OUTFITS`` — the 20 standard photo scenes, each with a regular
outfit, an 18+ outfit and its own background, so a shower never comes out in a
sweater and a gym never in an evening gown.

``WORLD_SCENE_OUTFIT_MAP`` — inside a themed world the scene's archetype picks
a period-correct look from ``data.wardrobe_catalog`` instead.

``resolve_scene_outfit`` — the single priority rule:
  1. «Раздеть» (force_nude) beats everything;
  2. «👗 Мой текущий наряд» keeps an owned/free outfit (wet on water scenes);
  3. inside a world — the world's look for that archetype;
  4. otherwise the scene's look for her closeness level (18+ variant in uncensored mode).
"""
from __future__ import annotations

import json
from pathlib import Path

from data.wardrobe_catalog import WARDROBE_CATALOG

ARCHETYPES = ('casual_indoor', 'bedroom_night', 'bath_water', 'outdoor_walk', 'formal_feast', 'spicy_intimate')

# scene_id, archetype, button_label, is_outdoor, is_wet, outfit_name_ru, outfit_en, spicy_en, bg_en
# V3.116.29 (owner: «на фото из одежды это платье» — «Свитер и гольфы» came out as a sweater dress): the 18+ look is
# the SAME named garments worn sexier (slipping, sheer, no bra), never a different outfit than the card says
_ROWS = (
    ('home_sofa', 'casual_indoor', '🛋️ Дома на диване', False, False, 'Белый топ и шортики',
     'white sleeveless crew-neck fitted crop top, snug high-waisted white stretch-knit shorts, white ankle socks',
     'the same white sleeveless crew-neck crop top stretched thin with no bra, the same snug white stretch-knit '
     'shorts riding high on bare thighs, white ankle socks',
     'cozy modern living room sofa, soft throw blanket, warm evening floor lamp glow'),
    ('morning_bed', 'bedroom_night', '🛏️ Утро в постели', False, False, 'Шёлковый топ и шорты',
     'delicate ivory silk camisole with thin straps and matching satin lounge shorts, tousled morning hair',
     'the same ivory silk camisole with one thin strap slipped off the shoulder, braless, the silk clinging to her curves, '
     'tiny matching satin lounge shorts, bare legs, sleepy bedroom eyes',
     'sunlit bedroom bed with crisp rumpled white linen sheets, sheer curtains glowing with soft morning light'),
    ('kitchen_cooking', 'casual_indoor', '🍳 На кухне', False, False, 'Топ, шорты и фартук',
     'fitted white ribbed tank top, short light-blue denim shorts, minimalist beige linen waist apron tied snugly',
     'tight thin white ribbed tank top with no bra, tiny light-blue denim shorts, the beige linen apron tied loosely over '
     'them, flour dusting on warm skin',
     'warm modern home kitchen counter, wooden cutting board, morning sunlight through window'),
    ('shower_steam', 'bath_water', '🚿 В душе', False, True, 'Мокрая майка / полотенце',
     'wet white waffle-cotton bath towel wrapped tightly above chest, wet dark hair slicked back, glistening water droplets on shoulders',
     'only a soaked thin white tank top turned see-through and clinging to her bare breasts, nothing else, warm falling '
     'shower water, wet hair clinging to cheeks and shoulders, glistening droplets on flushed skin',
     'steamy glass walk-in shower with dark slate tiles, water spray catching soft warm recessed ceiling glow'),
    ('foam_bath', 'bath_water', '🛁 В ванне с пеной', False, True, 'Плечи над пеной',
     'bare smooth shoulders and collarbones emerging gracefully from thick fluffy white bath foam, hair pinned in messy bun, dewy glowing skin',
     'completely nude submerged to upper chest inside thick glistening soap foam, flushed warm chest and parted wet lips, glistening droplets',
     'freestanding white bathtub filled with dense white foam bubbles, flickering scented candles on marble rim, warm steamy amber light'),
    ('mirror_selfie', 'casual_indoor', '🪞 У зеркала', False, False, 'Кроп-топ и леггинсы',
     'fitted matte-black ribbed square-neck crop top showing slim waist, high-waisted sculpted dark charcoal leggings',
     'tiny sheer black mesh crop top over a black lace bralette, showing her slim waist, glossy skin-tight black leggings '
     'slung low on the hips, tousled hair',
     'her reflection fills a tall bedroom mirror, a tidy modern vanity table behind her, soft warm ambient LED strip lighting'),
    ('gym_workout', 'outdoor_walk', '🏋️ В спортзале', False, True, 'Спортивный топ и леггинсы',
     'sculpted dusty-lavender seamless sports bra and high-waisted contour leggings, light healthy workout glow on skin',
     'sweat-glistening dusty-lavender sports bra pulled low and tight, glossy high-waisted leggings clinging to every '
     'curve, heavy flushed breathing',
     'bright modern fitness studio with racks of dumbbells and full-length mirror wall, crisp natural daylight'),
    ('beach_sunset', 'outdoor_walk', '🏖️ На пляже', True, True, 'Бикини и парео',
     'terracotta minimalist triangle bikini under a breezy sheer white chiffon pareo knotted low on hip, warm sun-kissed sheen on skin',
     'wet tiny string bikini clinging closely with glistening ocean droplets on warm tanned curves, tousled salty hair',
     'sandy tropical beach shoreline at golden sunset, turquoise gentle ocean waves, swaying palm silhouette, warm natural sunset glow'),
    ('pool_day', 'bath_water', '🏊 У бассейна', True, True, 'Купальник изумрудный',
     'sleek emerald-green sculpted one-piece swimsuit with subtle side waist cutouts, sparkling water droplets on shoulders',
     'tiny emerald-green high-cut one-piece swimsuit with a plunging neckline and deep side cutouts, wet and clinging, '
     'glistening pool water drops, wet hair pushed back off face, flushed sunny skin',
     'luxury outdoor infinity pool edge with stone deck, clear sparkling turquoise water reflections, bright warm afternoon sun'),
    ('sauna_spa', 'bath_water', '🧖\u200d♀️ В сауне / СПА', False, True, 'Полотенце СПА',
     'short crisp white waffle-cotton sauna towel tucked snugly across bust, warm rosy dewy skin with light sweat sheen',
     'damp white spa towel fallen loosely around hips, bare glistening back and breasts, warm flushed skin and soft mist',
     'warm cedar wood Finnish sauna bench, glowing heated stones steam haze, soft diffused amber spa lighting'),
    ('restaurant_date', 'formal_feast', '🍷 Ресторан / Свидание', False, False, 'Алое платье-комбинация',
     'deep crimson silk midi slip dress with draped cowl neckline, delicate gold chain necklace, refined evening allure',
     'deep wine-red draped silk dress with slipping thin strap exposing shoulder and cleavage, glossy lips, warm seductive gaze',
     'upscale dimly lit candlelit restaurant booth, wine glasses on white tablecloth, warm bokeh city lights outside window'),
    ('night_club', 'formal_feast', '💃 Ночной клуб', False, False, 'Корсет и кожаная мини',
     'structured matte-black satin bustier corset top and high-waisted dark faux-leather mini skirt, subtle shimmer highlights',
     'tight black satin corset with loosened laces pushing up her cleavage, very short black faux-leather mini skirt, '
     'flushed dance sheen',
     'moody upscale night club VIP lounge with velvet seating, soft magenta and amber volumetric light beams in background'),
    ('car_night', 'outdoor_walk', '🚗 В машине ночью', False, False, 'Косуха и топ',
     'cropped black leather biker jacket worn open over fitted cream ribbed scoop-neck top, slim dark indigo jeans',
     'cropped black leather biker jacket worn open over a tiny sheer cream top with no bra, dark jeans unbuttoned at the '
     'waist, intimate flushed evening look',
     'luxury leather car passenger seat interior at night, rain droplets on glass, glowing bokeh streetlights reflecting inside cabin'),
    ('park_walk', 'outdoor_walk', '🌿 Прогулка в парке', True, False, 'Летний сарафан',
     'blush-pink floral wrap sundress with tied narrow waist and gentle sweetheart neckline, light breezy silhouette',
     'thin damp translucent summer sundress with loosened wrap tie showing lace bra edge and smooth thighs, warm breeze',
     'lush green sunlit city park pathway lined with leafy trees and warm dappled golden afternoon sunlight'),
    ('rooftop_city', 'formal_feast', '🌃 На крыше / Балконе', True, False, 'Чёрное платье и тренч',
     'sleek black silk slip dress under a soft beige trench coat draped casually off bare shoulders, windblown hair',
     'short black silk slip dress with one strap slipping off the shoulder, no bra, the beige trench coat falling open '
     'off bare shoulders in the evening breeze',
     'high-rise rooftop terrace balcony at blue hour night, glass railing overlooking glowing bokeh city skyline'),
    ('office_desk', 'formal_feast', '💼 В офисе', False, False, 'Блузка и юбка-карандаш',
     'pearl-white silk blouse with neatly opened collar and cuffed sleeves, sleek black fitted pencil skirt, sheer dark tights',
     'unbuttoned crisp white silk blouse pushed off shoulders exposing black lace bra, hiked-up tight black pencil skirt',
     'sleek modern executive office at dusk, polished wooden desk, large floor-to-ceiling windows showing city twilight'),
    ('hotel_night', 'bedroom_night', '🏨 В отеле ночью', False, False, 'Кружевной сет и халат',
     'black floral Chantilly lace bralette and briefs under an open sheer black silk kimono robe falling off shoulders',
     'open sheer black silk robe sliding completely off bare flushed skin, only lacy thigh-high stockings and garter belt',
     'upscale modern hotel suite king bed, warm bedside table lamps, panoramic floor window overlooking softly lit night city'),
    ('rain_window', 'casual_indoor', '🌧️ У окна в дождь', False, False, 'Свитер и гольфы',
     'oversized warm dove-grey cashmere knit sweater slipping gently over one bare collarbone, soft knit thigh-high socks',
     'oversized chunky dove-grey knit sweater with long sleeves as her only top (a sweater, not a dress), hem just '
     'covering her hips, sliding off one bare shoulder, braless, soft knit thigh-high socks, bare thighs between the '
     'socks and the hem',
     'cozy wide wooden window sill covered with cushions, raindrops streaking softly down glass pane, muted moody overcast daylight'),
    ('cafe_morning', 'outdoor_walk', '☕ В кофейне', False, False, 'Кардиган и юбка',
     'warm sand-beige fitted ribbed cardigan lightly buttoned, smooth champagne bias-cut satin midi skirt',
     'the sand-beige cardigan unbuttoned low over a delicate ivory lace bralette, short champagne satin skirt, soft '
     'morning glow',
     'cozy European corner cafe marble table with ceramic coffee cup, sunlit glass window framing soft street bokeh'),
    ('private_bedroom', 'spicy_intimate', '🔥 Спальня / Ночь', False, False, 'Пояс, кружево и чулки',
     'black satin balconette bra, matching lace garter belt and sheer black lace-top thigh-high stockings',
     'wearing only a black lace garter belt and sheer black lace-top thigh-high stockings, bare breasts, flushed warm '
     'glistening skin',
     'dim intimate bedroom bed with dark charcoal silk sheets, warm golden bedside candlelight casting soft shadows'),
)

# V3.116.30 (owner: «от уровня близости и одежда должна меняться»): the scene's look follows the closeness level.
# Step 1 = levels 1–2 (the covered version), step 2 = levels 3–5 (the card look above), step 3 = levels 6–10 (the same
# garments worn closer); the 18+ mode starts at step 3 and puts on the 18+ look from level 3. Same named garments per
# scene, so the card always says what she wears.
# scene_id: ((name_ru, outfit_en) for levels 1–2, (name_ru, outfit_en) for levels 6–10)
LEVEL_LOOKS: dict[str, tuple[tuple[str, str], tuple[str, str]]] = {
    'home_sofa': (('Серый топ и шортики',
                   'heather grey sleeveless crew-neck fitted crop top, snug high-waisted heather grey stretch-knit shorts, '
                   'white ankle socks'),
                  ('Боди и гольфы',
                   'soft cream ribbed long-sleeve bodysuit and knit thigh-high socks, curled up on the sofa, bare thighs')),
    'morning_bed': (('Пижама: футболка и брюки', 'fitted ivory cotton pyjama T-shirt and long ivory pyjama trousers, tousled morning hair'),
                    ('Мужская рубашка',
                     "oversized white men's dress shirt unbuttoned low over a lace-trimmed camisole, bare legs, tousled morning hair")),
    'kitchen_cooking': (('Футболка, джинсы и фартук', 'fitted white T-shirt, high-waisted light-blue jeans, minimalist beige '
                         'linen apron tied at the waist'),
                        ('Майка, мини-шорты и фартук', 'tight thin white ribbed tank top, tiny light-blue denim shorts, the '
                         'beige linen apron tied loosely over them')),
    'shower_steam': (('Халат после душа', 'thick white waffle-cotton bathrobe tied closed at the waist, wet hair slicked back, '
                      'water droplets on her neck'),
                     ('Короткое полотенце', 'short wet white towel wrapped low above her chest, wet hair, glistening water '
                      'droplets on bare shoulders and legs')),
    'foam_bath': (('Пена и тюрбан',
                   'thick white bath foam up to her shoulders, a soft white towel wrapped as a turban on her head, rosy dewy skin'),
                  ('Пена и чокер',
                   'bare shoulders above thick glistening white bath foam, a black velvet choker with a tiny pendant, hair swept up, candlelight')),
    'mirror_selfie': (('Лонгслив и леггинсы', 'fitted black ribbed long-sleeve top and high-waisted charcoal leggings'),
                      ('Мини-кроп и лосины', 'tiny fitted black crop top baring her slim waist, glossy skin-tight black '
                       'leggings slung low on the hips')),
    'gym_workout': (('Футболка и леггинсы', 'fitted dusty-lavender athletic T-shirt and high-waisted contour leggings, light workout glow'),
                    ('Спортивный топ и шортики', 'dusty-lavender sports bra and tiny high-cut workout shorts, sweat-glistening skin')),
    'beach_sunset': (('Купальник и рубашка', 'terracotta one-piece swimsuit with a light white linen shirt worn open over it, '
                      'sun-kissed skin'),
                     ('Бикини-стринги и парео', 'tiny terracotta string bikini, a sheer white pareo slipping off her hip, '
                      'sun-kissed glistening skin')),
    'pool_day': (('Закрытый купальник', 'sleek emerald-green one-piece swimsuit with a modest neckline and a light sarong tied '
                  'at the waist'),
                 ('Купальник с вырезами', 'emerald-green high-cut one-piece swimsuit with a plunging neckline and deep side '
                  'cutouts, wet and clinging')),
    'sauna_spa': (('Длинное полотенце', 'long white waffle-cotton spa towel wrapped from chest to knees, warm rosy skin'),
                  ('Короткое полотенце', 'very short white sauna towel tucked loosely across her bust, flushed glistening skin '
                   'with a light sweat sheen')),
    'restaurant_date': (('Алое платье миди', 'deep crimson satin midi dress with a modest boat neckline and sleeves, delicate '
                         'gold chain necklace'),
                        ('Алое платье с разрезом', 'deep crimson silk slip dress with a plunging cowl neckline and a high '
                         'thigh slit, glossy lips')),
    'night_club': (('Атласный топ и кожаная юбка', 'black fitted satin top and a dark faux-leather midi skirt, a cropped blazer '
                    'over her shoulders'),
                   ('Тугой корсет и мини', 'tight black satin corset pushing up her cleavage and a very short black '
                    'faux-leather mini skirt')),
    'car_night': (('Косуха и джинсы', 'black leather biker jacket zipped halfway over a cream ribbed top, slim dark indigo jeans'),
                  ('Косуха и кожаные брюки',
                   'cropped black leather biker jacket open over a tiny black crop top and skin-tight black leather trousers')),
    'park_walk': (('Сарафан и кардиган', 'blush-pink floral midi sundress with a light white cardigan, white sneakers'),
                  ('Короткий сарафан', 'short blush-pink floral wrap sundress with a deep sweetheart neckline, the light skirt '
                   'fluttering above bare thighs')),
    'rooftop_city': (('Тренч и водолазка',
                      'cream turtleneck sweater and tailored black trousers under a beige trench coat belted at the waist, windblown hair'),
                     ('Топ и кожаные брюки',
                      'black satin camisole top and high-waisted black leather trousers, the beige trench coat draped off her shoulders, windblown hair')),
    'office_desk': (('Блузка и юбка-миди', 'pearl-white silk blouse buttoned up, black tailored midi skirt'),
                    ('Блузка нараспашку и юбка', 'white silk blouse unbuttoned low showing deep cleavage, tight black pencil '
                     'skirt with a high slit')),
    'hotel_night': (('Шёлковая пижама', 'black silk pyjama shirt and long black silk pyjama trousers, the shirt buttoned'),
                    ('Кружевное боди и халат', 'black lace bodysuit under a sheer black silk kimono robe sliding off her shoulders')),
    'rain_window': (('Свитер и леггинсы', 'warm dove-grey cashmere knit sweater and soft charcoal leggings, knit socks'),
                    ('Боди и кардиган',
                     'soft dove-grey ribbed bodysuit under a long open cream cardigan slipping off one shoulder, knit socks, bare legs')),
    'cafe_morning': (('Свитер и джинсы',
                      'cream cable-knit sweater and dark blue straight-leg jeans, white sneakers, a cup of cappuccino'),
                     ('Топ и атласная мини',
                      'off-shoulder ivory knit top and a short champagne satin skirt, delicate gold necklace')),
    'private_bedroom': (('Шёлковая пижама', 'black silk pyjama camisole and long black silk trousers'),
                        ('Красное кружево и чулки',
                         'crimson lace balconette bra, matching lace garter belt and sheer lace-top thigh-high stockings, dim candlelight')),
}
# V3.116.33 (owner: «локаций для фото больше»): +26 scenes live in data.scene_outfits_more
from data import scene_outfits_more as _more  # noqa: E402

_ROWS = _ROWS + _more.ROWS_MORE
LEVEL_LOOKS.update(_more.LEVEL_LOOKS_MORE)

# V3.116.80 (owner: «каждый ур была новая одежда»): every closeness level 1..10 puts on a look of its own.
# Levels 1 / 3 / 6 are the earlier looks (LEVEL_LOOKS pair and the card row), the other seven live in
# data/scene_level_looks.json together with the 18+ way of wearing the same garments.
TOP_LEVEL = 10
_LADDER: dict[str, dict] = json.loads(Path(__file__).with_name('scene_level_looks.json').read_text(encoding='utf-8'))


def look_step(level: int | None) -> int:
    """The ladder step 1..10 of a closeness level; None = no level known (the card look, as before V3.116.30)."""
    if level is None:
        return 3
    return max(1, min(TOP_LEVEL, int(level or 1)))


def level_look(scene_id: str, step: int, spicy: bool = False) -> tuple[str, str]:
    """(outfit_en, name_ru) of a scene at a ladder step; spicy = the same garments worn the 18+ way."""
    sc = SCENE_PHOTO_OUTFITS[scene_id]
    ladder = _LADDER.get(scene_id)
    if step == 3 or not ladder:
        name, en, hot = sc['outfit_name_ru'], sc['outfit_prompt_en'], sc['outfit_prompt_spicy_en']
    elif step in (1, 6):
        first = step == 1
        name, en = LEVEL_LOOKS[scene_id][0 if first else 1]
        hot = ladder['spicy1' if first else 'spicy6']
    else:
        it = ladder[str(step)]
        name, en, hot = it['name'], it['en'], it['spicy']
    return (hot, name + ' (18+)') if spicy else (en, name)


def next_look(scene_id: str, step: int, spicy: bool) -> tuple[str, int]:
    """(name_ru, level) of the look the next closeness level opens, ('', 0) at the top."""
    if step >= TOP_LEVEL:
        return '', 0
    return level_look(scene_id, step + 1, spicy)[1], step + 1


SCENE_PHOTO_OUTFITS: dict[str, dict] = {
    sid: {
        'scene_id': sid,
        'archetype': arch,
        'button_label': label,
        'is_outdoor': outdoor,
        'is_wet_scene': wet,
        'outfit_name_ru': name_ru,
        'outfit_prompt_en': outfit,
        'outfit_prompt_spicy_en': spicy,
        'scene_bg_en': bg,
    }
    for sid, arch, label, outdoor, wet, name_ru, outfit, spicy, bg in _ROWS
}

# Scenes that make no sense inside a historical / fantasy world: they are
# hidden from the photo sheet while a world is active.
MODERN_ONLY_SCENES = frozenset({'car_night', 'office_desk', 'gym_workout', 'night_club', 'mirror_selfie'}) | _more.MODERN_ONLY_MORE

WORLD_SCENE_OUTFIT_MAP: dict[str, dict[str, str]] = {
    'medieval': {
        'casual_indoor': 'med_05', 'bedroom_night': 'med_03', 'bath_water': 'med_13',
        'outdoor_walk': 'med_07', 'formal_feast': 'med_02', 'spicy_intimate': 'med_15',
    },
    'new_world_colonies': {
        'casual_indoor': 'nw_02', 'bedroom_night': 'nw_10', 'bath_water': 'nw_15',
        'outdoor_walk': 'nw_16', 'formal_feast': 'nw_01', 'spicy_intimate': 'nw_20',
    },
    'cyberpunk': {
        'casual_indoor': 'cyber_03', 'bedroom_night': 'cyber_18', 'bath_water': 'cyber_01',
        'outdoor_walk': 'cyber_14', 'formal_feast': 'cyber_02', 'spicy_intimate': 'cyber_20',
    },
    'scifi_space': {
        'casual_indoor': 'sci_15', 'bedroom_night': 'sci_18', 'bath_water': 'sci_07',
        'outdoor_walk': 'sci_01', 'formal_feast': 'sci_13', 'spicy_intimate': 'sci_20',
    },
    'vampire_gothic': {
        'casual_indoor': 'vamp_01', 'bedroom_night': 'vamp_04', 'bath_water': 'vamp_11',
        'outdoor_walk': 'vamp_08', 'formal_feast': 'vamp_06', 'spicy_intimate': 'vamp_02',
    },
    'oriental_asia': {
        'casual_indoor': 'asia_03', 'bedroom_night': 'asia_09', 'bath_water': 'asia_18',
        'outdoor_walk': 'asia_01', 'formal_feast': 'asia_02', 'spicy_intimate': 'asia_13',
    },
}

# 18+ override for the night bedroom of the New World (the ТЗ: «в 18+ — nw_04»).
WORLD_SPICY_OVERRIDE = {'new_world_colonies': 'nw_04'}

WET_SUFFIX = ', damp wet fabric clinging naturally, sparkling water droplets on skin'
WORLD_WET_SOFT = ', wet clinging fabric, water droplets glistening on bare shoulders and collarbones'
NUDE_BASE = 'completely nude, bare breasts, flushed warm skin'
NUDE_WATER = 'completely nude, glistening wet warm skin, bare breasts, water droplets, soft dewy glow'

# Worlds whose water scenes get the soft «wet clinging fabric» modifier.
SOFT_WORLD_WET = frozenset({'cyberpunk', 'scifi_space', 'vampire_gothic', 'oriental_asia'})


def scene(scene_id: str | None) -> dict | None:
    if not scene_id:
        return None
    return SCENE_PHOTO_OUTFITS.get(str(scene_id))


def resolve_scene_outfit(
    scene_id: str,
    chat_mode: str,
    photo_outfit_mode: str,
    current_outfit_id: str | None = None,
    world_id: str | None = None,
    unlocked_outfit_ids: set[str] | None = None,
    force_nude: bool = False,
    level: int | None = None,
) -> tuple[str, str, bool]:
    """Return ``(outfit_prompt_en, outfit_label_ru, is_outdoor)``.

    ``chat_mode`` is ``"romance"`` or ``"uncensored_18"``;
    ``photo_outfit_mode`` is ``"scene_auto"`` or ``"keep_current"``.
    """
    sc = SCENE_PHOTO_OUTFITS[scene_id]
    wet = bool(sc['is_wet_scene'])
    outdoor = bool(sc['is_outdoor'])
    wet_suffix = WET_SUFFIX if wet else ''
    spicy = chat_mode == 'uncensored_18'

    # 1. An explicit «Раздеть».
    if force_nude:
        return NUDE_BASE + wet_suffix, 'Без одежды', outdoor

    # 2. «👗 Мой текущий наряд» — only a free or owned outfit.
    if photo_outfit_mode == 'keep_current' and current_outfit_id in WARDROBE_CATALOG:
        item = WARDROBE_CATALOG[current_outfit_id]
        allowed = (int(item['price_peaches']) == 0 and not item['paid_only']) or bool(
            unlocked_outfit_ids and current_outfit_id in unlocked_outfit_ids
        )
        if allowed:
            return item['prompt_en'] + wet_suffix, item['button_label'], outdoor

    # 3. «✨ Одежда под сцену» inside a themed world.
    if world_id and world_id in WORLD_SCENE_OUTFIT_MAP:
        if spicy and wet:
            return NUDE_WATER, 'Без одежды (вода)', outdoor
        mapped = WORLD_SCENE_OUTFIT_MAP[world_id][sc['archetype']]
        if spicy and sc['archetype'] == 'spicy_intimate' and world_id in WORLD_SPICY_OVERRIDE:
            mapped = WORLD_SPICY_OVERRIDE[world_id]
        item = WARDROBE_CATALOG[mapped]
        suffix = (WORLD_WET_SOFT if world_id in SOFT_WORLD_WET else WET_SUFFIX) if wet else ''
        return item['prompt_en'] + suffix, item['button_label'], outdoor

    # 4. «✨ Одежда под сцену» in the ordinary chat — a look of its own on every closeness level.
    outfit, name = level_look(scene_id, look_step(level), spicy)
    return outfit, name, outdoor


def scene_outfit_label(scene_id: str, world_id: str | None = None, level: int | None = None,
                       spicy: bool = False) -> str:
    """The «Образ: …» line for a scene card in scene_auto mode."""
    sc = SCENE_PHOTO_OUTFITS[scene_id]
    if not (world_id and world_id in WORLD_SCENE_OUTFIT_MAP) and level is not None:
        return level_look(scene_id, look_step(level), spicy)[1]
    if world_id and world_id in WORLD_SCENE_OUTFIT_MAP:
        mapped = WORLD_SCENE_OUTFIT_MAP[world_id][sc['archetype']]
        lab = WARDROBE_CATALOG[mapped]['button_label']
        head, _, tail = lab.partition(' ')
        return tail or lab
    return sc['outfit_name_ru']

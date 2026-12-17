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
  4. otherwise the scene's own outfit (18+ variant in uncensored mode).
"""
from __future__ import annotations

from data.wardrobe_catalog import WARDROBE_CATALOG

ARCHETYPES = ('casual_indoor', 'bedroom_night', 'bath_water', 'outdoor_walk', 'formal_feast', 'spicy_intimate')

# scene_id, archetype, button_label, is_outdoor, is_wet, outfit_name_ru, outfit_en, spicy_en, bg_en
_ROWS = (
    ('home_sofa', 'casual_indoor', '🛋️ Дома на диване', False, False, 'Свитер с плеча и шорты',
     'cozy oversized cream knit sweater slipping off one bare shoulder, soft ribbed charcoal knit lounge shorts',
     'open thin silk lounge cardigan slipping off bare shoulders over sheer black lace bralette, bare thighs',
     'cozy modern living room sofa, soft throw blanket, warm evening floor lamp glow'),
    ('morning_bed', 'bedroom_night', '🛏️ Утро в постели', False, False, 'Шёлковый топ и шорты',
     'delicate ivory silk camisole with thin straps and matching satin lounge shorts, tousled morning hair',
     'crumpled unbuttoned oversized white cotton shirt slipping loosely off shoulders, bare legs and cleavage, sleepy bedroom eyes',
     'sunlit bedroom bed with crisp rumpled white linen sheets, sheer curtains glowing with soft morning light'),
    ('kitchen_cooking', 'casual_indoor', '🍳 На кухне', False, False, 'Топ, шорты и фартук',
     'fitted white ribbed tank top, short light-blue denim shorts, minimalist beige linen waist apron tied snugly',
     'minimal white linen apron worn loosely over matching black lace bralette and cheeky panties, flour dusting on warm skin',
     'warm modern home kitchen counter, wooden cutting board, morning sunlight through window'),
    ('shower_steam', 'bath_water', '🚿 В душе', False, True, 'Мокрая майка / полотенце',
     'wet white waffle-cotton bath towel wrapped tightly above chest, wet dark hair slicked back, glistening water droplets on shoulders',
     'completely nude under warm falling shower water, wet hair clinging to cheeks and shoulders, glistening water droplets on bare breasts and flushed skin',
     'steamy glass walk-in shower with dark slate tiles, water spray catching soft warm recessed ceiling glow'),
    ('foam_bath', 'bath_water', '🛁 В ванне с пеной', False, True, 'Плечи над пеной',
     'bare smooth shoulders and collarbones emerging gracefully from thick fluffy white bath foam, hair pinned in messy bun, dewy glowing skin',
     'completely nude submerged to upper chest inside thick glistening soap foam, flushed warm chest and parted wet lips, glistening droplets',
     'freestanding white bathtub filled with dense white foam bubbles, flickering scented candles on marble rim, warm steamy amber light'),
    ('mirror_selfie', 'casual_indoor', '🪞 Селфи в зеркале', False, False, 'Кроп-топ и леггинсы',
     'fitted matte-black ribbed square-neck crop top showing slim waist, high-waisted sculpted dark charcoal leggings',
     'sheer black floral lace lingerie bodysuit with boned waist highlighting hourglass curves, tousled hair',
     'tall bedroom mirror reflection, tidy modern vanity table behind, soft warm ambient LED strip lighting'),
    ('gym_workout', 'outdoor_walk', '🏋️ В спортзале', False, True, 'Спортивный топ и леггинсы',
     'sculpted dusty-lavender seamless sports bra and high-waisted contour leggings, light healthy workout glow on skin',
     'wet sweat-glistening minimalist black sports bralette pulled slightly low and tight high-cut biker shorts, heavy flushed breathing',
     'bright modern fitness studio with racks of dumbbells and full-length mirror wall, crisp natural daylight'),
    ('beach_sunset', 'outdoor_walk', '🏖️ На пляже', True, True, 'Бикини и парео',
     'terracotta minimalist triangle bikini under a breezy sheer white chiffon pareo knotted low on hip, warm sun-kissed sheen on skin',
     'wet tiny string bikini clinging closely with glistening ocean droplets on warm tanned curves, tousled salty hair',
     'sandy tropical beach shoreline at golden sunset, turquoise gentle ocean waves, swaying palm silhouette, warm natural sunset glow'),
    ('pool_day', 'bath_water', '🏊 У бассейна', True, True, 'Купальник изумрудный',
     'sleek emerald-green sculpted one-piece swimsuit with subtle side waist cutouts, sparkling water droplets on shoulders',
     'tiny glossy black wet-look string bikini glistening with pool water drops, wet hair pushed back off face, flushed sunny skin',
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
     'fitted glossy sequined mini dress clinging tightly to curves with plunging cowl neckline and slipping strap, flushed dance sheen',
     'moody upscale night club VIP lounge with velvet seating, soft magenta and amber volumetric light beams in background'),
    ('car_night', 'outdoor_walk', '🚗 В машине ночью', False, False, 'Косуха и топ',
     'cropped black leather biker jacket worn open over fitted cream ribbed scoop-neck top, slim dark indigo jeans',
     'open black leather jacket over sheer black lace bralette with unbuttoned jeans waist, intimate flushed evening look',
     'luxury leather car passenger seat interior at night, rain droplets on glass, glowing bokeh streetlights reflecting inside cabin'),
    ('park_walk', 'outdoor_walk', '🌿 Прогулка в парке', True, False, 'Летний сарафан',
     'blush-pink floral wrap sundress with tied narrow waist and gentle sweetheart neckline, light breezy silhouette',
     'thin damp translucent summer sundress with loosened wrap tie showing lace bra edge and smooth thighs, warm breeze',
     'lush green sunlit city park pathway lined with leafy trees and warm dappled golden afternoon sunlight'),
    ('rooftop_city', 'formal_feast', '🌃 На крыше / Балконе', True, False, 'Чёрное платье и тренч',
     'sleek black silk slip dress under a soft beige trench coat draped casually off bare shoulders, windblown hair',
     'open satin kimono robe fluttering over sheer black lace bralette and high-cut bottoms against evening breeze',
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
     'loose thin cream knit sweater worn solo sliding halfway off bare shoulder, bare thighs, soft misty glowing skin',
     'cozy wide wooden window sill covered with cushions, raindrops streaking softly down glass pane, muted moody overcast daylight'),
    ('cafe_morning', 'outdoor_walk', '☕ В кофейне', False, False, 'Кардиган и юбка',
     'warm sand-beige fitted ribbed cardigan lightly buttoned, smooth champagne bias-cut satin midi skirt',
     'thin unbuttoned cream cardigan revealing delicate ivory lace bralette, soft morning blush, natural warm curves',
     'cozy European corner cafe marble table with ceramic coffee cup, sunlit glass window framing soft street bokeh'),
    ('private_bedroom', 'spicy_intimate', '🔥 Спальня / Ночь', False, False, 'Пояс, кружево и чулки',
     'black satin balconette bra, matching lace garter belt and sheer black lace-top thigh-high stockings',
     'completely nude, bare breasts, flushed warm glistening skin, wearing only sheer black lace-top thigh-high stockings',
     'dim intimate bedroom bed with dark charcoal silk sheets, warm golden bedside candlelight casting soft shadows'),
)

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
MODERN_ONLY_SCENES = frozenset({'car_night', 'office_desk', 'gym_workout', 'night_club', 'mirror_selfie'})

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

    # 4. «✨ Одежда под сцену» in the ordinary chat.
    if spicy:
        return sc['outfit_prompt_spicy_en'], sc['outfit_name_ru'] + ' (18+)', outdoor
    return sc['outfit_prompt_en'], sc['outfit_name_ru'], outdoor


def scene_outfit_label(scene_id: str, world_id: str | None = None) -> str:
    """The «Образ: …» line for a scene card in scene_auto mode."""
    sc = SCENE_PHOTO_OUTFITS[scene_id]
    if world_id and world_id in WORLD_SCENE_OUTFIT_MAP:
        mapped = WORLD_SCENE_OUTFIT_MAP[world_id][sc['archetype']]
        lab = WARDROBE_CATALOG[mapped]['button_label']
        head, _, tail = lab.partition(' ')
        return tail or lab
    return sc['outfit_name_ru']

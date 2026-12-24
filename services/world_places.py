"""V3.116.17 (owner: «надо проработать миры которые есть»): every preset world gets fixed places in the world bar.

Before, only «Средневековье» and «Новый Свет» kept the place he picked; in the other seven worlds the photo
background was a random scene of the world, and the chat did not know where they were. Now the picked place is saved
per pair (custom_config_json['current_location'], the same as the medieval world), goes into the chat prompt and is
the background of every world photo until he picks another one.

PLACES[world_id] = {key: (ru label, en label, Seedream background, chat story, outdoor)}; the first key is the default.
Keys are unique across all worlds (my_world.is_place_key looks them up without the world id).
"""
from __future__ import annotations

PLACES: dict[str, dict[str, tuple[str, str, str, str, bool]]] = {
    'dark_fantasy': {
        'df_tower': ('🗼 Башня мага', '🗼 Wizard tower',
                     'ancient candlelit wizard tower chamber, rough stone walls lined with old leather books and glowing '
                     'violet runes, brass astrolabe, a velvet daybed, hundreds of melting candles, arcane purple glow',
                     'the wizard tower chamber: shelves of old books, glowing runes, a velvet daybed, hundreds of candles',
                     False),
        'df_forest': ('🌲 Волшебный лес', '🌲 Enchanted forest',
                      'enchanted forest clearing at night, giant ancient trees with glowing blue moss, floating golden '
                      'fireflies, silver moonlight, soft mist over ferns',
                      'an enchanted forest clearing at night: glowing moss, fireflies, moonlight and mist',
                      True),
        'df_castle': ('🦇 Замок вампира', '🦇 Vampire castle',
                      'gothic vampire castle bedchamber, black stone arches, red velvet canopy bed, tall stained glass window '
                      'with a crimson moon, wrought-iron candelabras, dark romantic candlelight',
                      'the bedchamber of a vampire castle: black stone arches, a red velvet canopy bed, a crimson moon in '
                      'the stained glass', False),
        'df_grotto': ('🧝 Эльфийская купальня', '🧝 Elven bathing grotto',
                      'elven moonlit bathing pool inside a white marble grotto, crystal clear water, white lotus flowers, '
                      'glowing blue crystals, a thin waterfall veil of mist',
                      'the elven bathing grotto: a clear moonlit pool, lotus flowers, glowing crystals, a thin waterfall',
                      False),
        'df_witch': ('🔮 Хижина ведьмы', '🔮 Witch cottage',
                     'witch cottage interior, dried herbs hanging from timber beams, a bubbling cauldron over the hearth, '
                     'candles and crystals on shelves, a thick fur rug, warm orange firelight',
                     "the witch's cottage: herbs under the beams, a cauldron on the hearth, crystals, a fur rug by the fire",
                     False),
        'df_ruins': ('🐉 Руины у логова дракона', "🐉 Ruins by the dragon's lair",
                     'ancient temple ruins on a cliff at sunset, broken white marble columns, scattered gold coins, '
                     'a distant dragon silhouette in a fiery orange sky',
                     "ancient temple ruins on a cliff by the dragon's lair: broken columns, scattered gold, a fiery sky",
                     True),
    },
    'space': {
        'sp_cabin': ('🚀 Каюта', '🚀 Cabin',
                     'starship crew cabin, sleek white and chrome panels, soft blue ambient light strips, a large porthole '
                     'with stars and a pink nebula, a compact bed with grey sheets',
                     'her starship cabin: white panels, soft blue light, a porthole full of stars, a narrow bed', False),
        'sp_deck': ('🪐 Обзорная палуба', '🪐 Observation deck',
                    'glass observation deck of a starship above a ringed alien planet, panoramic window, soft purple '
                    'planet glow, minimalist white lounge seats',
                    'the glass observation deck above a ringed planet: a panoramic window, purple planet light, lounge seats',
                    False),
        'sp_medbay': ('💉 Медотсек', '💉 Med bay',
                      'futuristic starship medical bay, glossy white capsule bed, holographic monitors with soft cyan light, '
                      'clean sterile surfaces, a quiet hum of machines',
                      'the med bay: a white capsule bed, cyan holograms, sterile light, nobody else on shift', False),
        'sp_garden': ('🌿 Оранжерея', '🌿 Hydroponic garden',
                      'starship hydroponic garden bay, rows of lush green plants under violet grow lights, humid air with '
                      'fine mist, metal walkways',
                      'the hydroponic garden: lush plants under violet lamps, warm humid air, metal walkways', False),
        'sp_bridge': ('🛸 Капитанский мостик', '🛸 Command bridge',
                      'starship command bridge at night shift, captain chair, glowing control consoles, wide front '
                      'viewscreen with hyperspace starlines, dim red ambient light',
                      'the command bridge on the night shift: the captain chair, glowing consoles, hyperspace on the screen',
                      False),
        'sp_planet': ('🏜 Поверхность планеты', '🏜 Planet surface',
                      'alien planet surface at twilight, tall glowing crystal rock formations, two moons in a violet sky, '
                      'a landed shuttle in the background',
                      'the surface of an alien planet at twilight: glowing crystals, two moons, their shuttle nearby', True),
    },
    'cyberpunk': {
        'cp_penthouse': ('🌃 Пентхаус', '🌃 Penthouse',
                         'neon-lit penthouse above a rainy megacity, floor-to-ceiling windows with holographic skyline, '
                         'black leather sofa, chrome and glass, pink and cyan neon reflections',
                         'a penthouse above the rainy megacity: glass walls, the neon skyline, black leather and chrome',
                         False),
        'cp_bar': ('🍸 Неоновый бар', '🍸 Neon bar',
                   'cyberpunk neon bar, glowing pink and cyan signs, chrome counter, holographic drink menus, light smoky '
                   'haze, empty bar stools',
                   'a neon bar: pink and cyan signs, a chrome counter, holographic menus, smoky haze', False),
        'cp_capsule': ('🛏 Капсульный отель', '🛏 Capsule hotel',
                       'cyberpunk capsule hotel pod, compact glowing bed pod with pink neon strip lights, a small screen, '
                       'a rain-streaked window onto the megacity',
                       'a capsule hotel pod: a narrow bed in pink neon, a tiny screen, rain on the window', False),
        'cp_roof': ('🌧 Крыша под дождём', '🌧 Rainy rooftop',
                    'rainy megacity rooftop at night, wet reflective concrete, giant holographic billboards, neon glow '
                    'in puddles, flying cars far in the distance',
                    'a rainy rooftop at night: wet concrete, giant hologram billboards, neon in the puddles', True),
        'cp_club': ('💿 VIP в подпольном клубе', '💿 Underground club VIP',
                    'empty VIP booth of an underground cyberpunk club, purple velvet seats, laser beams, glowing purple '
                    'haze, chrome table with drinks',
                    'the VIP booth of an underground club: purple velvet, lasers, haze, bass through the walls', False),
        'cp_clinic': ('🦾 Клиника имплантов', '🦾 Implant clinic',
                      'cyberpunk ripperdoc clinic, chrome reclining chair, robotic arms, green holographic body scans, '
                      'dim neon light',
                      "a ripperdoc's implant clinic: a chrome chair, robotic arms, green body scans, dim neon", False),
    },
    'pirates': {
        'pr_cabin': ('⚓ Каюта капитана', "⚓ Captain's cabin",
                     'captain cabin of a wooden pirate ship, sea maps on the oak table, brass lanterns, stern windows over '
                     'the moonlit sea, an open chest of gold',
                     "the captain's cabin: sea maps, brass lanterns, stern windows over the moonlit sea, a chest of gold",
                     False),
        'pr_island': ('🏝 Остров', '🏝 Island',
                      'moonlit tropical island beach, white sand, leaning palm trees, gentle waves, a small campfire',
                      'a moonlit island beach: white sand, palms, gentle waves, a small campfire', True),
        'pr_deck': ('⛵ Палуба', '⛵ Deck',
                    'deck of a wooden pirate ship at sunset, ropes and rigging, black sails, the ship wheel, golden ocean',
                    'the deck at sunset: ropes, black sails, the wheel, the golden sea', True),
        'pr_tavern': ('🍺 Портовая таверна', '🍺 Port tavern',
                      'smoky pirate port tavern, rum barrels, rough wooden tables, oil lanterns, fishing nets on the beams',
                      'a smoky port tavern: rum barrels, rough tables, lanterns, nets on the beams', False),
        'pr_cave': ('💰 Пещера с сокровищами', '💰 Treasure cave',
                    'hidden sea cave with a treasure chest overflowing with gold coins and pearls, torchlight on wet rock, '
                    'turquoise water',
                    'a hidden sea cave: a chest of gold and pearls, torchlight on wet rock, turquoise water', False),
        'pr_lagoon': ('🌊 Лагуна с водопадом', '🌊 Waterfall lagoon',
                      'secluded jungle lagoon with a waterfall, turquoise water, lush tropical plants, sunbeams',
                      'a secluded jungle lagoon under a waterfall: turquoise water, lush plants, sunbeams', True),
    },
    'zombie': {
        'zb_barricade': ('🏚 Баррикада', '🏚 Barricade',
                         'a barricaded abandoned apartment lit by a camping lantern, boarded windows, a mattress, '
                         'canned food on the table',
                         'their barricaded flat: boarded windows, a camping lantern, a mattress, canned food', False),
        'zb_bunker': ('🛡 Бункер', '🛡 Bunker',
                      'a hidden concrete bunker room with a bed, cans on metal shelves and a dim lamp',
                      'a hidden concrete bunker: a bed, cans on shelves, a dim lamp, a heavy steel door', False),
        'zb_mall': ('🏬 Крыша ТЦ', '🏬 Mall rooftop',
                    'a quiet abandoned mall rooftop at dusk with a small camp, a tent, a campfire and the dead city skyline',
                    'the roof of a dead mall at dusk: a tent, a small campfire, the silent city below', True),
        'zb_gas': ('⛽ Заправка', '⛽ Gas station',
                   'an empty roadside gas station at golden hour, an old pickup truck by the pumps',
                   'an empty roadside gas station at golden hour: rusty pumps, their old pickup', True),
        'zb_pharmacy': ('💊 Аптека', '💊 Pharmacy',
                        'a looted pharmacy with half-empty shelves and soft light through dusty blinds',
                        'a looted pharmacy: half-empty shelves, dusty blinds, soft light', False),
        'zb_motel': ('🏨 Мотель', '🏨 Motel',
                     'a quiet abandoned motel room with a neon sign flickering outside the window, a wide bed',
                     'an abandoned motel room: a wide bed, a neon sign flickering outside', False),
        'zb_metro': ('🚇 Метро-убежище', '🚇 Metro shelter',
                     'an abandoned metro platform turned into a shelter, string lights and mattresses',
                     'a metro platform turned shelter: string lights, mattresses, echoing tunnels', False),
        'zb_farm': ('🌾 Ферма за городом', '🌾 Farmhouse',
                    'a farmhouse loft beyond the city, hay, warm lamp light and a rifle by the door',
                    'a farmhouse loft beyond the city: hay, warm lamp light, a rifle by the door', False),
    },
    'japan': {
        'jp_onsen': ('♨️ Онсэн', '♨️ Onsen',
                     'lantern-lit outdoor onsen hot spring at night, natural stone pool, rising steam, paper lanterns, '
                     'red maple trees',
                     'an outdoor onsen at night: a stone pool, steam, paper lanterns, maples', True),
        'jp_tatami': ('🏮 Комната с татами', '🏮 Tatami room',
                      'traditional Japanese tatami room, sliding shoji paper screens, low wooden table, a futon, warm '
                      'paper lantern light',
                      'a tatami room: shoji screens, a low table, a futon, warm lantern light', False),
        'jp_garden': ('🌸 Сад сакуры', '🌸 Sakura garden',
                      'Japanese garden under blooming sakura trees, stone lanterns, a koi pond with a red wooden bridge, '
                      'falling pink petals',
                      'a garden under blooming sakura: stone lanterns, a koi pond, a red bridge, falling petals', True),
        'jp_teahouse': ('🍵 Чайный домик', '🍵 Teahouse',
                        'traditional teahouse interior, tea ceremony set on tatami, ikebana, a moss garden seen through '
                        'open screens',
                        'a teahouse: the tea set on tatami, ikebana, a moss garden behind open screens', False),
        'jp_okiya': ('🎎 Окия', '🎎 Okiya dressing room',
                     'okiya dressing room, silk kimonos on wooden stands, a lacquered mirror table, makeup brushes, warm '
                     'lamp light',
                     'the okiya dressing room: silk kimonos on stands, a lacquered mirror, warm lamp light', False),
        'jp_shrine': ('⛩ Храм в горах', '⛩ Mountain shrine',
                      'mountain shrine with red torii gates in a misty cedar forest at dawn, mossy stone steps',
                      'a mountain shrine at dawn: red torii gates, mist, mossy stone steps', True),
    },
    'ottoman': {
        'ot_harem': ('🕌 Покои султана / Гарем', '🕌 Sultan chambers / Harem',
                     'an Ottoman sultan harem chamber with marble arches, silk canopies, Persian carpets, embroidered '
                     'cushions, candles and oil lamps',
                     "the sultan's harem chamber: marble arches, silk canopies, carpets, cushions, oil lamps", False),
        'ot_hammam': ('♨️ Мраморный хаммам', '♨️ Marble hammam',
                      'a white carved marble Ottoman hammam with clouds of steam, copper bowls, water, light falling from '
                      'the dome',
                      'the marble hammam: clouds of steam, copper bowls, warm water, light from the dome', False),
        'ot_terrace': ('🌊 Терраса у Босфора', '🌊 Bosphorus terrace',
                       'an Ottoman palace terrace by the Bosphorus with marble columns, cypress trees, an oriental '
                       'fountain, a view of the strait and minarets',
                       'the palace terrace over the Bosphorus: marble columns, cypresses, a fountain, minarets', True),
        'ot_garden': ('🌹 Сад гарема', '🌹 Harem garden',
                      'Ottoman palace garden with a marble fountain, roses and tulips, cypress trees, an ornate pavilion',
                      'the harem garden: a marble fountain, roses and tulips, cypresses, a pavilion', True),
        'ot_kiosk': ('🏮 Павильон-кёшк', '🏮 Kiosk pavilion',
                     'ornate Ottoman kiosk pavilion interior, blue Iznik tiles, a low cushioned divan, brass lanterns, '
                     'a sea view through carved windows',
                     'a kiosk pavilion: blue Iznik tiles, a low divan, brass lanterns, the sea behind carved windows',
                     False),
        'ot_bazaar': ('🧵 Шёлковая лавка', '🧵 Silk shop',
                      'a closed silk shop of the Grand Bazaar after hours, vaulted arches, hanging brass lanterns, '
                      'colourful silk fabrics and carpets',
                      'a silk shop of the Grand Bazaar after hours: vaulted arches, lanterns, silks and carpets', False),
    },
}

# V3.116.24: «Сталкер», «Зимовка», «Пекло +52» (services/extra_worlds.py)
from services import extra_worlds as _xw  # noqa: E402
PLACES.update(_xw.PLACES)

DEFAULT = {wid: next(iter(places)) for wid, places in PLACES.items()}
OUTDOOR = frozenset(k for places in PLACES.values() for k, v in places.items() if v[4])
STORY = {k: v[3] for places in PLACES.values() for k, v in places.items()}
OUTDOOR_NEGATIVE = 'indoor room, bedroom, ceiling, walls'


def backgrounds(world_id: str) -> dict[str, tuple[str, str, str]]:
    """{key: (ru, en, Seedream background)} — the shape my_world.PLACE_WORLDS keeps for every place world."""
    return {k: v[:3] for k, v in PLACES.get(world_id, {}).items()}


# ── V3.116.17: «💆 Массаж» and «📸 Фото отсюда» in every world bar; a hot moment already in the first chapter ──
# (ru, en) — the line HE sends when he taps «💆 Массаж»; the world gives the oil and the place
MASSAGE: dict[str, tuple[str, str]] = {
    'medieval': ('Ложись у очага на шкуры — сделаю тебе массаж с тёплым маслом после дороги 💆',
                 'Lie down on the furs by the hearth — a warm-oil massage after the road 💆'),
    'dark_fantasy': ('Ложись — я сделаю тебе массаж с мерцающим эльфийским маслом 💆',
                     'Lie down — I will give you a massage with shimmering elven oil 💆'),
    'space': ('Смена закончилась — ложись, сделаю тебе массаж, пока корабль на автопилоте 💆',
              'The shift is over — lie down, I will give you a massage while the ship is on autopilot 💆'),
    'cyberpunk': ('Ложись под неон — сделаю тебе массаж спины тёплым маслом, забудь про город 💆',
                  'Lie down under the neon — a warm-oil back massage, forget the city 💆'),
    'pirates': ('Ложись на койку в каюте — после шторма сделаю тебе массаж с кокосовым маслом 💆',
                'Lie down on the cabin bunk — a coconut-oil massage after the storm 💆'),
    'new_world_colonies': ('Ложись в гамак — сделаю тебе массаж с кокосовым маслом, пока жара не спала 💆',
                           'Lie down in the hammock — I will give you a coconut-oil massage until the heat fades 💆'),
    'zombie': ('Ложись на матрас — сделаю тебе массаж плеч после вылазки, ты заслужила 💆',
               'Lie down on the mattress — a shoulder massage after the run, you earned it 💆'),
    'japan': ('Ложись на футон — сделаю тебе массаж с маслом камелии 💆',
              'Lie down on the futon — I will give you a massage with camellia oil 💆'),
    'ottoman': ('Ложись на тёплый мрамор хаммама — массаж с розовым маслом 💆',
                'Lie down on the warm marble of the hammam — a rose-oil massage 💆'),
}
MASSAGE.update(_xw.MASSAGE)
MASSAGE_DEFAULT = ('Ложись — я сделаю тебе массаж с тёплым маслом 💆', 'Lie down — I will give you a warm-oil massage 💆')

# the first chapter of a world is not slow and chaste any more: one hot, close moment in its place
HOT_START_MSGS = 20
HOT_START: dict[str, str] = {
    'medieval': 'the inn has one free room and one narrow bed; she asks him to help unlace her corset',
    'dark_fantasy': 'a love potion spilled on her by accident warms her skin; she needs his touch to calm it',
    'space': 'a gravity failure throws her into his arms in the narrow corridor, and she does not let go',
    'cyberpunk': 'they hide from a patrol in a tight capsule, pressed body to body, her breath on his neck',
    'pirates': 'after the storm she is soaked to the skin in his cabin and asks him to help with the wet laces',
    'new_world_colonies': 'the sultry Havana night, a thin wet shirt, she pulls him into the shadow of the hacienda',
    'zombie': 'one blanket for two on a cold night; she presses close to him to get warm and her hands wander',
    'japan': 'the onsen is mixed tonight and nobody else came; she drops the towel on the stone',
    'ottoman': 'the hammam is closed for her alone; she sends the servants away and asks him to stay',
    'custom': 'the first evening in this world brings them very close, alone, with nowhere to step back',
}
HOT_START.update(_xw.HOT_START)


def world_actions(world: dict | None, lang: str = 'ru') -> list[dict]:
    """Action chips of the world bar: «💆 Массаж» (a chat line with the world's oil) and «📸 Фото отсюда»."""
    wid = (world or {}).get('world_id') or ''
    if not wid or wid == 'default':
        return []
    en = lang == 'en'
    text = MASSAGE.get(wid, MASSAGE_DEFAULT)[1 if en else 0]
    return [{'id': 'massage', 'label': '💆 Massage' if en else '💆 Массаж', 'text': text},
            {'id': 'photo_here', 'label': '📸 Photo from here' if en else '📸 Фото отсюда'}]


def hot_start_line(world: dict | None) -> str:
    """FIRST CHAPTER HEAT for the first HOT_START_MSGS messages of a world ('' later or outside worlds)."""
    wid = (world or {}).get('world_id') or ''
    seen = int((world or {}).get('msg_count') or 0) + int((world or {}).get('free_msgs') or 0)   # V3.116.74
    if not wid or wid == 'default' or seen >= HOT_START_MSGS:
        return ''
    hint = HOT_START.get(wid, HOT_START['custom'])
    head, when = (('EARLY HEAT', 'in these first messages') if (world or {}).get('mode') == 'free'
                  else ('FIRST CHAPTER HEAT', 'in this first chapter'))
    return (f'{head}: do not keep the start slow and chaste — already {when} bring one hot, '
            f'close moment with him: {hint}. She leads into it naturally; how explicit it gets follows the content rules.')

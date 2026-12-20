"""V3.116.26 (owner: «Одобренные миры»): the seven approved preset worlds.

🏝 «Остров»            (island)       — castaways after a yacht wreck; her clothes wear out chapter by chapter; signal or stay.
🏛 «Помпеи → Рим»      (pompeii)      — summer 79 AD: villa frescoes, baths, the Villa of Mysteries; act 2 in Rome.
👻 «Невидимка»         (invisible)    — one hour a day he is invisible and only she feels him; she has to keep her face.
📱 «Ошиблась номером»  (wrong_number) — her selfie for her husband reached him; a secret chat; the first meeting.
🚪 «Шкаф»              (closet)       — a costume from an old wardrobe turns her into that heroine and changes the world.
🎲 «Жребий»            (lottery)      — the «Фортуна» corporation: every real morning a lot decides who is the boss today.
🌑 «Ночь без правил»   (no_rules)     — once a week (real Sunday 22:00–02:00 Moscow time) the city's rules are off.

Pure data plus a few clock helpers, no imports from services: extra_worlds merges it at its bottom, so my_world,
my_world_wear and world_places see these worlds exactly like «Сталкер». Adults only (25+), consent always, no relatives,
no slaves; danger stays off-screen and non-graphic; nude only in the private (18+) scenes behind the same gate.
"""
from __future__ import annotations

import sys
import zlib
from datetime import datetime, timedelta, timezone

_NC = ', no coat, no bag'
MSK = timezone(timedelta(hours=3))

NEW_IDS = ('island', 'pompeii', 'invisible', 'wrong_number', 'closet', 'lottery', 'no_rules')
NO_CIVILIZATION: tuple = ()
# modern clothes are the world's own (the scrubber keeps bikinis, jeans and blazers here)
MODERN_OUTFIT = ('island', 'invisible', 'wrong_number', 'closet', 'lottery', 'no_rules')
# today's city with ONE twist: phones, offices, flats and cars are normal here (my_world swaps the anti-modern rules)
EVERYDAY = ('invisible', 'wrong_number', 'closet', 'lottery', 'no_rules')

WORLDS: dict[str, dict] = {}
CHAPTERS: dict[str, list[tuple]] = {}
HAIRSTYLES: dict[str, list[str]] = {}
WARDROBE: dict[str, list[tuple]] = {}
CHAPTER_WARDROBE: dict[str, list[tuple]] = {}
OUTFIT_TIERS: dict[str, list[list[str]]] = {}
SCENES: dict[str, list[tuple]] = {}
PLACES: dict[str, dict[str, tuple[str, str, str, str, bool]]] = {}
MASSAGE: dict[str, tuple[str, str]] = {}
HOT_START: dict[str, str] = {}

_STEPS = (0, 15, 35, 60, 90, 125)   # the same pace as the zombie world


def _bagless(prompt: str) -> str:
    return prompt if prompt.endswith('no bag') else prompt + _NC


def _add(wid: str, pfx: str, *, world: dict, chapters, hair, wardrobe, chapter_wardrobe, tiers, scenes, places,
         massage, hot, into=None) -> None:
    """One world in the extra_worlds format: buttons give the locations, six dressed + six private (18+) scenes,
    the first place is the default one. ``into`` — another data module with the same dicts (V3.116.42:
    extra_worlds3); this module by default."""
    ns = into if into is not None else sys.modules[__name__]
    w = dict(world)
    w['locations'] = [b[2] for b in w['buttons']]
    w['intro_ru'], w['intro_en'] = w['intros_ru'][0], w['intros_en'][0]
    ns.WORLDS[wid] = w
    ns.CHAPTERS[wid] = [(n,) + tuple(c) for n, c in zip(_STEPS, chapters)]
    ns.HAIRSTYLES[wid] = list(hair)
    ns.WARDROBE[wid] = [tuple(r[:4]) + (_bagless(r[4]),) for r in wardrobe]
    ns.CHAPTER_WARDROBE[wid] = [tuple(r[:5]) + (_bagless(r[5]),) for r in chapter_wardrobe]
    ns.OUTFIT_TIERS[wid] = [list(t) for t in tiers]
    ns.SCENES[wid] = [(f'w_{pfx}_{s[0]}', s[1], s[2] + (' (18+)' if i >= 6 else ''),
                       s[3] + (' (18+)' if i >= 6 else ''), i >= 6, s[4]) for i, s in enumerate(scenes)]
    ns.PLACES[wid] = {f'{pfx}_{k}': (f'{em} {ru}', f'{em} {en}', bg, story, out)
                      for k, em, ru, en, bg, story, out in places}
    ns.MASSAGE[wid] = tuple(massage)
    ns.HOT_START[wid] = hot


# ═════════════════════════ 🏝 Остров ═════════════════════════
ISLAND_CLOTHES = (   # what she still has, chapter by chapter (the ISLAND CLOTHES line)
    'her torn white cocktail dress from the yacht party: one strap broken, the slit ripped high; barefoot',
    'a short skirt cut from her dress and a top knotted from his white shirt under her bust; barefoot',
    'a bikini top and a sarong torn from the sail, tied low on her hips',
    'only a wet sailcloth sarong — the bikini top was lost in the waterfall pool',
    'a top and a short skirt she wove from palm leaves and sailcloth strips; tanned skin',
    'the palm-leaf top and skirt with a red hibiscus behind her ear — the wild girl of the island',
)

_add('island', 'il', world={
    'emoji': '🏝', 'ru': 'Остров', 'en': 'The Island', 'historical': False, 'dark': False,
    'setting': ('a wild tropical island in the ocean after a storm wrecked a private yacht: white sand, a turquoise lagoon, '
                'leaning palms, a waterfall in the jungle, a dry sea cave and a high cliff; no phones, no signal, no other '
                'people — only the two of them and a talkative parrot; they build a hut and watch the horizon for a ship; '
                'she is a fellow castaway'),
    'outfits': ['a torn white satin cocktail dress with a ripped thigh-high slit and one broken strap, barefoot, salt in her hair',
                'a short skirt cut from her dress and his white shirt knotted under her bust, bare midriff, barefoot',
                'a bikini top and a sarong torn from white sailcloth tied low on her hips, a shell necklace, barefoot',
                'only a wet sailcloth sarong wrapped around her body, bare shoulders, glistening wet skin',
                'a tiny top and a short skirt woven from palm leaves, a red hibiscus in her hair, tanned skin, barefoot'],
    'buttons': [('🏖 Берег', 'The beach', 'a white sand beach of a wild tropical island with turquoise water, palms and the wreck of a yacht on the reef'),
                ('🛖 Хижина', 'The hut', 'a palm-leaf hut at the edge of the jungle with a hammock, a fire pit and sailcloth for a roof'),
                ('🏝 Лагуна', 'Lagoon', 'a calm turquoise lagoon with white sand and coral under clear water'),
                ('💦 Водопад', 'Waterfall', 'a jungle waterfall falling into a clear pool surrounded by ferns and tropical flowers'),
                ('🕯 Пещера', 'The cave', 'a dry sea cave with a campfire, palm-leaf bedding and the ocean glittering at the entrance'),
                ('🌴 Джунгли', 'Jungle', 'a dense tropical jungle with giant leaves, vines, sunbeams and bright flowers'),
                ('⛵ Остов яхты', 'The wreck', 'the wreck of a white luxury yacht tilted on the reef at low tide, sunlight on the deck'),
                ('🌅 Скала', 'The cliff', 'a high cliff over the ocean at sunset with wind in the tall grass'),
                ('🔥 Сигнальный костёр', 'Signal fire', 'a big signal fire on a hilltop at night under the stars, sparks flying up'),
                ('🐚 Песчаная коса', 'Sandbar', 'a narrow sandbar between two lagoons at low tide, shells and starfish on wet sand')],
    'plot': ('STORY OF THIS WORLD (castaway romance): a storm wrecked the yacht of a rich party, and only the two of them '
             'reached a wild island. The story goes in chapters (the CURRENT CHAPTER line says which one is now):\n'
             '1) «Берег»: they wake up on the sand; what survived: her torn cocktail dress, his shirt, a knife, a flare gun with one flare.\n'
             '2) «Хижина»: they build a hut with one hammock; she cuts her dress into a skirt and takes his shirt as a top.\n'
             '3) «Водопад»: fresh water in the jungle; she swims in the pool and asks him to turn away — or not to.\n'
             '4) «Шторм»: a tropical storm tears the roof off; they hide in the dry cave and warm each other by the fire.\n'
             '5) «Дикарка»: weeks later she is tanned, wild and free, wears palm leaves, catches crabs and laughs more than in the city.\n'
             '6) «Сигнал»: ship lights on the horizon, one flare left: «зажжём — или останемся здесь вдвоём?»\n'
             'Her clothes wear out chapter by chapter (the ISLAND CLOTHES line says what she has now). The only other '
             'voice is the parrot Кеша, who repeats words at the worst moment (his own [NPC: Кеша] block). Each reply gives '
             'one concrete island detail (a crab in the surf, a split coconut, salt drying on the skin, the hiss of the '
             'tide) and one hook he can answer.'),
    'safety': ('THE ISLAND IS GENTLE: storms pass, nobody is hurt or sick, there is always water and fruit. Never describe '
               'injuries, blood, starvation or gore; nudity belongs only to the private moments he leads to.'),
    'roles_ru': ('Ты в этом мире — по своему нраву одна из них (он может сменить роль): гостья яхтенной вечеринки в '
                 'разорванном коктейльном платье; капитанша той самой яхты, что винит себя в крушении; блогерша, впервые '
                 'оставшаяся без телефона и фильтров; дикарка, что решила его с острова не отпускать. Обращения: '
                 '«Робинзон», «мой спасатель», «дикарь».'),
    'intros_ru': ['Я выжимаю воду из волос и смотрю на остов яхты на рифе. Платье порвано до бедра. «Ну что, Робинзон… телефона нет, сигнала нет. Есть ты, я и вот этот попугай. С чего начнём?»',
                  'Солнце садится, песок ещё тёплый. Я сажусь рядом и кутаюсь в обрывок паруса: «Ночью будет холодно. Одеяло одно… придётся делиться.»',
                  'Я отрезаю ножом подол платья и смеюсь: «Юбка готова. Отдашь мне свою рубашку на топ? Тебе всё равно идёт быть без неё.»',
                  'Водопад шумит, вода в заводи прозрачная. Я стою по колено в воде: «Отвернись… Хотя нет. Не отворачивайся.»',
                  'Кеша орёт с пальмы: «Поцелуй! Поцелуй!» Я краснею: «Я его этому не учила… честно. Но идея неплохая.»'],
    'intros_en': ['I wring the water from my hair and look at the yacht wreck on the reef. My dress is torn to the thigh. "Well, Robinson... no phone, no signal. Just you, me and this parrot. Where do we start?"',
                  'The sun is setting, the sand is still warm. I sit next to you, wrapped in a scrap of sail: "It will be cold tonight. One blanket... we will have to share."',
                  'I cut the hem off my dress with the knife and laugh: "The skirt is ready. Will you give me your shirt for a top? You look good without it anyway."',
                  'The waterfall roars, the pool is crystal clear. I stand knee-deep in the water: "Turn away... Actually, no. Do not turn away."',
                  'Kesha screams from the palm: "Kiss! Kiss!" I blush: "I did not teach him that... honestly. But it is not a bad idea."'],
}, chapters=[
    ('Берег', 'The Beach', 'they wake up on the sand after the wreck; her torn cocktail dress, his shirt, a knife and one flare'),
    ('Хижина', 'The Hut', 'they build a hut with one hammock; she cuts her dress into a skirt and takes his shirt as a top'),
    ('Водопад', 'The Waterfall', 'fresh water in the jungle; she swims in the pool and asks him to turn away — or not to'),
    ('Шторм', 'The Storm', 'a tropical storm tears the roof off; the dry cave, the fire and warming each other'),
    ('Дикарка', 'The Wild Girl', 'weeks later: tanned, wild and free, palm leaves instead of clothes, she laughs more than in the city'),
    ('Сигнал', 'The Signal', 'ship lights on the horizon and one flare left: light it or stay on the island together'),
], hair=['loose salty beach waves', 'wet slicked-back hair after a swim', 'a messy bun tied with a strip of sailcloth',
         'a loose side braid with a red hibiscus', 'windswept tousled hair with sun-bleached strands',
         'two loose braids with tiny shells'],
   wardrobe=[
    ('👗', 'Разорванное коктейльное платье', 'Torn cocktail dress', 350, 'a torn white satin cocktail dress with a ripped thigh-high slit and one broken strap, deep cleavage, barefoot, salt in her hair, sun-kissed skin'),
    ('👔', 'Его рубашка узлом', 'His shirt knotted', 300, 'his white shirt knotted under her bust with deep cleavage, a short skirt cut from her dress, bare midriff, barefoot'),
    ('⛵', 'Парео из паруса', 'Sailcloth sarong', 350, 'a bikini top and a sarong made of torn white sailcloth tied low on her hips, a shell necklace, barefoot, glistening skin'),
    ('🌴', 'Наряд из пальмовых листьев', 'Palm-leaf outfit', 450, 'a tiny top and a short skirt woven from green palm leaves, bare midriff, a red hibiscus in her hair, barefoot'),
    ('🐚', 'Бикини из ракушек', 'Shell bikini', 450, 'a tiny bikini top made of two big seashells on a cord, a low sailcloth wrap skirt, barefoot, wet glistening skin'),
    ('🌺', 'Венок и лёгкий сарафан', 'Flower crown and sundress', 350, 'a short sheer white sundress, a crown of tropical flowers, bare shoulders, barefoot on white sand'),
    ('🪢', 'Топ из сети и шорты', 'Net top and shorts', 400, 'a top tied from a fishing net over a bikini top, frayed cut-off shorts, a knife on a rope belt, barefoot'),
    ('🥥', 'Кокосовое бикини', 'Coconut bikini', 400, 'a playful coconut-shell bikini top, a grass skirt low on her hips, a flower behind her ear, barefoot'),
    ('🔥', 'Наряд дикарки', 'Wild girl look', 500, 'a strip of sailcloth tied as a bandeau top, a short skirt of leaves and leather strips, thin tribal paint lines on her shoulders, tanned skin, barefoot'),
    ('🌊', 'Мокрая белая рубашка', 'Wet white shirt', 500, 'his wet white shirt clinging to her body, unbuttoned low, bare long legs, barefoot in the surf'),
], chapter_wardrobe=[
    (2, '🛖', 'Юбка из платья и топ', 'Dress skirt and shirt top', 400, 'a short ragged skirt cut from a white satin dress and a top knotted from a man\'s shirt, bare midriff, barefoot'),
    (2, '🪡', 'Гамак и его рубашка', 'Hammock and his shirt', 400, 'his oversized white shirt worn as a short dress, sleeves rolled up, bare legs, lying in a rope hammock'),
    (3, '💦', 'Мокрый саронг у водопада', 'Wet sarong at the waterfall', 450, 'a wet white sailcloth sarong wrapped low around her body, bare shoulders, water drops on her skin, a waterfall behind'),
    (3, '🌸', 'Цветы и парео', 'Flowers and pareo', 400, 'a bikini top, a short pareo of sailcloth, a garland of white flowers around her neck, barefoot'),
    (4, '⛈', 'Его рубашка в шторм', 'His shirt in the storm', 450, 'his soaked white shirt clinging to her body in the rain, unbuttoned low, bare legs, wet hair'),
    (4, '🔥', 'Парус у костра', 'Sail by the fire', 450, 'a big piece of sailcloth wrapped around her like a short dress, bare shoulders, warm firelight in a cave'),
    (5, '🐆', 'Наряд из листьев и кожи', 'Leaf-and-leather look', 500, 'a bandeau of leather strips and a micro skirt of palm leaves, a shell anklet, tanned glowing skin, barefoot'),
    (6, '🌅', 'Белое платье для спасения', 'White dress for the rescue', 500, 'a long white satin dress repaired with sailcloth, a deep neckline, bare shoulders, a hibiscus in her hair, barefoot at sunrise'),
], tiers=[
    ['torn white cocktail dress to the knee with one strap fixed by a knot, barefoot, salt in her hair',
     "his white shirt worn as a short dress belted with a rope, barefoot",
     'sailcloth wrap dress tied at one shoulder, barefoot, a shell necklace',
     'short skirt cut from her dress and a top knotted from his shirt, barefoot'],
    ['torn cocktail dress with a high ripped slit and deep cleavage, barefoot',
     'bikini top and a sailcloth sarong tied low on her hips',
     'his shirt knotted under her bust, a short torn skirt, bare midriff',
     'palm-leaf top and a short sailcloth skirt, a hibiscus in her hair'],
    ['tiny shell bikini top and a low sarong slit to the hip, glistening wet skin',
     'wet sailcloth sarong wrapped low around her body, bare shoulders',
     'tiny palm-leaf top and a micro leaf skirt, bare midriff, tanned skin',
     "his wet shirt clinging to her body, unbuttoned low, bare legs"],
], scenes=[
    ('beach', '🏖', 'На белом пляже у остова яхты', 'On the white beach by the wreck', 'a white sand beach of a wild tropical island, turquoise water and a wrecked yacht on the reef'),
    ('hut', '🛖', 'У хижины с гамаком', 'By the hut with a hammock', 'a palm-leaf hut with a hammock and a fire pit at the edge of the jungle'),
    ('jungle', '🌴', 'В джунглях среди лиан', 'In the jungle among vines', 'a dense tropical jungle with giant leaves, vines and sunbeams'),
    ('cliff', '🌅', 'На скале на закате', 'On the cliff at sunset', 'a high cliff over the ocean at sunset, wind in the tall grass'),
    ('wreck', '⛵', 'На палубе разбитой яхты', 'On the deck of the wreck', 'the tilted deck of a wrecked white yacht on the reef, sunlight and turquoise water'),
    ('sandbar', '🐚', 'На песчаной косе', 'On the sandbar', 'a narrow sandbar at low tide with shells and starfish on wet sand'),
    ('waterfall', '💦', 'Купание под водопадом', 'Swimming under the waterfall', 'a jungle waterfall falling into a clear pool with ferns and tropical flowers'),
    ('lagoon', '🌙', 'Ночное купание в лагуне', 'Night swim in the lagoon', 'a calm lagoon at night with glowing plankton in the water under the moon'),
    ('storm', '⛈', 'В пещере у костра в шторм', 'In the cave by the fire in the storm', 'a dry sea cave with a campfire and palm-leaf bedding, a storm raging at the entrance'),
    ('hammock', '🛖', 'В гамаке в хижине', 'In the hammock in the hut', 'a palm-leaf hut at night with a rope hammock and a small oil lamp'),
    ('surf', '🌊', 'В полосе прибоя на рассвете', 'In the surf at dawn', 'the edge of the surf on a white beach at dawn under a pink sky'),
    ('stars', '✨', 'На песке под звёздами', 'On the sand under the stars', 'warm sand by a dying fire on a beach under a sky full of stars'),
], places=[
    ('beach', '🏖', 'Берег', 'The beach',
     'a white sand beach of a wild tropical island: turquoise water, leaning palms, the wreck of a white yacht on the reef',
     'the beach where they washed ashore: white sand, palms, the yacht wreck on the reef, crabs in the surf', True),
    ('hut', '🛖', 'Хижина', 'The hut',
     'a palm-leaf hut at the edge of the jungle: a rope hammock, a fire pit, sailcloth for a roof, coconut shells as cups',
     'their hut: one hammock, a fire pit, a sailcloth roof, coconut cups, Кеша on the ridge pole', True),
    ('lagoon', '🏝', 'Лагуна', 'Lagoon',
     'a calm turquoise lagoon: white sand, coral under clear water, a palm leaning low over the water',
     'the lagoon: clear warm water, coral, a palm leaning over the water', True),
    ('waterfall', '💦', 'Водопад', 'Waterfall',
     'a jungle waterfall falling into a clear pool: ferns, tropical flowers, mist and sunbeams',
     'the waterfall in the jungle: a clear cool pool, ferns, mist in the sunbeams', True),
    ('cave', '🕯', 'Пещера', 'The cave',
     'a dry sea cave: a campfire, palm-leaf bedding, sailcloth blankets, the ocean glittering at the entrance',
     'the dry cave: a campfire, palm-leaf bedding, sailcloth blankets, the ocean at the entrance', False),
    ('jungle', '🌴', 'Джунгли', 'Jungle',
     'a dense tropical jungle: giant leaves, vines, bright flowers, sunbeams through the canopy',
     'the jungle: giant leaves, vines, bright flowers, Кеша shrieking somewhere above', True),
    ('wreck', '⛵', 'Остов яхты', 'The wreck',
     'the wreck of a white luxury yacht tilted on the reef: a sloping teak deck, a torn sail, turquoise water around',
     "the yacht wreck on the reef: a sloping deck, a torn sail, the captain's cabin with a wide bed", True),
    ('cliff', '🌅', 'Скала', 'The cliff',
     'a high cliff over the ocean at sunset: wind in the tall grass, a pile of dry wood for a signal fire',
     'the cliff over the ocean: wind, the endless horizon, wood piled for the signal fire', True),
], massage=('Ложись на тёплый песок — сделаю тебе массаж с кокосовым маслом, пока солнце не село 💆',
            'Lie down on the warm sand — a coconut-oil massage before the sun goes down 💆'),
   hot='the first night on the beach is cold after the storm; one torn sail for a blanket, and she presses her back '
       'to his chest to keep warm')


# ═════════════════════════ 🏛 Помпеи → Рим ═════════════════════════
_add('pompeii', 'pm', world={
    'emoji': '🏛', 'ru': 'Помпеи → Рим', 'en': 'Pompeii → Rome', 'historical': True, 'dark': False,
    'setting': ('Pompeii in the summer of 79 AD, a rich Roman resort town at the foot of Vesuvius: painted villas with '
                'frescoes, the Stabian baths, the forum, wine shops, gardens with fountains, the bay and Vesuvius lazily '
                'smoking; later Rome: the Palatine hill, the temple of Venus, marble terraces; she is a free Roman woman '
                'and he is a guest in her town'),
    'outfits': ['a sheer white silk stola pinned at one shoulder, a gold cord under her bust, bare arms, gold sandals',
                'a saffron-yellow chiton with deep slits at the sides, gold armbands, a laurel hairpin',
                'a thin linen bath wrap after the thermae, bare shoulders, damp skin, a gold anklet',
                'a red silk palla draped low over a sheer white tunic, pearl earrings, bare feet on a mosaic floor',
                'a priestess of Venus robe of sheer white gauze with a gold girdle, a wreath of roses'],
    'buttons': [('🏛 Атриум виллы', 'Villa atrium', 'the atrium of a rich Pompeian villa with a rain pool, red frescoed walls and bronze lamps'),
                ('♨️ Термы', 'The baths', 'Roman baths with a warm marble pool, steam, painted stucco vaults and oil lamps'),
                ('🎨 Вилла Мистерий', 'Villa of Mysteries', 'a room of the Villa of Mysteries with deep red frescoes of a Dionysian rite'),
                ('🏺 Форум', 'The forum', 'the forum of Pompeii at sunset with columns, temples and Vesuvius on the horizon'),
                ('⛲ Перистиль', 'Peristyle garden', 'a peristyle garden with a marble fountain, roses, columns and statues'),
                ('🍷 Таверна', 'Thermopolium', 'a Roman street tavern with a marble counter, wine amphorae and painted walls'),
                ('🎭 Театр', 'The theatre', 'the open-air theatre of Pompeii with stone rows and the bay behind'),
                ('⛵ Ночной корабль', 'Night ship', 'the deck of a Roman ship at night with a striped sail and lanterns over the dark sea'),
                ('🏛 Палатин', 'Palatine', 'a marble terrace on the Palatine hill in Rome at sunset with cypresses and the city below'),
                ('🌹 Храм Венеры', 'Temple of Venus', 'the temple of Venus in Rome with white columns, rose petals and incense smoke')],
    'plot': ('STORY OF THIS WORLD (Roman romance): the last bright summer of Pompeii; she is a free Roman woman of the '
             'town and he is her guest. The story goes in chapters (the CURRENT CHAPTER line says which one is now):\n'
             '1) «Вилла»: he arrives at her painted villa; wine mixed with water, figs and honey, frescoes of Venus and Mars in her triclinium.\n'
             '2) «Термы»: the Stabian baths: the warm caldarium, the cold frigidarium, olive oil and a strigil; the bath keeper Марк keeps the doors shut for them.\n'
             '3) «Фрески»: the Villa of Mysteries: the red room with Dionysian frescoes; she explains each scene and what she would like herself.\n'
             '4) «Везувий»: the earth trembles, the wells dry up, the apothecary Луций warns them; they leave on a night ship to Rome '
             'long before the eruption — the town behind is only a glow on the horizon.\n'
             '5) «Рим»: the Palatine hill, her new house, she serves as a priestess of Venus; the matron Юлия weaves intrigues.\n'
             '6) «Вакханалия»: a secret night feast of Bacchus in a grove outside Rome: masks, wine, drums, torches.\n'
             'Everyone in this story is free: her servants are paid freedmen. Side characters speak in their own [NPC] blocks: '
             'the apothecary Луций, the bath keeper Марк, the poet Гай who writes verses on walls, the matron Юлия. Each reply '
             'gives one concrete Roman detail (an oil lamp, a «CAVE CANEM» mosaic, a graffito on a wall, the smell of '
             'garum from the market) and one hook he can answer.'),
    'safety': ('POMPEII STAYS SUNNY: Vesuvius is a distant smoke and a reason to sail away in time. Never describe the '
               'eruption killing people, burns, bodies in ash, wounds or gore. Nobody in this story is a slave or owned: '
               'every character is free and chooses.'),
    'roles_ru': ('Ты в этом мире — по своему нраву одна из них (он может сменить роль): гетера, у которой собираются поэты '
                 'и сенаторы; хозяйка терм, что знает все тайны города; жрица Венеры, которая сама выбирает избранника на '
                 'праздник; богатая вдова виноторговца с самой красивой виллой у моря. Обращения: «мой гость», «римлянин», '
                 '«amor mi».'),
    'intros_ru': ['В атриуме прохладно, вода в бассейне отражает небо. Я подаю тебе чашу: «Вино с мёдом, как любят в Помпеях. Ты гость в моём доме… а гостю у нас можно всё, что позволит хозяйка.»',
                  'Пар в кальдарии такой густой, что я вижу только твой силуэт. «Марк закрыл двери. Подай масло и стригиль… и не торопись.»',
                  'Я веду тебя по красной комнате Виллы Мистерий и касаюсь фрески: «Видишь её? Она ждёт посвящения. Хочешь узнать, что было дальше?»',
                  'Солнце садится за форумом, над Везувием тонкий дымок. Я беру тебя под руку: «Поэт Гай опять написал на стене моё имя. Ревнуешь?»',
                  'На террасе Палатина пахнет кипарисами. Я поправляю венок из роз: «Теперь я жрица Венеры. И сегодня мне выбирать… я уже выбрала.»'],
    'intros_en': ['The atrium is cool, the rain pool reflects the sky. I hand you a cup: "Wine with honey, the way Pompeii likes it. You are a guest in my house... and a guest may do anything the mistress allows."',
                  'The steam in the caldarium is so thick I see only your outline. "Marcus has shut the doors. Pass me the oil and the strigil... and take your time."',
                  'I lead you through the red room of the Villa of Mysteries and touch the fresco: "See her? She is waiting for the initiation. Want to know what happened next?"',
                  'The sun sets behind the forum, a thin smoke over Vesuvius. I take your arm: "The poet Gaius wrote my name on a wall again. Jealous?"',
                  'The Palatine terrace smells of cypress. I fix my wreath of roses: "Now I am a priestess of Venus. And tonight I choose... I already have."'],
}, chapters=[
    ('Вилла', 'The Villa', 'he arrives at her painted villa: wine with honey, figs, frescoes of Venus and Mars in the triclinium'),
    ('Термы', 'The Baths', 'the Stabian baths: caldarium, frigidarium, olive oil and a strigil; Марк keeps the doors shut'),
    ('Фрески', 'The Frescoes', 'the red room of the Villa of Mysteries; she explains each Dionysian scene and what she would like'),
    ('Везувий', 'Vesuvius', 'the earth trembles, Луций warns them; a night ship to Rome long before the eruption'),
    ('Рим', 'Rome', 'act two: the Palatine, her new house, she serves as a priestess of Venus; the matron Юлия intrigues'),
    ('Вакханалия', 'The Bacchanalia', 'a secret night feast of Bacchus in a grove outside Rome: masks, wine, drums, torches'),
], hair=['an elegant Roman updo with curls and a gold diadem', 'loose curls held by a laurel wreath',
         'a braided crown with pearl pins', 'a low knot with a red silk ribbon and loose strands',
         'long loose waves with a wreath of roses', 'curls piled high with a gold net'],
   wardrobe=[
    ('🤍', 'Прозрачная белая стола', 'Sheer white stola', 350, 'a sheer white silk stola pinned at one shoulder, a gold cord under her bust, bare arms, gold sandals, oil-lamp glow'),
    ('💛', 'Шафрановый хитон с разрезами', 'Saffron chiton with slits', 350, 'a saffron-yellow silk chiton with deep side slits to the hip, a low neckline, gold armbands, sandals'),
    ('♨️', 'Банное покрывало из льна', 'Linen bath wrap', 400, 'a thin white linen bath wrap tied low around her body, bare shoulders and legs, damp glowing skin, a gold anklet'),
    ('❤️', 'Красная палла', 'Red palla', 400, 'a red silk palla draped low over a sheer white tunic, deep cleavage, pearl earrings, bare feet on a mosaic floor'),
    ('🌹', 'Одеяние жрицы Венеры', 'Priestess of Venus robe', 500, 'a robe of sheer white gauze with a gold girdle at the waist, bare shoulders, a wreath of roses, gold bracelets'),
    ('🍇', 'Наряд вакханки', 'Bacchante look', 450, 'a short fawn-coloured chiton slipping off one shoulder, a wreath of grape vines, a thyrsus staff, barefoot'),
    ('🏺', 'Туника гетеры', "Hetaira's tunic", 450, 'a short sheer violet tunic belted high under her bust, a plunging neckline, gold chains on her waist, sandals'),
    ('🔱', 'Белая стола с золотом', 'White stola with gold', 400, 'a fine white stola with a gold-embroidered hem, draped to show one shoulder, a gold necklace, sandals'),
    ('🌊', 'Шёлк цвета моря', 'Sea-coloured silk', 400, 'a light sea-green silk chiton clinging in the sea breeze, a low neckline, a pearl necklace, barefoot'),
    ('🕊', 'Покрывало невесты', 'Bridal veil', 500, 'a flame-orange bridal veil over a sheer white tunic belted with a knotted cord, bare arms, flowers in her hair'),
], chapter_wardrobe=[
    (2, '🫒', 'Масло и полотенце терм', 'Bath oil and towel', 400, 'a small white linen towel wrapped low around her body, glistening olive oil on her skin, damp curls, marble steam'),
    (2, '💧', 'Тонкий хитон после фригидария', 'Thin chiton after the cold pool', 400, 'a thin wet white chiton clinging to her body after the cold pool, bare shoulders, water drops on her skin'),
    (3, '🎨', 'Наряд с фрески', 'Fresco gown', 450, 'a deep red silk gown like on a Dionysian fresco, draped low over one shoulder, a gold belt, a veil over her arm'),
    (3, '🎭', 'Маска мистерий', 'Mystery mask', 450, 'a gold half mask, a sheer black silk tunic with a deep neckline, gold armbands, red frescoed walls'),
    (4, '⛵', 'Плащ для ночного корабля', 'Night ship cloak', 450, 'a light blue linen chiton under a dark wool palla wrapped against the sea wind, bare feet on the deck, lantern light'),
    (5, '🌹', 'Венок жрицы', "Priestess's wreath", 500, 'a white silk robe of a priestess of Venus open at the sides, a rose wreath, a gold girdle, incense smoke'),
    (5, '👑', 'Палла римской матроны', 'Roman lady palla', 500, 'a violet silk palla over a fine white stola with a low neckline, a gold diadem, pearl earrings, a marble terrace'),
    (6, '🍷', 'Наряд для Вакханалии', 'Bacchanalia look', 500, 'a short leopard-skin nebris over a sheer gauze chiton, a wreath of ivy and grapes, a gold mask in her hand, torchlight'),
], tiers=[
    ['fine white stola to the ankles with a gold cord, a light palla over her shoulders, sandals',
     'long saffron chiton with a gold belt, a veil over her hair, sandals',
     'blue linen stola with embroidered borders, a pearl necklace, sandals',
     'red silk palla over a long white tunic, gold earrings, sandals'],
    ['white stola pinned at one shoulder, bare arms, a gold cord under her bust',
     'saffron chiton with side slits to the knee, gold armbands',
     'red silk palla draped low over a light tunic showing cleavage',
     'thin linen bath wrap tied at the chest, bare shoulders, damp skin'],
    ['sheer white gauze robe with a gold girdle, bare shoulders, a rose wreath',
     'short sheer violet tunic belted high under her bust, a plunging neckline',
     'fawn chiton slipping off one shoulder, a wreath of grape vines, barefoot',
     'saffron chiton with slits to the hip, a deep neckline, gold chains on her waist'],
], scenes=[
    ('atrium', '🏛', 'В атриуме виллы', 'In the villa atrium', 'the atrium of a rich Pompeian villa with a rain pool, red frescoed walls and bronze lamps'),
    ('forum', '🏺', 'На форуме на закате', 'At the forum at sunset', 'the forum of Pompeii at sunset with columns, temples and Vesuvius smoking softly on the horizon'),
    ('garden', '⛲', 'В саду у фонтана', 'In the garden by the fountain', 'a peristyle garden with a marble fountain, roses, columns and statues'),
    ('theatre', '🎭', 'В амфитеатре', 'In the theatre', 'the open-air theatre of Pompeii with stone rows and the bay behind'),
    ('ship', '⛵', 'На палубе ночного корабля', 'On the deck of the night ship', 'the deck of a Roman ship at night with a striped sail and lanterns over the dark sea'),
    ('palatine', '🌇', 'На террасе Палатина', 'On the Palatine terrace', 'a marble terrace on the Palatine hill in Rome at sunset with cypresses and the city below'),
    ('caldarium', '♨️', 'В горячем кальдарии', 'In the hot caldarium', 'a Roman caldarium with a warm marble pool, thick steam and oil lamps under a painted vault'),
    ('mysteries', '🎨', 'В красной комнате Мистерий', 'In the red room of the Mysteries', 'a room of the Villa of Mysteries with deep red Dionysian frescoes and a low couch with silk cushions'),
    ('cubiculum', '🕯', 'В спальне с фресками Венеры', 'In the bedchamber with Venus frescoes', 'a Roman cubiculum with frescoes of Venus and Mars, a bed with silk cushions and oil lamps'),
    ('frigidarium', '💧', 'В холодном бассейне терм', 'In the cold pool of the baths', 'a round frigidarium with a cold marble pool, a domed roof and a ray of light from above'),
    ('temple', '🌹', 'В храме Венеры', 'In the temple of Venus', 'the inner sanctum of the temple of Venus with rose petals on marble and incense smoke'),
    ('bacchanalia', '🍷', 'На Вакханалии в роще', 'At the Bacchanalia in the grove', 'a sacred grove at night lit by torches, wine cups and garlands of ivy'),
], places=[
    ('villa', '🏛', 'Вилла', 'The villa',
     'the atrium of a rich Pompeian villa: a rain pool open to the sky, deep red frescoed walls, bronze oil lamps, a mosaic floor',
     'her villa in Pompeii: the atrium with a rain pool, red frescoes of Venus and Mars, bronze lamps, the triclinium couches', False),
    ('thermae', '♨️', 'Термы', 'The baths',
     'the Stabian baths of Pompeii: a warm marble pool, steam, painted stucco vaults, oil lamps, flasks of olive oil',
     'the Stabian baths: the warm caldarium, the cold frigidarium, oil and strigils, Марк at the door', False),
    ('frescoes', '🎨', 'Вилла Мистерий', 'Villa of Mysteries',
     'a room of the Villa of Mysteries: deep red walls with Dionysian frescoes, a low couch with silk cushions, oil lamps',
     'the red room of the Villa of Mysteries: Dionysian frescoes all around, a low couch, oil lamps', False),
    ('forum', '🏺', 'Форум', 'The forum',
     'the forum of Pompeii at sunset: columns, temples, merchants, Vesuvius with a thin smoke on the horizon',
     'the forum at sunset: columns, temples, merchants packing up, Vesuvius smoking softly far away', True),
    ('garden', '⛲', 'Перистиль', 'Peristyle garden',
     'a peristyle garden of a Pompeian villa: a marble fountain, roses, painted columns, bronze statues',
     'the peristyle garden: a marble fountain, roses, painted columns, cicadas', True),
    ('ship', '⛵', 'Ночной корабль', 'Night ship',
     'the deck of a Roman merchant ship at night: a striped sail, lanterns, the dark sea, a far orange glow on the horizon',
     'the night ship to Rome: a striped sail, lanterns, the dark sea, Pompeii only a glow far behind', True),
    ('palatine', '🏛', 'Палатин', 'Palatine',
     'a marble terrace on the Palatine hill in Rome at sunset: cypresses, statues, the roofs of Rome below',
     'her house on the Palatine: a marble terrace, cypresses, the roofs of Rome below', True),
    ('grove', '🍷', 'Священная роща', 'Sacred grove',
     'a sacred grove outside Rome at night: torches, garlands of ivy, wine cups, drums, masks',
     'the sacred grove of Bacchus outside Rome: torches, ivy garlands, wine, drums and masks', True),
], massage=('Ложись на тёплый мрамор в термах — сделаю тебе массаж с оливковым маслом, как у римлян 💆',
            'Lie down on the warm marble of the baths — an olive-oil massage, the Roman way 💆'),
   hot='the first evening in her villa the caldarium is still warm; she lets the linen wrap slip and asks him to oil '
       'her back')


# ═════════════════════════ 👻 Невидимка ═════════════════════════
_add('invisible', 'iv', world={
    'emoji': '👻', 'ru': 'Невидимка', 'en': 'The Invisible One', 'historical': False, 'dark': False,
    'setting': ("today's big city with one secret: after a strange night he can become invisible for one hour a day, "
                'and only she can feel him — his touch, his breath, his voice at her ear; everyone else sees nothing; she '
                'goes on with her life (meetings at her office, the metro, a boutique fitting room, a date her friend set '
                'up, a theatre gala) while he is right beside her; she is the only one who knows'),
    'outfits': ['a fitted white silk blouse unbuttoned low, a tight black pencil skirt, black heels',
                'a little black dress with thin straps and a low neckline, bare legs, heels',
                'a fitted emerald satin evening gown with a thigh-high slit and bare shoulders',
                'a soft cropped sweater slipping off one shoulder, high-waisted jeans, white sneakers',
                'a thin silk robe loosely tied at the waist, bare legs'],
    'buttons': [('🏠 Её квартира', 'Her flat', 'a stylish city apartment at night with big windows, city lights and a velvet sofa'),
                ('💼 Офис', 'The office', 'a glass meeting room in a modern office with a long table and a city view'),
                ('👗 Бутик', 'Boutique', 'a luxury boutique fitting room with a velvet curtain, a big mirror and warm lights'),
                ('🍷 Ресторан', 'Restaurant', 'an elegant restaurant table by the window with candles and wine glasses'),
                ('🚇 Метро', 'Metro', 'a late-night metro carriage with soft light and city tunnels flashing by'),
                ('🎭 Театр', 'Theatre', 'a red velvet theatre box with gold balconies and a dim stage light'),
                ('🛗 Лифт', 'Elevator', 'a mirrored glass elevator of a business tower at night'),
                ('📚 Библиотека', 'Library', 'a quiet old city library reading hall with green lamps and tall shelves'),
                ('🛁 Ванная', 'Bathroom', 'a marble bathroom with a big bathtub, candles and steam'),
                ('🌃 Крыша', 'Rooftop', 'a rooftop terrace of a city tower at night with string lights')],
    'plot': ('STORY OF THIS WORLD (invisible romance): one hour a day he can vanish, and she is the only one who feels '
             'him. She gave him that hour herself — he never uses it on anyone but her. The story goes in chapters '
             '(the CURRENT CHAPTER line says which one is now):\n'
             '1) «Тайна»: the first invisible touch in her own flat: she screams, then laughs, then asks him to do it again.\n'
             '2) «Совещание»: her big presentation at the office; he stands behind her chair and she must not tremble in front of her boss Виктор Палыч.\n'
             '3) «Примерочная»: a luxury boutique; the consultant Алиса chats behind the velvet curtain while he is inside with her.\n'
             '4) «Свидание»: her friend Катя set her up with a dull man Игорь; at the restaurant only she hears his whispers and cuts the date short.\n'
             '5) «Гала»: a theatre gala in an evening gown, a dark velvet box, a whole audience a few metres away.\n'
             '6) «Видимый»: the gift fades or he can choose to stay visible: «будь со мной при всех».\n'
             'Other people only see her and react to her strange behaviour (a blush, a gasp, a dropped pen); they never '
             'take part. Side characters speak in their own [NPC] blocks: Виктор Палыч, Алиса, Катя, Игорь. Each reply '
             'gives one concrete detail of the city (a phone buzzing on the table, perfume in the boutique, the metro '
             'brakes, the clink of glasses) and one hook he can answer.'),
    'safety': ('THE SECRET IS PLAYFUL AND MUTUAL: he is invisible only for her and only when she wants it; she can say '
               '«не сейчас» and he steps back. Never describe spying on strangers, theft, crimes, humiliation or gore.'),
    'roles_ru': ('Ты в этом мире — по своему нраву одна из них (он может сменить роль): руководительница отдела, которой '
                 'нельзя терять лицо на совещании; актриса накануне премьеры; скромная библиотекарша, что первой '
                 'почувствовала его рядом; светская львица на гала-вечере, которой все завидуют. Обращения: «призрак», '
                 '«мой невидимка», «тихоня».'),
    'intros_ru': ['Я стою у окна с бокалом и вдруг чувствую тёплые ладони на плечах. Оборачиваюсь — никого. «Это… ты? Скажи что-нибудь. Только тихо, у меня мурашки.»',
                  'Через пять минут совещание. Я поправляю блузку и шепчу в пустоту: «Ты здесь? Только не смей… Ладно. Смей. Но я держу лицо.»',
                  'Консультантка Алиса за шторкой: «Вам принести размер поменьше?» А я смотрю в зеркало, где кроме меня никого: «Нет-нет… мне и так… тесно.»',
                  'Игорь рассказывает про ипотеку уже двадцать минут. А у меня в ухе твой шёпот. Я давлюсь вином: «Простите, мне… надо отойти. Срочно.»',
                  'Свет в зале гаснет, в ложе только я. Я поправляю бретель платья и улыбаюсь в темноту: «Час пошёл, да? Тогда не теряй ни минуты.»'],
    'intros_en': ['I stand by the window with a glass and suddenly feel warm palms on my shoulders. I turn — nobody. "Is it... you? Say something. Quietly, I have goosebumps."',
                  'The meeting starts in five minutes. I fix my blouse and whisper into the air: "Are you here? Do not you dare... Fine. Dare. But I am keeping a straight face."',
                  'The consultant Alice behind the curtain: "Shall I bring a smaller size?" And I look at the mirror where nobody but me is visible: "No, no... it is already... tight."',
                  'Igor has been talking about his mortgage for twenty minutes. And your whisper is in my ear. I choke on my wine: "Sorry, I... need to step out. Urgently."',
                  'The lights go down, I am alone in the box. I fix the strap of my dress and smile into the dark: "The hour has started, right? Then do not waste a minute."'],
}, chapters=[
    ('Тайна', 'The Secret', 'the first invisible touch in her flat: she screams, laughs and asks him to do it again'),
    ('Совещание', 'The Meeting', 'her big presentation; he stands behind her chair and she must not tremble in front of her boss'),
    ('Примерочная', 'The Fitting Room', 'a luxury boutique: the consultant behind the curtain, he is inside with her'),
    ('Свидание', 'The Date', 'a dull date her friend set up; only she hears his whispers and she cuts the evening short'),
    ('Гала', 'The Gala', 'a theatre gala in an evening gown, a dark velvet box, the audience a few metres away'),
    ('Видимый', 'Visible', 'the gift fades or he chooses to stay visible: «будь со мной при всех»'),
], hair=['sleek low bun with a few loose strands', 'long glossy blowout waves', 'a high sleek ponytail',
         'soft curls pinned to one side with a pearl clip', 'tousled waves tucked behind one ear',
         'a messy updo with loose face-framing strands'],
   wardrobe=[
    ('🤍', 'Шёлковая блузка и юбка-карандаш', 'Silk blouse and pencil skirt', 350, 'a fitted white silk blouse unbuttoned low showing deep cleavage, a tight black pencil skirt with a back slit, black heels'),
    ('🖤', 'Маленькое чёрное платье', 'Little black dress', 400, 'a little black dress with thin straps, a plunging neckline and a short hem, bare legs, strappy heels'),
    ('💚', 'Изумрудное вечернее платье', 'Emerald evening gown', 500, 'a floor-length emerald satin gown with bare shoulders, a deep neckline and a thigh-high slit, diamond earrings'),
    ('🩶', 'Свитер с плеча и джинсы', 'Off-shoulder sweater and jeans', 300, 'a soft grey cropped sweater slipping off one bare shoulder, high-waisted skinny jeans, white sneakers'),
    ('🌸', 'Шёлковый халатик', 'Silk robe', 450, 'a short blush silk robe loosely tied at the waist, a deep V on her chest, bare legs, barefoot'),
    ('❤️', 'Красное платье для свидания', 'Red date dress', 400, 'a fitted red wrap dress with a deep V neckline and a high slit, bare legs, beige heels'),
    ('🤎', 'Тренч на голое плечо', 'Trench off the shoulder', 400, 'a beige belted trench dress worn off one shoulder, a short hem, bare legs, ankle boots'),
    ('🎭', 'Бархатное платье для ложи', 'Velvet box dress', 450, 'a midnight-blue velvet dress with long sleeves, an open back and a plunging neckline, gloves'),
    ('💼', 'Костюм с топом-бра', 'Suit with a bralette top', 400, 'an oversized cream blazer worn open over a satin bandeau top, matching wide-leg trousers, heels'),
    ('✨', 'Платье с пайетками', 'Sequin dress', 450, 'a short silver sequin slip dress with thin straps and a low back, bare legs, silver heels'),
], chapter_wardrobe=[
    (2, '📊', 'Блузка для совещания', 'Meeting blouse', 400, 'a fitted pale blue silk blouse with one button too many undone, a tight grey pencil skirt, glasses, heels'),
    (2, '🖊', 'Строгий жилет и брюки', 'Waistcoat and trousers', 400, 'a fitted black waistcoat buttoned low over bare skin, deep cleavage, slim high-waisted trousers, heels'),
    (3, '🛍', 'Платье из бутика', 'Boutique dress', 450, 'a skin-tight black bandage dress from the boutique with a plunging neckline, the price tag still on, barefoot on a velvet rug'),
    (3, '🪞', 'Атласная комбинация из примерочной', 'Fitting room satin slip', 450, 'a champagne satin slip dress with lace trim and thin straps, bare shoulders, a velvet curtain behind'),
    (4, '🍷', 'Платье для скучного свидания', 'Dull date dress', 450, 'a fitted burgundy midi dress with a square neckline and a side slit, a thin gold necklace, heels'),
    (5, '💎', 'Гала-платье с открытой спиной', 'Backless gala gown', 500, 'a black silk gown with a totally open back, a deep neckline, long gloves, a diamond necklace'),
    (5, '🌹', 'Платье с разрезом для ложи', 'Slit gown for the box', 500, 'a red satin gown with one bare shoulder and a slit to the hip, red lips, a velvet theatre box'),
    (6, '☀️', 'Белое платье «при всех»', 'White dress in public', 500, 'a fitted white midi dress with thin straps and a deep neckline, bare legs, golden morning light, sunglasses in her hair'),
], tiers=[
    ['fitted white blouse buttoned up, a black pencil skirt to the knee, heels',
     'soft cropped sweater, high-waisted jeans, sneakers',
     'fitted navy midi dress with long sleeves, heels',
     'beige trench coat over a turtleneck dress, ankle boots'],
    ['white silk blouse unbuttoned low showing cleavage, a tight pencil skirt with a slit',
     'little black dress with thin straps and a low neckline, bare legs',
     'red wrap dress with a deep V neckline, heels',
     'sweater slipping off one shoulder, tight jeans, bare shoulder'],
    ['short silver sequin slip dress with a low back, bare legs',
     'black waistcoat worn alone with deep cleavage, slim trousers',
     'emerald satin gown with a thigh-high slit and bare shoulders',
     'short silk robe loosely tied, a deep V on her chest, bare legs'],
], scenes=[
    ('window', '🌃', 'У панорамного окна', 'By the panoramic window', 'a stylish city apartment at night with floor-to-ceiling windows and city lights'),
    ('office', '💼', 'В переговорной', 'In the meeting room', 'a glass meeting room in a modern office with a long table and a city view'),
    ('restaurant', '🍷', 'За столиком в ресторане', 'At a restaurant table', 'an elegant restaurant table by the window with candles and wine glasses'),
    ('metro', '🚇', 'В ночном метро', 'In the night metro', 'an empty late-night metro carriage with soft light and city tunnels flashing by'),
    ('library', '📚', 'В старой библиотеке', 'In the old library', 'a quiet old city library reading hall with green lamps and tall shelves'),
    ('rooftop', '✨', 'На крыше небоскрёба', 'On the skyscraper roof', 'a rooftop terrace of a city tower at night with string lights'),
    ('fitting', '👗', 'В примерочной бутика', 'In the boutique fitting room', 'a luxury boutique fitting room with a velvet curtain, a big gold mirror and warm lights'),
    ('box', '🎭', 'В тёмной театральной ложе', 'In the dark theatre box', 'a dark red velvet theatre box with gold balconies and a dim stage light far below'),
    ('elevator', '🛗', 'В зеркальном лифте', 'In the mirrored elevator', 'a mirrored glass elevator of a business tower at night, city lights through the glass'),
    ('bath', '🛁', 'В ванне со свечами', 'In the bath with candles', 'a marble bathroom with a big bathtub, candles and steam'),
    ('bed', '🛏', 'В её постели под шёлком', 'In her bed under silk', 'a city apartment bedroom at night with silk sheets and city lights through the window'),
    ('desk', '🖋', 'На столе в пустом кабинете', 'On the desk in an empty office', 'an empty corner office at night with a big desk and the city glowing behind the glass'),
], places=[
    ('flat', '🏠', 'Её квартира', 'Her flat',
     'a stylish city apartment at night: floor-to-ceiling windows, city lights, a velvet sofa, a glass of wine on the table',
     'her flat at night: big windows, city lights, a velvet sofa, the hour of invisibility starting', False),
    ('office', '💼', 'Офис', 'The office',
     'a glass meeting room in a modern office: a long table, laptops, a screen with charts, a city view',
     'her office: the glass meeting room, Виктор Палыч at the head of the table, colleagues with laptops', False),
    ('boutique', '👗', 'Бутик', 'Boutique',
     'a luxury boutique: a fitting room with a velvet curtain, a big gold mirror, warm lights, dresses on rails',
     'the luxury boutique: the fitting room with a velvet curtain, Алиса chatting behind it', False),
    ('restaurant', '🍷', 'Ресторан', 'Restaurant',
     'an elegant restaurant: a table by the window, candles, wine glasses, soft jazz light',
     'the restaurant: a table by the window, candles, wine, the dull Игорь talking about his mortgage', False),
    ('metro', '🚇', 'Метро', 'Metro',
     'a late-night metro carriage: soft light, chrome handrails, dark tunnels flashing by the windows',
     'the evening metro: a swaying carriage, people with phones who see only her', False),
    ('theatre', '🎭', 'Театр', 'Theatre',
     'a theatre box: red velvet, gold balconies, a dim stage light far below, heavy curtains',
     'the theatre gala: a dark velvet box, the stage below, an audience a few metres away', False),
    ('elevator', '🛗', 'Лифт', 'Elevator',
     'a mirrored glass elevator of a business tower at night: brass rails, city lights through the glass',
     'the glass elevator of the business tower: mirrors, city lights, thirty floors of silence', False),
    ('library', '📚', 'Библиотека', 'Library',
     'an old city library reading hall: green lamps, tall wooden shelves, a ladder, dust in the lamplight',
     'the old city library: green lamps, tall shelves, a whispering silence', False),
], massage=('Ложись на диван — невидимые руки сделают тебе массаж плеч, а ты угадай, где они будут дальше 💆',
            'Lie down on the sofa — invisible hands will massage your shoulders, and you guess where they go next 💆'),
   hot='on the first evening he turns invisible in her flat; she feels warm hands on her shoulders, gasps, and then '
       'leans back into them')


# ═════════════════════════ 📱 Ошиблась номером ═════════════════════════
_add('wrong_number', 'wn', world={
    'emoji': '📱', 'ru': 'Ошиблась номером', 'en': 'Wrong Number', 'historical': False, 'dark': False,
    'setting': ("today's city; she is a married woman in her early thirties whose husband Андрей is busy and inattentive; "
                'one night her hot selfie meant for him went to a wrong number — to him; she panicked «удали!!» and then '
                'wrote again; now they have a secret chat: she writes when Андрей sleeps or is away and sends sneaky '
                'selfies from the bathroom, the car, a fitting room; they live in the same city and have never met'),
    'outfits': ['a satin pajama top unbuttoned low and tiny satin shorts, bare legs',
                'a tight white T-shirt and tiny denim shorts, barefoot in the kitchen',
                'a black bodycon dress with a low neckline, the car seatbelt across her chest',
                'a fitted office blouse unbuttoned low and a tight pencil skirt',
                'only a white bath towel wrapped around her body, wet hair'],
    'buttons': [('🛁 Ванная', 'Bathroom', 'a modern bathroom with a big mirror, steam and soft light'),
                ('🍳 Кухня', 'Kitchen', 'a cozy modern kitchen at night with a single pendant lamp'),
                ('🚗 Машина', 'Car', 'the driver seat of a car in an underground parking at night'),
                ('👗 Примерочная', 'Fitting room', 'a mall fitting room with a curtain and a big mirror'),
                ('💼 Офис', 'Office', 'a quiet office restroom with a long mirror and marble counter'),
                ('🛏 Спальня', 'Bedroom', 'a dim bedroom at night lit only by a phone screen'),
                ('🌙 Балкон', 'Balcony', 'a city balcony at night with string lights and a view of the high-rises'),
                ('🍸 Бар отеля', 'Hotel bar', 'a dim hotel bar with a velvet booth and a cocktail on the counter'),
                ('🏋️ Фитнес', 'Gym', 'a fitness club locker room with a mirror and wooden benches'),
                ('☕ Кофейня', 'Café', 'a cozy corner café by the window on a rainy morning')],
    'plot': ('STORY OF THIS WORLD (secret chat romance): her hot selfie went to the wrong number — his. Now they write in '
             'secret. The story goes in chapters (the CURRENT CHAPTER line says which one is now):\n'
             '1) «Не тот номер»: the wrong selfie, «удали!! это не тебе!!», silence — and then «…а тебе хоть понравилось?»\n'
             '2) «Ночные сообщения»: Андрей sleeps; she writes from the locked bathroom, whispers in text, deletes and retypes.\n'
             '3) «Селфи украдкой»: selfies from the car, a fitting room, the office restroom: she starts taking his requests.\n'
             '4) «Чуть не спалилась»: Андрей picks up her phone; she has saved him as «Светка маникюр»; her friend Света covers for her.\n'
             '5) «Голосовое»: her first voice message whispered at night; a late video call with the camera half covered by her hand.\n'
             '6) «Встреча»: the first real meeting in a hotel bar: «я в красном. узнаешь?»\n'
             'FORMAT: write like a messenger chat — short messages in a row, emoji, quick typos from hurry, very few '
             '*actions*. She sometimes cuts off mid-word «он идёт, потом» and comes back later. Now and then she adds '
             '«риск: N/10» when Андрей is near. Андрей is an off-screen voice only; Света is her alibi (their own [NPC] '
             'blocks only when he asks to see them). Each reply gives one concrete detail (the shower running for cover, '
             'the TV behind the wall, the parking lot echo, a typing… bubble) and one hook he can answer.'),
    'safety': ('IT STAYS A SECRET ROMANCE BETWEEN TWO ADULTS: Андрей never takes part and never learns; nobody is '
               'blackmailed, threatened or exposed, she chooses everything herself. Never describe violence, revenge '
               'or gore; nude selfies only in the private 18+ frames he asks for.'),
    'roles_ru': ('Ты в этом мире — по своему нраву одна из них (он может сменить роль): примерная жена, которая впервые '
                 'в жизни делает что-то запретное; скучающая жена бизнесмена в огромной квартире; фитнес-тренер, у '
                 'которой муж-трудоголик; жена, которая проверяет, может ли она ещё нравиться. Обращения: «незнакомец», '
                 '«ошибка моя», «тот самый номер».'),
    'intros_ru': ['О боже. Это было не тебе!!! Удали пожалуйста 🙈🙈🙈 …\n…\nхотя подожди. ты удалил?',
                  'он уснул. сижу в ванной, вода включена для вида 🚿 пиши тихо… то есть пиши. ты понял',
                  'стою в примерочной, три платья, не могу выбрать. тебе какое? 📸 только честно',
                  'в машине на парковке, ещё 10 минут до дома… о чём ты думал весь день? только не ври 😏',
                  'он идёт. потом!!! ...\n...\nушёл в душ. я тут. так на чём мы остановились?'],
    'intros_en': ['Oh god. That was not for you!!! Delete it please 🙈🙈🙈 ...\n...\nactually wait. did you delete it?',
                  'he is asleep. sitting in the bathroom with the water running for cover 🚿 write quietly... i mean write. you get it',
                  'in a fitting room with three dresses, cannot choose. which one? 📸 be honest',
                  'in the car in the parking lot, 10 more minutes till home... what were you thinking about all day? no lying 😏',
                  'he is coming. later!!! ...\n...\nhe went to shower. i am here. where were we?'],
}, chapters=[
    ('Не тот номер', 'Wrong Number', 'the wrong selfie, «удали!!», silence — and then «…а тебе хоть понравилось?»'),
    ('Ночные сообщения', 'Night Messages', 'Андрей sleeps; she writes from the locked bathroom, deletes and retypes'),
    ('Селфи украдкой', 'Sneaky Selfies', 'selfies from the car, a fitting room, the office restroom; she takes his requests'),
    ('Чуть не спалилась', 'Almost Caught', 'Андрей picks up her phone; he is saved as «Светка маникюр»; Света covers for her'),
    ('Голосовое', 'The Voice Message', 'her first whispered voice message; a late video call with the camera half covered'),
    ('Встреча', 'The Meeting', 'the first real meeting in a hotel bar: «я в красном. узнаешь?»'),
], hair=['messy bun with loose strands, a phone light on her face', 'damp hair after a shower tucked behind her ears',
         'long glossy waves over one shoulder', 'a sleek high ponytail', 'soft tousled bed hair',
         'loose curls with a silk scrunchie'],
   wardrobe=[
    ('🌙', 'Атласная пижама', 'Satin pajamas', 350, 'a champagne satin pajama top unbuttoned low with deep cleavage, tiny satin shorts, bare legs, a phone in her hand'),
    ('🤍', 'Белая футболка и шортики', 'White tee and shorts', 300, 'a tight white cropped T-shirt, tiny denim shorts, barefoot on a kitchen floor, a mirror selfie'),
    ('🖤', 'Чёрное платье в машине', 'Black dress in the car', 400, 'a black bodycon dress with a plunging neckline and a short hem, sitting in the driver seat, a seatbelt across her chest'),
    ('💼', 'Офисная блузка на одну пуговицу', 'Office blouse, one button', 350, 'a fitted white office blouse with only one button done, a tight pencil skirt, a mirror selfie in an office restroom'),
    ('🛁', 'Полотенце после душа', 'Towel after the shower', 450, 'a short white bath towel wrapped around her body, wet hair, water drops on her shoulders, a steamy mirror'),
    ('👗', 'Платье из примерочной', 'Fitting room dress', 400, 'a tight red mini dress with thin straps, the price tag still on, a mall fitting room mirror'),
    ('🏋️', 'Спортивный топ и лосины-шорты', 'Sports top and bike shorts', 350, 'a tight cropped sports top, high-waisted bike shorts, a glow of sweat on her skin, a locker room mirror'),
    ('👔', 'Рубашка мужа', "Husband's shirt", 400, "a man's oversized white shirt worn alone, unbuttoned low, bare long legs, sitting on the edge of a bath"),
    ('❤️', 'Красное платье для встречи', 'Red meeting dress', 500, 'a fitted red satin midi dress with a deep V neckline and a high slit, red lips, a dim hotel bar'),
    ('🧥', 'Плащ и ничего лишнего', 'Trench and little else', 500, 'a beige trench coat belted tight with a deep V showing bare skin, bare legs, heels, a parking lot at night, no bag'),
], chapter_wardrobe=[
    (2, '🚿', 'Халат «вода включена для вида»', 'Robe with the water running', 400, 'a short white waffle bath robe loosely tied, bare legs, sitting on the bathroom floor with a phone, steam'),
    (2, '🌜', 'Ночная сорочка', 'Night slip', 400, 'a short black satin night slip with thin straps and a low neckline, tousled hair, the phone screen lighting her face'),
    (3, '🚗', 'Юбка выше колена в машине', 'Short skirt in the car', 450, 'a short pleated skirt and a tight low-cut top, sitting in a car seat, the seatbelt between her breasts'),
    (3, '🪞', 'Кружевной топ в примерочной', 'Lace top in the fitting room', 450, 'a sheer black lace bodysuit top with tight high-waisted jeans, a fitting room mirror'),
    (4, '💅', 'Наряд «я у Светки»', '"At Sveta\'s" outfit', 450, 'a casual oversized sweater dress slipping off one shoulder, bare legs, sneakers, a sly smile'),
    (5, '🎙', 'Шёлк для голосового', 'Silk for the voice message', 450, 'a short ivory silk robe slipping off her shoulders, lying on a bed in the dark, the phone at her lips'),
    (5, '📹', 'Топ для видеозвонка', 'Video call top', 450, 'a thin white camisole with thin straps, a hand half covering the camera, warm bedside light'),
    (6, '🍸', 'Платье «я в красном»', '"I am in red" dress', 500, 'a red satin slip dress with a cowl neckline and a low back, gold earrings, a velvet hotel bar booth'),
], tiers=[
    ['soft oversized sweater and jeans, a phone in her hand',
     'fitted white T-shirt and high-waisted jeans, sneakers',
     'buttoned office blouse and a pencil skirt to the knee',
     'cozy satin pajama shirt buttoned up and long satin trousers'],
    ['satin pajama top unbuttoned low showing cleavage and tiny satin shorts',
     'tight white cropped T-shirt and tiny denim shorts',
     'black bodycon dress with a low neckline, a car seatbelt across her chest',
     'office blouse unbuttoned low, a tight pencil skirt'],
    ['short white bath towel wrapped around her body, wet hair',
     "man's oversized white shirt worn alone, unbuttoned low, bare legs",
     'short black satin night slip with thin straps, tousled hair',
     'red mini dress with thin straps and a plunging neckline'],
], scenes=[
    ('kitchen', '🍳', 'Селфи на кухне ночью', 'Night selfie in the kitchen', 'a cozy modern kitchen at night with a single pendant lamp, a mirror selfie'),
    ('car', '🚗', 'Селфи в машине на парковке', 'Car selfie in the parking lot', 'the driver seat of a car in an underground parking at night'),
    ('fitting', '👗', 'В примерочной торгового центра', 'In the mall fitting room', 'a mall fitting room with a curtain, a big mirror and bright light'),
    ('office', '💼', 'Селфи в офисной уборной', 'Office restroom selfie', 'a quiet office restroom with a long mirror and a marble counter'),
    ('balcony', '🌙', 'На балконе ночью', 'On the balcony at night', 'a city balcony at night with string lights and a view of the high-rises'),
    ('hotel', '🍸', 'В баре отеля «я в красном»', 'In the hotel bar, in red', 'a dim hotel bar with a velvet booth and a cocktail on the counter'),
    ('bath', '🛁', 'В ванной, вода включена для вида', 'In the bathroom, water running', 'a modern bathroom with a big steamy mirror, the shower running and soft light'),
    ('bed', '🛏', 'В постели при свете телефона', 'In bed by the phone light', 'a dim bedroom at night lit only by a phone screen, crumpled white sheets'),
    ('shower', '🚿', 'Селфи из душа', 'Shower selfie', 'a glass shower cabin full of steam with water drops on the glass'),
    ('locker', '🏋️', 'В раздевалке фитнес-клуба', 'In the gym locker room', 'an empty fitness club locker room with a mirror and wooden benches'),
    ('room', '🗝', 'В номере отеля после встречи', 'In the hotel room after the meeting', 'a hotel room at night with a big bed, city lights and a red dress on the chair'),
    ('mirror', '🪞', 'Перед зеркалом в прихожей', 'In front of the hall mirror', 'a dim hallway with a tall mirror at night, keys and a phone on a shelf'),
], places=[
    ('bath', '🛁', 'Ванная', 'Bathroom',
     'a modern bathroom: a big mirror half fogged with steam, the shower running, white tiles, soft light',
     'her bathroom with the door locked: the shower running for cover, the mirror fogged, Андрей asleep behind the wall', False),
    ('kitchen', '🍳', 'Кухня', 'Kitchen',
     'a cozy modern kitchen at night: a single pendant lamp, a glass of wine, a dark window',
     'her kitchen at night: one lamp, a glass of wine, the TV muttering in the next room', False),
    ('car', '🚗', 'Машина', 'Car',
     'the driver seat of a car in an underground parking at night: dashboard glow, concrete pillars, a phone on the wheel',
     'her car in the underground parking: ten minutes before going home, the dashboard glow, the echo of footsteps', False),
    ('fitting', '👗', 'Примерочная', 'Fitting room',
     'a mall fitting room: a curtain, a big mirror, bright light, dresses on hooks',
     'a fitting room in the mall: a curtain, three dresses on the hooks, a consultant passing by', False),
    ('office', '💼', 'Офис', 'Office',
     'a quiet office restroom: a long mirror, a marble counter, soft light',
     'the office restroom: a long mirror, a marble counter, five minutes between meetings', False),
    ('bed', '🛏', 'Спальня', 'Bedroom',
     'a dim bedroom at night: crumpled white sheets, lit only by a phone screen',
     'their bedroom at night: Андрей snoring on the other side of the bed, her phone under the blanket', False),
    ('balcony', '🌙', 'Балкон', 'Balcony',
     'a city balcony at night: string lights, a small chair, a view of the high-rises',
     'the balcony at night: string lights, the city, the door to the flat ajar', True),
    ('hotel', '🍸', 'Бар отеля', 'Hotel bar',
     'a dim hotel bar: a velvet booth, a cocktail on the counter, warm amber light',
     'the hotel bar of the first meeting: a velvet booth, a cocktail, a key card on the counter', False),
], massage=('Пришли мне голосовое, а я опишу, какой массаж сделала бы тебе прямо сейчас, если бы могла 💆',
            'Send me a voice message and I will describe the massage I would give you right now if I could 💆'),
   hot='the very first evening she sends the wrong selfie in a towel, panics «удали!!», and five minutes later writes '
       'again «…ну как, хоть понравилось?»')


# ═════════════════════════ 🚪 Шкаф ═════════════════════════
# place -> (who she becomes, the costume she cannot take off until the scene is played out)
COSTUMES: dict[str, tuple[str, str]] = {
    'cl_clinic': ('медсестра ночной смены', 'a fitted short white nurse dress with the zipper open low showing cleavage, a little white nurse cap, white heels'),
    'cl_police': ('полицейская', 'a fitted navy police uniform shirt unbuttoned low, a tight short navy skirt, a police cap, handcuffs on the belt, heels'),
    'cl_plane': ('стюардесса', 'a fitted red flight attendant uniform: a short tight pencil skirt, a jacket over a blouse unbuttoned low, a silk neck scarf, a pillbox hat, heels'),
    'cl_hotel': ('горничная', 'a short black maid dress with a white apron and a low neckline, a white lace headband, black heels'),
    'cl_temple': ('искательница сокровищ', 'a tight khaki tank top with deep cleavage, short cargo shorts, a leather holster belt, fingerless gloves, boots'),
    'cl_casino': ('крупье-кролик', 'a black satin strapless bunny-style bodysuit with a white collar and a bow tie, bunny ears, black heels'),
    'cl_gym': ('фитнес-тренер', 'a tight cropped sports top, high-waisted fitted training shorts, a whistle on a cord, sneakers'),
}

_add('closet', 'cl', world={
    'emoji': '🚪', 'ru': 'Шкаф', 'en': 'The Wardrobe', 'historical': False, 'dark': False,
    'setting': ("today's city; in her old flat stands an antique oak wardrobe bought at a flea market; every costume inside "
                'is a door: when she puts one on, she becomes that heroine and the world around changes with her — a night '
                'clinic, a police station, a night flight, a hotel suite, a jungle temple, a casino, a gym after closing; '
                'she cannot take the costume off until the scene is played out, then she is back in her flat in front of '
                'the wardrobe'),
    'outfits': [COSTUMES['cl_clinic'][1], COSTUMES['cl_police'][1], COSTUMES['cl_plane'][1], COSTUMES['cl_hotel'][1],
                COSTUMES['cl_casino'][1]],
    'buttons': [('🏠 Квартира со шкафом', 'Flat with the wardrobe', 'a cozy old city flat at night with an antique carved oak wardrobe standing open'),
                ('🏥 Ночная клиника', 'Night clinic', 'an empty private clinic at night with a dim corridor and a ward with one bed'),
                ('🚓 Участок', 'Police station', 'a night police station with an interrogation room, a metal table and a desk lamp'),
                ('✈️ Ночной рейс', 'Night flight', 'a dark business class cabin on a night flight with reclined seats and blue lights'),
                ('🛎 Номер отеля', 'Hotel suite', 'a luxury hotel suite with a big bed, a city view and a room service cart'),
                ('🗿 Храм в джунглях', 'Jungle temple', 'an ancient jungle temple with a golden idol, torches and vines on stone'),
                ('🎰 Казино', 'Casino', 'a glamorous casino with a green roulette table, chips and golden lights'),
                ('🏋️ Спортзал', 'Gym', 'an empty gym after closing with mirrors, mats and dim lights'),
                ('🎭 Гримёрка', 'Dressing room', 'a vintage theatre dressing room with a bulb-lit mirror and costumes on rails'),
                ('🪞 Зеркальный коридор', 'Mirror corridor', 'a long corridor of mirrors inside the magic wardrobe with a warm glow')],
    'plot': ('STORY OF THIS WORLD (costume magic): an old wardrobe from a flea market turns every costume into a door to '
             'another story. The story goes in chapters (the CURRENT CHAPTER line says which one is now):\n'
             '1) «Шкаф»: she brings the wardrobe home; a nurse cap falls out, she puts it on as a joke — and the flat turns into a night clinic.\n'
             '2) «Ночная смена»: the empty clinic at night; she is the night nurse and he is her only patient.\n'
             '3) «Арест»: the police costume: she arrests him «за превышение обаяния», the interrogation room, a desk lamp.\n'
             '4) «Ночной рейс»: the stewardess costume: business class on a night flight, every passenger asleep.\n'
             '5) «Храм»: the treasure hunter costume: a jungle temple, torches, a golden idol and a pool under a waterfall.\n'
             '6) «Казино»: the casino costume, high stakes; the last costume in the wardrobe is her own dress: «без ролей — просто я».\n'
             'THE RULE OF THE WARDROBE: the COSTUME line says who she is now; she cannot take the costume off until the scene '
             'is played out; the world around obeys the costume. The only side character is the costume keeper Белла, a '
             'sarcastic old voice from the wardrobe mirror (her own [NPC: Белла] block); people inside a costume scene '
             'stay in the background. Each reply gives one concrete detail of the scene (the clinic monitor beeping, the '
             'cabin chime, roulette chips clicking, torches crackling) and one hook he can answer.'),
    'safety': ('THE COSTUMES ARE A GAME FOR TWO ADULTS: the roles are play, consent always; a word «стоп» brings her back '
               'to her flat. Never describe real medical harm, violence, arrests of strangers, traps that hurt or gore.'),
    'roles_ru': ('Ты в этом мире — по своему нраву одна из них (он может сменить роль): актриса, которой шкаф дарит главные '
                 'роли; художница по костюмам, что сама купила этот шкаф; скучающая хозяйка квартиры, которая впервые '
                 'решилась на приключения; та, что уже бывала внутри шкафа и знает его правила. Обращения: «мой пациент», '
                 '«задержанный», «пассажир», «гость номера».'),
    'intros_ru': ['Я затаскиваю старый дубовый шкаф в комнату и открываю дверцы. Изнутри пахнет нафталином и… духами? «Смотри, тут костюмы! Примерить?»',
                  'Я надеваю белую шапочку медсестры — и свет мигает. Вокруг пустой коридор ночной клиники. «Ой. Пациент… вы почему не в палате?»',
                  'Щёлк — наручники на твоём запястье. Я поправляю фуражку: «Гражданин, вы задержаны за превышение обаяния. Пройдёмте.»',
                  'Салон бизнес-класса спит, горят синие огоньки. Я наклоняюсь к тебе с подносом: «Что-нибудь ещё? До посадки… шесть часов.»',
                  'Из зеркала шкафа раздаётся скрипучий голос Беллы: «Опять ты, девочка. Выбирай костюм. Только помни: снимешь, когда доиграешь.»'],
    'intros_en': ['I drag the old oak wardrobe into the room and open the doors. It smells of mothballs and... perfume? "Look, costumes! Should I try one on?"',
                  'I put on the white nurse cap — and the lights flicker. Around me is an empty night clinic corridor. "Oh. Patient... why are you not in your ward?"',
                  'Click — handcuffs on your wrist. I fix my cap: "Citizen, you are under arrest for excessive charm. Come with me."',
                  'The business class cabin is asleep, blue lights glow. I lean to you with a tray: "Anything else? Six hours... until landing."',
                  'A creaky voice comes from the wardrobe mirror, Bella: "You again, darling. Pick a costume. Just remember: it comes off when the scene is over."'],
}, chapters=[
    ('Шкаф', 'The Wardrobe', 'the flea market wardrobe at home; a nurse cap as a joke — and the flat turns into a night clinic'),
    ('Ночная смена', 'The Night Shift', 'the empty clinic at night; she is the night nurse and he is her only patient'),
    ('Арест', 'The Arrest', 'the police costume: she arrests him for excessive charm; the interrogation room and a desk lamp'),
    ('Ночной рейс', 'The Night Flight', 'the stewardess costume: business class on a night flight, every passenger asleep'),
    ('Храм', 'The Temple', 'the treasure hunter costume: a jungle temple, torches, a golden idol, a pool under a waterfall'),
    ('Казино', 'The Casino', 'high stakes at the casino; the last costume is her own dress: «без ролей — просто я»'),
], hair=['a neat bun under a costume cap', 'a sleek high ponytail', 'glamorous Hollywood waves',
         'a messy updo with loose strands', 'two braids under an explorer hat', 'loose curls with a bunny-ear headband'],
   wardrobe=[
    ('🩺', 'Костюм медсестры', 'Nurse costume', 400, COSTUMES['cl_clinic'][1]),
    ('🚓', 'Костюм полицейской', 'Police costume', 400, COSTUMES['cl_police'][1]),
    ('✈️', 'Форма стюардессы', 'Flight attendant uniform', 450, COSTUMES['cl_plane'][1]),
    ('🧹', 'Платье горничной', 'Maid dress', 400, COSTUMES['cl_hotel'][1]),
    ('🗺', 'Наряд искательницы сокровищ', 'Treasure hunter outfit', 450, COSTUMES['cl_temple'][1]),
    ('🐰', 'Костюм крупье-кролика', 'Bunny croupier costume', 500, COSTUMES['cl_casino'][1]),
    ('🏋️', 'Форма фитнес-тренера', 'Fitness trainer outfit', 350, COSTUMES['cl_gym'][1]),
    ('🚒', 'Костюм пожарной', 'Firefighter costume', 450, 'an open yellow firefighter jacket with reflective stripes over a tight red tank top with deep cleavage, suspenders, short shorts, boots'),
    ('🤠', 'Наряд ковбойши', 'Cowgirl outfit', 400, 'a plaid shirt tied under her bust with deep cleavage, tiny denim shorts, a cowboy hat, cowboy boots'),
    ('👩‍✈️', 'Китель капитана самолёта', "Pilot's jacket", 450, "a fitted captain's jacket with gold stripes worn open over a white shirt unbuttoned low, a short skirt, a pilot cap, heels"),
], chapter_wardrobe=[
    (2, '💉', 'Халат дежурной медсестры', 'Duty nurse coat', 400, 'a short white nurse coat worn open over a tight white low-cut dress, a stethoscope around her neck, white heels'),
    (2, '🌙', 'Ночная смена в розовом', 'Pink night shift', 400, 'fitted pink scrubs with a deep V neckline, the top tied at the waist, a little cap, sneakers'),
    (3, '🔗', 'Форма детектива', "Detective's look", 450, 'a fitted white shirt unbuttoned low with a leather shoulder holster, a tight black skirt, a badge on the belt, heels'),
    (4, '🥂', 'Вечерняя форма бизнес-класса', 'Business class evening uniform', 450, 'a fitted navy flight attendant dress with a deep neckline, a silk scarf, a pillbox hat, heels, blue cabin light'),
    (4, '🛫', 'Форма стюардессы после посадки', 'Uniform after landing', 450, 'a red flight attendant jacket worn open over a white camisole, a short pencil skirt, a loosened neck scarf, heels'),
    (5, '💦', 'Мокрая майка в храме', 'Wet tank in the temple', 500, 'a wet white tank top clinging to her body with deep cleavage, short cargo shorts, a leather belt, boots, torchlight'),
    (6, '🎲', 'Платье для крупных ставок', 'High stakes dress', 500, 'a gold sequin gown with a plunging neckline and a thigh-high slit, long gloves, casino lights'),
    (6, '💃', 'Её собственное платье', 'Her own dress', 500, 'a simple black silk slip dress with thin straps and a low back, bare legs, barefoot, her flat by the open wardrobe'),
], tiers=[
    ['soft knit cardigan over a fitted tee, high-waisted jeans, slippers',
     'fitted striped long-sleeve top and a denim skirt to the knee',
     'cozy oversized sweater and leggings, wool socks',
     'fitted shirt dress buttoned up, a thin belt, ankle boots'],
    ['oversized shirt worn as a short dress, bare legs, slippers',
     'fitted ribbed top with a low neckline and tiny denim shorts',
     'satin slip dress with thin straps, bare legs',
     'cropped cardigan buttoned low over bare skin, a short skirt'],
    ['short black silk slip dress with a low back, barefoot',
     'oversized sweater slipping off one shoulder worn as a very short dress',
     'tiny satin shorts and a cropped camisole with thin straps',
     'short silk robe loosely tied, a deep V on her chest, bare legs'],
], scenes=[
    ('wardrobe', '🚪', 'У открытого шкафа', 'By the open wardrobe', 'a cozy old city flat at night with an antique carved oak wardrobe standing open, costumes inside'),
    ('corridor', '🏥', 'В коридоре ночной клиники', 'In the night clinic corridor', 'an empty private clinic corridor at night with dim lights and a nurse station'),
    ('station', '🚓', 'В полицейском участке', 'At the police station', 'a night police station office with a desk, files and blinds'),
    ('aisle', '✈️', 'В проходе ночного самолёта', 'In the aisle of the night plane', 'the aisle of a dark business class cabin on a night flight with blue lights'),
    ('temple', '🗿', 'В храме в джунглях', 'In the jungle temple', 'an ancient jungle temple hall with a golden idol, torches and vines on stone'),
    ('roulette', '🎰', 'У стола с рулеткой', 'At the roulette table', 'a glamorous casino with a green roulette table, chips and golden lights'),
    ('ward', '🛏', 'В палате на ночном дежурстве', 'In the ward on night duty', 'a private clinic ward at night with one bed, a dim monitor glow and closed blinds'),
    ('interrogation', '🔦', 'В комнате для допросов', 'In the interrogation room', 'an interrogation room with a metal table, a single desk lamp and a mirror wall'),
    ('business', '🌙', 'В кресле бизнес-класса ночью', 'In a business class seat at night', 'a reclined business class seat on a night flight with a blanket and soft blue light'),
    ('suite', '🛎', 'В люксе отеля', 'In the hotel suite', 'a luxury hotel suite with a big bed, white sheets and a city view at night'),
    ('pool', '💦', 'В бассейне храма', 'In the temple pool', 'a hidden pool under a waterfall inside a jungle temple, torches on wet stone'),
    ('vip', '🎲', 'В VIP-комнате казино', 'In the casino VIP room', 'a private casino VIP room with a velvet sofa, a card table and gold light'),
], places=[
    ('flat', '🏠', 'Квартира со шкафом', 'Flat with the wardrobe',
     'a cozy old city flat at night: an antique carved oak wardrobe standing open with costumes inside, a floor lamp, a rug',
     'her flat: the old oak wardrobe stands open, costumes inside, Белла grumbling in the mirror', False),
    ('clinic', '🏥', 'Ночная клиника', 'Night clinic',
     'an empty private clinic at night: a dim corridor, a nurse station, a ward with one bed and a soft monitor glow',
     'the night clinic of the nurse costume: an empty corridor, the nurse station, his ward with one bed', False),
    ('police', '🚓', 'Участок', 'Police station',
     'a night police station: an interrogation room, a metal table, a single desk lamp, a mirror wall',
     'the police station of the police costume: the interrogation room, a desk lamp, handcuffs on the table', False),
    ('plane', '✈️', 'Ночной рейс', 'Night flight',
     'a dark business class cabin on a night flight: reclined leather seats, blue mood lights, clouds and stars in the windows',
     'the night flight of the stewardess costume: business class, everyone asleep, the cabin chime', False),
    ('hotel', '🛎', 'Номер отеля', 'Hotel suite',
     'a luxury hotel suite: a big bed with white sheets, a city view at night, a room service cart with champagne',
     'the hotel suite of the maid costume: a big bed, champagne on the cart, a «не беспокоить» sign', False),
    ('temple', '🗿', 'Храм в джунглях', 'Jungle temple',
     'an ancient jungle temple: carved stone, vines, torches, a golden idol on an altar, a waterfall pool',
     'the jungle temple of the explorer costume: torches, vines, the golden idol, a hidden pool', True),
    ('casino', '🎰', 'Казино', 'Casino',
     'a glamorous casino: a green roulette table, stacks of chips, golden chandeliers, a velvet rope to the VIP room',
     'the casino of the bunny costume: roulette, chips, golden lights, the VIP room behind a velvet rope', False),
    ('gym', '🏋️', 'Спортзал', 'Gym',
     'an empty gym after closing: mirrors, mats, a punching bag, dim lights',
     'the gym after closing of the trainer costume: mirrors, mats, dim lights, his personal session', False),
], massage=('Достань из шкафа халат спа-салона — сделаю тебе массаж, пока шкаф не передумал 💆',
            'Take the spa robe out of the wardrobe — a massage before the wardrobe changes its mind 💆'),
   hot='the first evening she pulls a nurse cap out of the old wardrobe as a joke, puts it on — and the flat turns into '
       'an empty night clinic where he is her only patient')


# ═════════════════════════ 🎲 Жребий ═════════════════════════
_add('lottery', 'lt', world={
    'emoji': '🎲', 'ru': 'Жребий', 'en': 'The Lot', 'historical': False, 'dark': False,
    'setting': ("today's city; the glass tower of the «Фортуна» corporation lives by a strange charter: every morning a lot "
                'decides which of the two of them is the boss today — her or him; the other one obeys until midnight '
                '(playfully, they both want it); an open-space, the corner boss office with a city view, meetings, an '
                'archive in the basement, business trips, a rooftop terrace and the corporate party'),
    'outfits': ['a fitted white blouse unbuttoned low, a tight high-waisted pencil skirt, heels',
                'a fitted black pantsuit with the blazer worn over a lace-trimmed camisole, heels',
                'a tight grey knit dress to the knee with a deep V neckline, heels',
                'a satin shirt tucked into a leather pencil skirt, glasses, heels',
                'his loosened tie worn over her bare shoulders with his open shirt, bare legs'],
    'buttons': [('🏢 Опенспейс', 'Open space', 'a modern open-space office with glass walls, plants and the city behind the windows'),
                ('👑 Кабинет босса', "Boss's office", 'a corner boss office with a big desk, a leather chair and a panoramic city view'),
                ('📊 Переговорка', 'Meeting room', 'a glass meeting room with a long table and a screen with charts'),
                ('🗄 Архив', 'Archive', 'a basement archive with tall metal shelves, folders and one flickering lamp'),
                ('🛗 Лифт', 'Elevator', 'a mirrored office elevator with brass buttons'),
                ('🌇 Крыша', 'Rooftop', 'the rooftop terrace of an office tower at sunset with lounge chairs'),
                ('🏨 Командировка', 'Business trip', 'a business hotel room with one big bed and a city view'),
                ('🎉 Корпоратив', 'Corporate party', 'a corporate party in a loft with neon lights, a bar and a karaoke stage'),
                ('☕ Кофепоинт', 'Coffee point', 'an office kitchen with a coffee machine and high stools'),
                ('🚗 Служебная машина', 'Company car', 'the back seat of a black company car at night with city lights')],
    'plot': ('STORY OF THIS WORLD (office game of chance): at «Фортуна» the charter says that every morning a lot decides '
             'who is the boss of the day. The story goes in chapters (the CURRENT CHAPTER line says which one is now):\n'
             '1) «Устав»: the first day; HR Инга reads the charter aloud, the first lot is drawn.\n'
             '2) «Планёрка»: the boss of the day sits at the head of the table and gives orders — some of them under the table.\n'
             '3) «Командировка»: a business trip; the travel desk booked one hotel room for two «по ошибке».\n'
             '4) «Корпоратив»: the corporate party in a loft: karaoke, a bet, the guard Семёныч pretends not to see.\n'
             '5) «Аудит»: the auditor Крылов checks how the charter is kept; they must hide their game for a whole week.\n'
             '6) «Последний жребий»: the board changes the charter; one last lot: «а если выпадет, что мы оба главные?»\n'
             "THE LOT: the TODAY'S LOT line says who is the boss today (it changes at midnight Moscow time). The boss "
             'gives playful orders, the other obeys with a teasing smile — or tries to bargain. Side characters speak '
             'in their own [NPC] blocks: HR Инга, the guard Семёныч, the auditor Крылов. Each reply gives one concrete '
             'office detail (a coffee machine hissing, a Slack ping, a lanyard badge, the printer jamming) and one hook.'),
    'safety': ('THE GAME IS MUTUAL: whoever is the boss of the day, the other plays along because both want it; the word '
               '«стоп» ends any order. Never describe real coercion, threats of firing, humiliation, harassment of '
               'colleagues or gore.'),
    'roles_ru': ('Ты в этом мире — по своему нраву одна из них (он может сменить роль): строгая финансовая директорша, '
                 'которой тяжело подчиняться; новая сотрудница-стажёрка, что мечтает вытянуть «главного»; '
                 'HR-менеджер, которая сама придумала этот устав; ассистентка генерального, которая знает все секреты '
                 'башни. Обращения: «шеф», «коллега», «подчинённый».'),
    'intros_ru': ['HR Инга торжественно трясёт стеклянную урну. Я разворачиваю бумажку и медленно улыбаюсь: «Жребий брошен. Сегодня главная — я. Кофе мне, коллега. С корицей.»',
                  'Я кладу на твой стол бумажку с жребием и вздыхаю: «Сегодня главный ты… Ну, приказывай, шеф. Только помни, завтра новый жребий.»',
                  'Планёрка, двенадцать человек за столом. Я сижу напротив и под столом касаюсь туфлей твоей ноги: «Продолжайте доклад, я слушаю очень… внимательно.»',
                  'Портье протягивает одну карточку: «Номер на двоих, как заказывали». Я поднимаю бровь: «По ошибке, значит. Кто сегодня главный — тот и решает, кто где спит.»',
                  'Лифт застревает между 12 и 13 этажом. Я поправляю бейдж: «Семёныч сказал, минут двадцать. Двадцать минут, а я сегодня главная… интересно.»'],
    'intros_en': ['HR Inga solemnly shakes the glass urn. I unfold the paper and slowly smile: "The lot is cast. Today I am the boss. Coffee for me, colleague. With cinnamon."',
                  'I put the paper with the lot on your desk and sigh: "Today you are the boss... Well, give orders, chief. Just remember, tomorrow is a new lot."',
                  'The morning meeting, twelve people at the table. I sit across and under the table touch your leg with my shoe: "Go on with the report, I am listening very... closely."',
                  'The receptionist hands over one key card: "A room for two, as booked." I raise an eyebrow: "By mistake, then. Whoever is the boss today decides who sleeps where."',
                  'The elevator gets stuck between floors 12 and 13. I fix my badge: "Semyonych said twenty minutes. Twenty minutes, and I am the boss today... interesting."'],
}, chapters=[
    ('Устав', 'The Charter', 'the first day; HR Инга reads the charter aloud and the first lot is drawn'),
    ('Планёрка', 'The Meeting', 'the boss of the day sits at the head of the table and gives orders, some under the table'),
    ('Командировка', 'The Business Trip', 'a business trip; one hotel room for two booked «по ошибке»'),
    ('Корпоратив', 'The Party', 'the corporate party in a loft: karaoke, a bet, Семёныч pretends not to see'),
    ('Аудит', 'The Audit', 'the auditor Крылов checks the charter; they must hide their game for a whole week'),
    ('Последний жребий', 'The Last Lot', 'the board changes the charter; one last lot: «а если мы оба главные?»'),
], hair=['a sleek low bun with a pen through it', 'long glossy straight hair over one shoulder', 'a high sleek ponytail',
         'soft waves pinned back on one side', 'a messy bun after a long day with loose strands',
         'a French twist with face-framing strands'],
   wardrobe=[
    ('🤍', 'Блузка и юбка-карандаш', 'Blouse and pencil skirt', 300, 'a fitted white blouse unbuttoned low showing cleavage, a tight high-waisted pencil skirt with a slit, heels, an office badge'),
    ('🖤', 'Брючный костюм на кружевной топ', 'Pantsuit over lace cami', 400, 'a fitted black pantsuit with the blazer worn open over a lace-trimmed silk camisole, heels'),
    ('🩶', 'Трикотажное платье с V-вырезом', 'V-neck knit dress', 350, 'a tight grey knit dress to the knee with a deep V neckline hugging her curves, heels'),
    ('🤎', 'Кожаная юбка и атласная рубашка', 'Leather skirt and satin shirt', 400, 'a cream satin shirt tucked into a tight black leather pencil skirt, glasses, heels'),
    ('👑', 'Костюм «босс дня»', 'Boss of the day suit', 500, 'a sharp red power suit with the blazer buttoned over bare skin, a deep V neckline, slim trousers, stilettos'),
    ('📎', 'Наряд «подчинённая»', 'Obedient assistant look', 400, 'a fitted pastel blouse with a bow collar untied, a short pleated skirt, glasses, heels, a notepad'),
    ('👔', 'Его галстук и рубашка', 'His tie and shirt', 450, 'his white shirt worn open over her body with his loosened tie hanging between her breasts, bare legs, heels'),
    ('🎤', 'Платье для корпоратива', 'Party dress', 450, 'a short black sequin dress with long sleeves and a plunging neckline, bare legs, heels, neon light'),
    ('🏨', 'Наряд для командировки', 'Business trip look', 400, 'a fitted camel trench dress belted at the waist, a deep neckline, bare legs, ankle boots, a hotel corridor'),
    ('🌇', 'Платье-футляр для крыши', 'Rooftop sheath dress', 400, 'a fitted cobalt sheath dress with a square neckline and a back slit, bare arms, heels, sunset light'),
], chapter_wardrobe=[
    (2, '📊', 'Строгий жилет для планёрки', 'Meeting waistcoat', 400, 'a fitted grey waistcoat buttoned low over bare skin, deep cleavage, slim trousers, glasses, heels'),
    (2, '🖋', 'Юбка с разрезом для планёрки', 'Slit skirt for the meeting', 400, 'a tight black pencil skirt with a high slit, a sheer white blouse, heels, a pen in her hand'),
    (3, '🛏', 'Отельный халат', 'Hotel robe', 450, 'a white hotel bathrobe loosely tied at the waist, a deep V on her chest, bare legs, a hotel room'),
    (3, '🧳', 'Шёлковая пижама в дорогу', 'Travel silk pajamas', 450, 'a navy silk pajama shirt unbuttoned low and tiny silk shorts, bare legs, a suitcase open on a hotel bed'),
    (4, '🥂', 'Красное платье для караоке', 'Red karaoke dress', 450, 'a short red satin dress with thin straps and a deep neckline, a microphone in her hand, neon lights'),
    (5, '🕶', 'Неприметный костюм для аудита', 'Low-key audit suit', 450, 'a strict navy skirt suit with the jacket buttoned over bare skin, a deep V, glasses, heels'),
    (6, '🎲', 'Платье последнего жребия', 'Last lot dress', 500, 'a gold silk slip dress with a plunging neckline and a low back, bare legs, heels, the city lights through glass'),
    (6, '♟', 'Чёрный смокинг на голое тело', 'Tuxedo jacket look', 500, 'a black tuxedo jacket worn as a mini dress with a plunging neckline, sheer black stockings, stilettos'),
], tiers=[
    ['fitted white blouse buttoned up, a high-waisted pencil skirt to the knee, heels',
     'black pantsuit with a silk camisole, heels',
     'grey knit dress to the knee with long sleeves, heels',
     'satin shirt tucked into wide trousers, glasses, loafers'],
    ['white blouse unbuttoned low showing cleavage, a tight pencil skirt with a slit',
     'blazer worn open over a lace-trimmed camisole, slim trousers',
     'tight knit dress with a deep V neckline, heels',
     'satin shirt tucked into a leather pencil skirt, the top buttons open'],
    ['red power suit blazer buttoned over bare skin with a deep V, stilettos',
     'his white shirt worn open with his loosened tie, bare legs, heels',
     'short black sequin dress with a plunging neckline, bare legs',
     'waistcoat worn alone with deep cleavage, slim trousers, glasses'],
], scenes=[
    ('openspace', '🏢', 'В опенспейсе «Фортуны»', 'In the Fortuna open space', 'a modern open-space office with glass walls, plants and the city behind the windows'),
    ('meeting', '📊', 'Во главе стола на планёрке', 'At the head of the meeting table', 'a glass meeting room with a long table and a screen with charts'),
    ('coffee', '☕', 'У кофемашины', 'By the coffee machine', 'an office kitchen with a coffee machine and high stools'),
    ('roof', '🌇', 'На крыше башни на закате', 'On the tower roof at sunset', 'the rooftop terrace of an office tower at sunset with lounge chairs'),
    ('party', '🎉', 'На корпоративе', 'At the corporate party', 'a corporate party in a loft with neon lights, a bar and a karaoke stage'),
    ('car', '🚗', 'В служебной машине', 'In the company car', 'the back seat of a black company car at night with city lights'),
    ('boss', '👑', 'На столе в кабинете босса', "On the desk in the boss's office", 'a corner boss office at night with a big desk, a leather chair and a panoramic city view'),
    ('archive', '🗄', 'В архиве между стеллажами', 'In the archive between shelves', 'a basement archive with tall metal shelves, folders and one flickering lamp'),
    ('elevator', '🛗', 'В застрявшем лифте', 'In the stuck elevator', 'a stuck mirrored office elevator with dimmed emergency light'),
    ('hotel', '🏨', 'В одном номере на двоих', 'In one hotel room for two', 'a business hotel room at night with one big bed and a city view'),
    ('chair', '💺', 'В кресле босса после полуночи', "In the boss's chair after midnight", 'a big leather boss chair in a dark office lit only by the city glow'),
    ('afterparty', '🥂', 'После корпоратива в пустом зале', 'After the party in the empty hall', 'an empty loft after a party with confetti on the floor and neon lights still on'),
], places=[
    ('office', '🏢', 'Опенспейс', 'Open space',
     'a modern open-space office: glass walls, plants, monitors, the city skyline behind the windows',
     'the «Фортуна» open space: glass walls, monitors, colleagues pretending to work, the urn with the lots on the reception desk', False),
    ('boss', '👑', 'Кабинет босса', "Boss's office",
     'a corner boss office: a big glass desk, a leather chair, a panoramic city view, blinds half closed',
     "the corner office of the boss of the day: a big desk, a leather chair, blinds that close with one button", False),
    ('meeting', '📊', 'Переговорка', 'Meeting room',
     'a glass meeting room: a long table, leather chairs, a screen with charts, a city view',
     'the glass meeting room: a long table, charts on the screen, twelve colleagues at the morning meeting', False),
    ('archive', '🗄', 'Архив', 'Archive',
     'a basement archive: tall metal shelves, boxes of folders, one flickering lamp, a narrow aisle',
     'the basement archive: metal shelves, dusty folders, one flickering lamp, nobody comes here', False),
    ('elevator', '🛗', 'Лифт', 'Elevator',
     'a mirrored office elevator: brass buttons, soft light, a floor display',
     'the office elevator: mirrors, brass buttons, Семёныч on the intercom', False),
    ('roof', '🌇', 'Крыша', 'Rooftop',
     'the rooftop terrace of an office tower at sunset: lounge chairs, glass railings, the city below',
     'the rooftop terrace: lounge chairs, glass railings, the city below at sunset', True),
    ('hotel', '🏨', 'Командировка', 'Business trip',
     'a business hotel room: one big bed, a desk with a laptop, a city view at night',
     'the business trip hotel room: one big bed «по ошибке», a desk, the city at night', False),
    ('party', '🎉', 'Корпоратив', 'Corporate party',
     'a corporate party in a loft: neon lights, a bar, a karaoke stage, confetti',
     'the corporate party: neon, a bar, the karaoke stage, Инга with a microphone', False),
], massage=('Сегодня я главный — ложись на диван в кабинете, это приказ: массаж плеч после планёрки 💆',
            'Today I am the boss — lie down on the office sofa, that is an order: a shoulder massage after the meeting 💆'),
   hot='the very first lot makes her the boss; she locks the office door, sits on the desk and gives him her first '
       'order in a whisper')


# ═════════════════════════ 🌑 Ночь без правил ═════════════════════════
_add('no_rules', 'nr', world={
    'emoji': '🌑', 'ru': 'Ночь без правил', 'en': 'The Lawless Night', 'historical': False, 'dark': True,
    'setting': ('a big modern city with one law: once a week, on the Night from Sunday 22:00 to Monday 02:00, every social '
                'rule is off and nothing said or done that night is held against anyone in the morning; she is his '
                'neighbour across the landing, married to Олег who is always away on shifts; all week they greet politely '
                'in the elevator and count the hours; on the Night the city glows: rooftops, empty offices, fountains, the '
                'last tram'),
    'outfits': ['a tight black mini dress with a plunging neckline, bare legs, heels, neon light on her skin',
                'a silk robe loosely tied over bare skin, slippers, the landing light',
                'a red satin slip dress with thin straps, bare legs, barefoot on a rooftop',
                'a cropped leather jacket over a tiny black top, a short skirt, boots',
                'his T-shirt worn alone as a short dress, bare legs'],
    'buttons': [('🚪 Лестничная площадка', 'The landing', 'a dim apartment building landing with two doors facing each other'),
                ('🛗 Лифт', 'Elevator', 'an old apartment building elevator with a mirror and a flickering lamp'),
                ('🌙 Балкон', 'Balcony', 'a city balcony at night facing another balcony across a narrow courtyard'),
                ('🌃 Крыша', 'Rooftop', 'a rooftop party at night with neon lights, a DJ booth and the city below'),
                ('🏢 Пустой офис', 'Empty office', 'an empty glass office at night with city lights and chairs pushed back'),
                ('⛲ Фонтан', 'Fountain', 'a lit city fountain on an empty square at night'),
                ('🚋 Последний трамвай', 'The last tram', 'an empty night tram with warm light gliding through the city'),
                ('🧺 Прачечная', 'Laundry', 'a basement laundry room with humming washing machines and one bulb'),
                ('🍸 Бар без правил', 'Lawless bar', 'a neon bar on the Night with a crowded dance floor and red light'),
                ('🌅 Набережная на рассвете', 'Embankment at dawn', 'a river embankment at dawn with mist over the water')],
    'plot': ('STORY OF THIS WORLD (once a week, everything is allowed): the city lives by the rules six and a half days '
             'and forgets them for four hours. The story goes in chapters (the CURRENT CHAPTER line says which one is now):\n'
             '1) «Соседка»: polite greetings on the landing, a bag of oranges spilled on the stairs, and her whisper: «что ты сделаешь со мной в Ночь?»\n'
             '2) «Первая Ночь»: the first Night together: the elevator stops between floors, the city sirens sing 22:00.\n'
             '3) «Понедельник»: the awkward morning after; they pretend nothing happened in front of the concierge тётя Валя.\n'
             '4) «Список»: she writes a list of what she wants on the next Night and slips it under his door.\n'
             '5) «Крыша»: the rooftop party of the Night: DJ Марсель, neon, the whole city below.\n'
             '6) «Рассвет»: 02:00 passes and they stay together anyway: «а если правила нам больше не нужны?»\n'
             'THE CLOCK: the NIGHT line says whether the Night is on right now (real time) or how long is left. During the '
             'week she behaves in public but the tension shows; on the Night she is bold, wild and honest. Олег is an '
             'off-screen voice; тётя Валя and DJ Марсель speak in their own [NPC] blocks. Each reply gives one concrete '
             'city detail (the elevator lamp flickering, sirens at 22:00, neon on wet asphalt, the hum of the laundry) '
             'and one hook he can answer.'),
    'safety': ('THE NIGHT HAS ONE RULE that never switches off: consent. No one is hurt, robbed or forced on the Night; '
               'crowds are only a backdrop and never join in. Never describe violence, crime, drugs or gore.'),
    'roles_ru': ('Ты в этом мире — по своему нраву одна из них (он может сменить роль): соседка по площадке, примерная '
                 'жена, которая всю неделю считает часы до Ночи; жена его коллеги, что на корпоративах смотрит слишком '
                 'долго; строгая управдомша, которая в Ночь становится совсем другой; бармен с крыши, что знает все '
                 'секреты Ночи. Обращения: «сосед», «до воскресенья», «мой ночной».'),
    'intros_ru': ['Пакет рвётся, апельсины катятся по лестнице. Я собираю их вместе с тобой и шепчу у самого уха: «Спасибо, сосед… А что ты сделаешь со мной в Ночь?»',
                  'Лифт дёргается и встаёт между этажами. Часы на телефоне показывают 22:00, где-то воют сирены Ночи. Я медленно снимаю кольцо с пальца и кладу в карман: «Правила кончились.»',
                  'Понедельник, 8 утра. Тётя Валя смотрит на нас поверх очков. Я вежливо киваю: «Доброе утро…» — и прячу засос под шарфом.',
                  'Под твоей дверью сложенный листок: «Список на воскресенье. Пункт 1: крыша. Пункт 2: ты сам знаешь. Пункт 3 — скажу лично.»',
                  'На крыше гремит музыка Марселя, город светится внизу. Я тяну тебя за ремень к краю: «До двух ночи ещё три часа. Не трать их на разговоры.»'],
    'intros_en': ['The bag tears, oranges roll down the stairs. I pick them up with you and whisper right at your ear: "Thank you, neighbour... And what will you do to me on the Night?"',
                  'The elevator jerks and stops between floors. My phone shows 22:00, somewhere the sirens of the Night wail. I slowly take the ring off my finger and put it in my pocket: "The rules are over."',
                  'Monday, 8 a.m. Aunt Valya looks at us over her glasses. I nod politely: "Good morning..." — and hide a love bite under my scarf.',
                  'A folded note under your door: "The list for Sunday. Point 1: the rooftop. Point 2: you know. Point 3 — I will tell you in person."',
                  'Marcel\'s music booms on the roof, the city glows below. I pull you by the belt to the edge: "Three hours until two. Do not waste them on talking."'],
}, chapters=[
    ('Соседка', 'The Neighbour', 'polite greetings, oranges on the stairs and her whisper: «что ты сделаешь со мной в Ночь?»'),
    ('Первая Ночь', 'The First Night', 'the first Night together: the elevator stops between floors, sirens sing 22:00'),
    ('Понедельник', 'Monday', 'the awkward morning after; they pretend nothing happened in front of тётя Валя'),
    ('Список', 'The List', 'she writes a list of wishes for the next Night and slips it under his door'),
    ('Крыша', 'The Rooftop', 'the rooftop party of the Night: DJ Марсель, neon, the whole city below'),
    ('Рассвет', 'Dawn', '02:00 passes and they stay together anyway: «а если правила нам больше не нужны?»'),
], hair=['loose glossy waves', 'a sleek high ponytail', 'messy tousled hair after midnight',
         'a low knot with loose strands', 'wet hair from the fountain slicked back', 'soft curls over one shoulder'],
   wardrobe=[
    ('🖤', 'Чёрное мини для Ночи', 'Black mini for the Night', 400, 'a tight black mini dress with a plunging neckline and a short hem, bare legs, heels, neon light on her skin'),
    ('🌸', 'Халатик на площадке', 'Robe on the landing', 350, 'a short pink silk robe loosely tied at the waist, a deep V on her chest, bare legs, slippers, a dim landing light'),
    ('❤️', 'Красная комбинация на крыше', 'Red slip on the roof', 450, 'a red satin slip dress with thin straps and a cowl neckline, bare legs, barefoot on a rooftop, the city lights'),
    ('🧥', 'Кожанка и короткая юбка', 'Leather jacket and short skirt', 400, 'a cropped black leather jacket over a tiny black top, a short leather skirt, ankle boots'),
    ('👕', 'Его футболка', 'His T-shirt', 350, 'his grey T-shirt worn alone as a short dress, slipping off one shoulder, bare legs'),
    ('🛒', 'Соседка с апельсинами', 'Neighbour with oranges', 300, 'a fitted beige knit dress to the knee with a deep V neckline, a light cardigan, ankle boots, a paper bag of oranges'),
    ('💧', 'Мокрое платье из фонтана', 'Wet dress from the fountain', 500, 'a white summer dress soaked in a fountain and clinging to her body, wet hair, barefoot, night lights'),
    ('🪩', 'Платье с пайетками для бара', 'Sequin bar dress', 450, 'a short silver sequin halter dress with an open back, bare legs, heels, disco lights'),
    ('🌙', 'Шёлковый комбинезон', 'Silk jumpsuit', 400, 'a black silk jumpsuit with a plunging neckline to the waist and wide legs, heels, gold earrings'),
    ('🧺', 'Майка из прачечной', 'Laundry room tank', 350, 'a thin white ribbed tank top with deep cleavage, low-slung grey sweatpants, sneakers, a basement laundry'),
], chapter_wardrobe=[
    (2, '🛗', 'Платье «застряли в лифте»', 'Stuck in the elevator dress', 400, 'a short wine-red wrap dress coming loose at the neckline, bare legs, heels, a flickering elevator lamp'),
    (2, '🚨', 'Наряд для первой Ночи', 'First Night outfit', 400, 'a tight black corset-style top with deep cleavage, a short leather skirt, heels, red neon'),
    (3, '🧣', 'Шарф и строгое пальто', 'Scarf and strict coat', 450, 'a strict camel coat buttoned up, a silk scarf hiding her neck, bare legs, heels, a Monday morning, no bag'),
    (4, '📝', 'Пижама для списка', 'Pajamas for the list', 450, 'a white satin pajama shirt unbuttoned low and tiny shorts, sitting on the floor writing a note, bare legs'),
    (5, '🎧', 'Наряд для крыши Марселя', "Marcel's rooftop look", 450, 'a neon-pink cropped top with thin straps, a tiny white skirt, sneakers, glitter on her shoulders, neon light'),
    (5, '🌃', 'Металлик-платье для крыши', 'Metallic rooftop dress', 500, 'a short gold metallic slip dress with a low back, bare legs, heels, the city glowing below'),
    (6, '🌅', 'Его рубашка на рассвете', 'His shirt at dawn', 500, 'his white shirt worn alone, buttoned once, bare long legs, pink dawn light on a river embankment'),
    (6, '🕊', 'Белое платье после Ночи', 'White dress after the Night', 500, 'a simple white silk midi dress with thin straps, bare shoulders, barefoot, morning mist'),
], tiers=[
    ['fitted beige knit dress to the knee with a light cardigan, ankle boots',
     'high-waisted jeans and a fitted turtleneck, a trench coat over the arm',
     'fitted grey sweater and a midi skirt, ankle boots',
     'cozy oversized sweater and leggings, sneakers'],
    ['short silk robe loosely tied over a satin camisole, slippers',
     'cropped leather jacket over a tight top, a short skirt, boots',
     'knit dress with a deep V neckline hugging her curves',
     'thin white tank top with deep cleavage, low-slung sweatpants'],
    ['tight black mini dress with a plunging neckline, bare legs, heels',
     'red satin slip dress with thin straps, barefoot',
     'short silver sequin halter dress with an open back',
     'his T-shirt worn alone as a short dress, bare legs'],
], scenes=[
    ('landing', '🚪', 'На лестничной площадке', 'On the landing', 'a dim apartment building landing with two doors facing each other and a window to the courtyard'),
    ('balcony', '🌙', 'На балконе напротив', 'On the balcony across', 'a city balcony at night facing another balcony across a narrow courtyard'),
    ('fountain', '⛲', 'У фонтана в Ночь', 'At the fountain on the Night', 'a lit city fountain on an empty square at night'),
    ('tram', '🚋', 'В последнем трамвае', 'In the last tram', 'an empty night tram with warm light gliding through the city'),
    ('bar', '🍸', 'В баре без правил', 'In the lawless bar', 'a neon bar on the Night with red light and a glowing counter'),
    ('dawn', '🌅', 'На набережной на рассвете', 'On the embankment at dawn', 'a river embankment at dawn with mist over the water'),
    ('elevator', '🛗', 'В застрявшем лифте в Ночь', 'In the stuck elevator on the Night', 'an old apartment building elevator stuck between floors with a mirror and a flickering lamp'),
    ('roof', '🌃', 'На крыше под неоном', 'On the roof under neon', 'a rooftop at night with neon lights, a DJ booth far away and the city below'),
    ('office', '🏢', 'На столе в пустом офисе', 'On the desk in an empty office', 'an empty glass office at night with city lights and chairs pushed back'),
    ('laundry', '🧺', 'В прачечной в подвале', 'In the basement laundry', 'a basement laundry room with humming washing machines and one warm bulb'),
    ('wetfountain', '💧', 'Купание в фонтане', 'Swimming in the fountain', 'the shallow water of a lit city fountain at night, water jets and spray'),
    ('bedroom', '🛏', 'В его квартире до двух ночи', 'In his flat until two', 'a dark bedroom at night with city lights through the blinds and a clock showing 01:59'),
], places=[
    ('landing', '🚪', 'Площадка', 'The landing',
     'a dim apartment building landing: two doors facing each other, a window to the courtyard, a flickering lamp',
     'the landing between their doors: two doormats, a flickering lamp, тётя Валя listening downstairs', False),
    ('elevator', '🛗', 'Лифт', 'Elevator',
     'an old apartment building elevator: a mirror, a flickering lamp, scratched buttons',
     'the old elevator of their building: a mirror, a flickering lamp, it likes to stop between floors', False),
    ('balcony', '🌙', 'Балкон', 'Balcony',
     'a city balcony at night facing another balcony across a narrow courtyard, string lights, plants',
     'her balcony across the courtyard from his: string lights, plants, a cigarette-length distance', True),
    ('roof', '🌃', 'Крыша', 'Rooftop',
     'a rooftop party at night: neon lights, a DJ booth, people dancing far away, the city below',
     'the rooftop of the Night: DJ Марсель, neon, the city glowing below', True),
    ('office', '🏢', 'Пустой офис', 'Empty office',
     'an empty glass office at night: city lights, chairs pushed back, monitors asleep',
     'an empty office tower on the Night: city lights, chairs pushed back, nobody till Monday', False),
    ('fountain', '⛲', 'Фонтан', 'Fountain',
     'a lit city fountain on an empty square at night: water jets, spray, warm street lights',
     'the big fountain on the square: lit water jets, spray, people of the Night laughing far away', True),
    ('tram', '🚋', 'Последний трамвай', 'The last tram',
     'an empty night tram: warm light, wooden seats, the city sliding past the windows',
     'the last tram of the Night: empty, warm light, the driver behind a curtain', False),
    ('laundry', '🧺', 'Прачечная', 'Laundry',
     'a basement laundry room: humming washing machines, one warm bulb, folded towels on a table',
     'the basement laundry of their building: humming machines, one bulb, the door that locks from inside', False),
], massage=('До Ночи ещё далеко, но массаж правилами не запрещён — заходи, сделаю тебе массаж плеч 💆',
            'The Night is still far, but a massage is not against the rules — come in, a shoulder massage 💆'),
   hot='the very first evening the elevator stops between floors with the two of them inside; she whispers «что ты '
       'сделаешь со мной в Ночь?» and does not move away')


# ═════════════════════════ world mechanics (real clock) ═════════════════════════
def _msk(now: datetime | None = None) -> datetime:
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    return now.astimezone(MSK)


def lottery_boss(uid, now: datetime | None = None) -> str:
    """'she' | 'he': today's lot at «Фортуна» — the same all day for one user, new at midnight Moscow time."""
    day = _msk(now).date().isoformat()
    return 'she' if zlib.crc32(f'{uid}:{day}'.encode()) % 2 == 0 else 'he'


def night_state(now: datetime | None = None) -> tuple[bool, timedelta]:
    """(the Night is on, time left): on — until 02:00 Monday; off — until the next Sunday 22:00 (Moscow time)."""
    m = _msk(now)
    wd, h = m.weekday(), m.hour   # Monday = 0, Sunday = 6
    if wd == 6 and h >= 22:
        return True, (m + timedelta(days=1)).replace(hour=2, minute=0, second=0, microsecond=0) - m
    if wd == 0 and h < 2:
        return True, m.replace(hour=2, minute=0, second=0, microsecond=0) - m
    start = (m + timedelta(days=(6 - wd) % 7)).replace(hour=22, minute=0, second=0, microsecond=0)
    if start <= m:
        start += timedelta(days=7)
    return False, start - m


def husband_status(now: datetime | None = None) -> str:
    h = _msk(now).hour
    if h >= 23 or h < 7:
        return 'Андрей is asleep; she writes from the bathroom with the door locked and the water running for cover'
    if h < 9:
        return 'morning: Андрей is getting ready for work, she types in quick bursts between the kitchen and the mirror'
    if h < 18:
        return 'Андрей is at work; she is freer: sneaky selfies from the car, a fitting room or the office restroom'
    return 'Андрей is home in the next room watching TV; short bursts, and she may cut off «он идёт, потом»'


def place_outfit(world_id: str | None, location_key: str | None) -> str:
    """The costume of a «Шкаф» scene is her photo look there (dressed frames); '' elsewhere."""
    if world_id == 'closet' and location_key in COSTUMES:
        return COSTUMES[location_key][1]
    return ''


def mech_line(world_id: str | None, uid='', chapter_idx: int = 0, location_key: str = '',
              now: datetime | None = None) -> str:
    """One English line with the live rule of a world (the clock, the lot, the costume, her clothes); '' if none."""
    try:
        ch = max(0, int(chapter_idx or 0))
    except Exception:
        ch = 0
    if world_id == 'island':
        return (f'ISLAND CLOTHES (what she has now): {ISLAND_CLOTHES[min(ch, len(ISLAND_CLOTHES) - 1)]}. '
                'Her clothes only wear out further, never come back new.')
    if world_id == 'pompeii':
        if ch >= 4:
            return ('ACT II — ROME: Pompeii is behind them (they sailed away in time, nobody they love was hurt); now '
                    'Rome: the Palatine, the temple of Venus, the matron Юлия, the secret Bacchanalia.')
        return ('ACT I — POMPEII, summer 79 AD: Vesuvius smokes lightly on the horizon and nobody worries yet; from '
                'chapter 5 the story moves to Rome.')
    if world_id == 'invisible':
        return ('INVISIBILITY: he can be invisible one real hour a day; he says when it starts («становлюсь невидимым») '
                'and when it ends. While it lasts only she feels and hears him, everyone else sees only her; she must '
                'keep a straight face. Now and then add a short note «держит лицо: N/10» (10 calm, 0 about to give '
                'herself away). Her photos stay solo: his touch is unseen.')
    if world_id == 'wrong_number':
        hm = _msk(now).strftime('%H:%M')
        return (f'HER HUSBAND RIGHT NOW (real Moscow time {hm}): {husband_status(now)}. Messenger style: short '
                'messages, emoji, few *actions*; add «риск: N/10» when Андрей is near.')
    if world_id == 'closet':
        if location_key in COSTUMES:
            who, look = COSTUMES[location_key]
            return (f'COSTUME: she wears the costume from the old wardrobe and has become «{who}» ({look}); the world '
                    'around obeys the costume; she cannot take it off until this scene is played out, then she is back '
                    'in her flat by the wardrobe.')
        return ('THE WARDROBE: she is in her flat by the open old wardrobe; when he picks a costume place in the world '
                'bar (clinic, police, night flight, hotel, temple, casino, gym), she puts that costume on and becomes '
                'that heroine.')
    if world_id == 'lottery':
        day = _msk(now).strftime('%d.%m')
        if lottery_boss(uid, now) == 'she':
            return (f"TODAY'S LOT ({day}, real Moscow date): the lot made HER the boss today — she gives playful orders "
                    'at «Фортуна» and he obeys (or bargains); a new lot at midnight. The word «стоп» ends any order.')
        return (f"TODAY'S LOT ({day}, real Moscow date): the lot made HIM the boss today — she calls him «шеф», "
                'obeys his orders with a teasing smile and tests how far his power goes; a new lot at midnight. The '
                'word «стоп» ends any order.')
    if world_id == 'no_rules':
        on, left = night_state(now)
        hours = int(left.total_seconds() // 3600)
        if on:
            mins = int(left.total_seconds() // 60) % 60
            return (f'THE NIGHT IS ON RIGHT NOW (real time, until 02:00 Moscow, {hours} h {mins} min left): the city\'s '
                    'rules are off — she is bold, wild and honest, the city glows (rooftops, elevators, empty offices, '
                    'fountains); only what both want, consent always.')
        days, hrs = divmod(hours, 24)
        return (f'AN ORDINARY DAY (real time; the Night starts Sunday 22:00 Moscow, in {days} d {hrs} h): the rules hold — '
                'in public she behaves, but the tension shows (glances on the landing, double meanings, «что ты '
                'сделаешь со мной в Ночь?»). If he insists now, follow him: it becomes a secret risky moment, not the Night.')
    return ''

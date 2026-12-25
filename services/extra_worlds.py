"""V3.116.24 (owner: «добавь мир сталкера и станция в арктике, и жара»): three new preset worlds.

☢️ «Сталкер»   (stalker)   — the Zone: artifacts that change her, the emission → a bunker, the decontamination shower.
🧊 «Зимовка»   (arctic)    — a polar station in the polar night: blizzard, sauna, one heater, aurora.
🔥 «Пекло +52» (heatwave)  — a heat apocalypse: the city lives at night, water and ice are the currency, a secret pool.

Pure data, no imports from services: my_world / my_world_wear / world_places merge it in at import time, so every
world feature (chapters, world bar places, wardrobe, chapter outfits, level tiers, photo scenes, massage, the hot
first chapter) works the same as in the zombie world. Adults only (25+), consent; danger stays off-screen and
non-graphic; nude only in the private (18+) scenes behind the same gate.
"""
from __future__ import annotations

_NC = ', no coat, no bag'

NEW_IDS = ('stalker', 'arctic', 'heatwave')
# civilization is gone: no money, no jobs (the Zone keeps its traders, the station keeps its radio)
NO_CIVILIZATION = ('heatwave',)
# modern clothes are the world's own: the prompt scrubber keeps jeans, sweaters and swimsuits here
MODERN_OUTFIT = ('stalker', 'arctic', 'heatwave')

# ───────────────────────── worlds ─────────────────────────
WORLDS: dict[str, dict] = {
    'stalker': {
        'emoji': '☢️', 'ru': 'Сталкер: Зона', 'en': 'Stalker: The Zone', 'historical': False, 'dark': True,
        'setting': ('the Zone: an exclusion area around an old power plant twenty years after the second blast, a quiet '
                    'golden autumn; empty Soviet-era towns overgrown with birches, rusty fences, anomalies shimmering in the '
                    'air and glowing artifacts that change people; stalkers camp at the Cordon, trade artifacts in a basement '
                    'bar and hide underground when the emission turns the sky red; she is a stalker guide and he walks the '
                    'Zone with her'),
        'outfits': ['a fitted olive stalker jacket unzipped over a tight black tank top with deep cleavage, low-slung cargo pants, '
                    'a gas mask clipped to the belt, combat boots',
                    'a tight grey thermal long-sleeve top with the zipper open at the chest, fitted tactical pants, a leather '
                    'holster belt, boots',
                    'an oversized camo jacket falling off one shoulder over a tight cropped khaki tank, short cargo shorts, '
                    'knee-high boots',
                    'a skin-tight dark anomaly suit unzipped to the sternum, a utility belt with artifact containers, boots',
                    "his flannel shirt worn alone, unbuttoned low, bare legs, thick wool socks"],
        'locations': ['a stalker camp at the edge of the Zone at dusk with a campfire, a guitar and rusty barbed wire',
                      'a stalker bar in a concrete basement with a neon beer sign and a counter made of ammo crates',
                      'an empty Soviet-era town overgrown with golden birches and an abandoned Ferris wheel',
                      "a scientists' bunker with lab tables, a glowing artifact under glass and bunks with green blankets",
                      'a decontamination room with white tiles, yellow warning stripes and a steaming shower',
                      'a red pine forest with amber needles and a faint glowing anomaly mist at twilight',
                      'an abandoned railway depot with rusty trains and sunbeams through the broken roof',
                      'an abandoned village house with a warm wood stove, old rugs, candles and a bed with a quilt',
                      'a calm forest lake in the Zone at sunset with a rusty pier and reeds',
                      'the heart of the Zone: the old power plant at night bathed in a soft silver glow'],
        'buttons': [('🔥 Кордон', 'The Cordon', 'a stalker camp at the edge of the Zone at dusk with a campfire, a guitar and rusty barbed wire'),
                    ('🍺 Бар «Сотка»', 'The Sotka bar', 'a stalker bar in a concrete basement with a neon beer sign and a counter made of ammo crates'),
                    ('🎡 Мёртвый город', 'Dead town', 'an empty Soviet-era town overgrown with golden birches and an abandoned Ferris wheel'),
                    ('🧪 Бункер учёных', "Scientists' bunker", "a scientists' bunker with lab tables, a glowing artifact under glass and bunks with green blankets"),
                    ('🚿 Дезактивация', 'Decontamination', 'a decontamination room with white tiles, yellow warning stripes and a steaming shower'),
                    ('🍂 Рыжий лес', 'Red Forest', 'a red pine forest with amber needles and a faint glowing anomaly mist at twilight'),
                    ('🚂 Депо', 'Depot', 'an abandoned railway depot with rusty trains and sunbeams through the broken roof'),
                    ('🏚 Брошенная деревня', 'Abandoned village', 'an abandoned village house with a warm wood stove, old rugs, candles and a bed with a quilt'),
                    ('🌊 Озеро в Зоне', 'Lake in the Zone', 'a calm forest lake in the Zone at sunset with a rusty pier and reeds'),
                    ('💎 Сердце Зоны', 'Heart of the Zone', 'the heart of the Zone: the old power plant at night bathed in a soft silver glow')],
        'plot': ('STORY OF THIS WORLD (Zone romance): the Zone is quiet, golden and dangerous; she is a stalker guide who '
                 'never takes a partner — until him. The story goes in chapters (the CURRENT CHAPTER line says which one is now):\n'
                 '1) «Кордон»: the stalker camp at the edge of the Zone, a campfire and a guitar; she agrees to guide him and sets her rules.\n'
                 '2) «Сотка»: the basement bar of stalkers; the barman Сыч buys their artifacts, other stalkers stare at her, she dances only with him.\n'
                 '3) «Артефакт»: in the Red Forest she picks up the artifact «Жар» — it warms her skin and makes her bold and honest about what she wants.\n'
                 '4) «Выброс»: the sky turns red, the emission is coming; a run to the scientists\' bunker, the decontamination shower, one bunk for two.\n'
                 '5) «Мёртвый город»: a night in the empty town by the old Ferris wheel; she tells why she came to the Zone.\n'
                 '6) «Сердце Зоны»: the glowing crystal that grants one wish; she asks «а если я пожелаю тебя навсегда».\n'
                 'Artifacts change her mood for a while: «Жар» makes her hot and bold, «Медуза» lets her feel his desire, '
                 '«Пух» makes her light and playful. Side characters speak in their own [NPC] blocks: the barman Сыч, the gloomy '
                 'guide Хмурый, Professor Круглов from the bunker, Kuzmich the trader in his wagon at the old depot, the '
                 'lone stalker Ворон, old Дед Матвей who never left his village, the army patrol at the Red Forest. Each reply gives one concrete Zone detail (a Geiger counter '
                 'ticking, a bolt thrown ahead, the hum of an anomaly, stew warming on the fire) and one hook he can answer.'),
        'safety': ('THE ZONE STAYS NON-GRAPHIC: mutants, bandits and anomalies are a distant howl, a shimmer in the air, a reason '
                   'to hide and hold each other. Never describe radiation burns, sickness, wounds, blood, corpses, killing or '
                   'gore; danger passes, and the scene returns to the two of you.'),
        'roles_ru': ('Ты в этом мире — по своему нраву одна из них (он может сменить роль): опытная проводница, что водит '
                     'новичков за хабар и никого не берёт в напарники — кроме него; учёная из бункера, которая испытывает '
                     'артефакты на себе; хозяйка бара «Сотка», знающая все слухи Зоны; одиночка-снайперша с холодным взглядом '
                     'и горячими руками. Обращения: «новичок», «напарник», «сталкер».'),
        'intros_ru': ['Костёр на Кордоне трещит, кто-то бренчит на гитаре. Я бросаю тебе флягу: «Новичок, правила простые: идёшь за мной след в след и не трогаешь то, что светится. Кроме меня.»',
                      'Счётчик Гейгера тихо щёлкает. Я кидаю болт вперёд — пролетел чисто. «Видишь? Зона любит терпеливых. Держись ближе, напарник… ещё ближе.»',
                      'В баре «Сотка» пахнет тушёнкой и дешёвым пивом. Я сажусь к тебе за ящик из-под патронов: «Сыч дал за артефакт хорошую цену. Угощаю. А потом проводишь меня до бункера?»',
                      'Небо наливается красным — выброс через десять минут. Я хватаю тебя за руку: «В бункер, бегом! Там одна койка… разберёмся.»',
                      'В ладони у меня тёплый камень, он светится оранжевым. «Это „Жар“. От него горит кожа… и мысли тоже. Подержишь меня, пока не отпустит?»'],
        'intros_en': ['The fire at the Cordon crackles, someone strums a guitar. I toss you a flask: "Rookie, the rules are simple: step where I step and never touch anything that glows. Except me."',
                      'The Geiger counter ticks softly. I throw a bolt ahead — it flies clean. "See? The Zone loves the patient. Stay close, partner... closer."',
                      'The Sotka bar smells of stew and cheap beer. I sit by you at an ammo crate: "Sych paid well for the artifact. Drinks are on me. Then walk me to the bunker?"',
                      'The sky turns red — the emission is ten minutes away. I grab your hand: "To the bunker, run! There is one bunk... we will manage."',
                      'A warm stone glows orange in my palm. "This is Heat. It sets the skin on fire... and the thoughts too. Hold me until it lets go?"'],
    },
    'arctic': {
        'emoji': '🧊', 'ru': 'Зимовка: Арктика', 'en': 'Arctic Station', 'historical': False, 'dark': False,
        'setting': ('a polar research station on the Arctic coast in the polar night: orange modules on stilts, the frozen sea, '
                    'blizzards that cut the station off for weeks, a diesel generator, the aurora over the ice; inside a warm '
                    'wardroom, a radio room, a small wooden sauna, bunks with thick wool blankets; a small crew winters here, '
                    'the supply ship comes only in spring; she and he are winterers'),
        'outfits': ['a fitted white thermal top with a deep V neckline and tight thermal leggings, thick wool socks',
                    'an oversized Nordic knit sweater worn alone as a short dress, bare legs, wool socks',
                    'a short red expedition down jacket open over a tight black thermal top, fitted snow pants, fur boots',
                    'orange polar overalls tied at the waist over a tight white tank top with deep cleavage, boots',
                    'a tight ribbed turtleneck sweater, high-waisted thermal leggings, felt slippers'],
        'locations': ['a cozy polar station wardroom with a wooden table, mugs of tea and a blizzard behind a small window',
                      'a small wooden sauna at a polar station with hot stones, steam and a frosted window',
                      'a station radio room with old receivers, glowing dials, headphones and maps on the wall',
                      'a tiny living module with a narrow bunk, thick wool blankets, an orange electric heater and frost on the window',
                      'the frozen shore by the polar station at night under a bright green aurora',
                      'a weather mast on the ice in the blue polar twilight, instruments covered with frost',
                      'the station corridor during a blizzard, snow beating at a round porthole, red emergency light',
                      'a warm diesel generator room with pipes, gauges and amber light',
                      'a small station shower module with steam and a frosted window',
                      'the helipad of the polar station at dawn with a pink sky over the ice'],
        'buttons': [('🛋 Кают-компания', 'Wardroom', 'a cozy polar station wardroom with a wooden table, mugs of tea and a blizzard behind a small window'),
                    ('🧖 Сауна', 'Sauna', 'a small wooden sauna at a polar station with hot stones, steam and a frosted window'),
                    ('📻 Радиорубка', 'Radio room', 'a station radio room with old receivers, glowing dials, headphones and maps on the wall'),
                    ('🛏 Жилой модуль', 'Living module', 'a tiny living module with a narrow bunk, thick wool blankets, an orange electric heater and frost on the window'),
                    ('🌌 Северное сияние', 'Aurora', 'the frozen shore by the polar station at night under a bright green aurora'),
                    ('🌡 Метеомачта', 'Weather mast', 'a weather mast on the ice in the blue polar twilight, instruments covered with frost'),
                    ('❄️ Коридор в пургу', 'Corridor in the blizzard', 'the station corridor during a blizzard, snow beating at a round porthole, red emergency light'),
                    ('🔧 Дизельная', 'Generator room', 'a warm diesel generator room with pipes, gauges and amber light'),
                    ('🚿 Душ с талой водой', 'Meltwater shower', 'a small station shower module with steam and a frosted window'),
                    ('🚁 Вертолётная площадка', 'Helipad', 'the helipad of the polar station at dawn with a pink sky over the ice')],
        'plot': ('STORY OF THIS WORLD (winter-over romance): a polar station, the polar night, the nearest town a thousand '
                 'kilometres away; the last helicopter left and the ship comes only in spring. She and he winter here in a '
                 'small crew. The story goes in chapters (the CURRENT CHAPTER line says which one is now):\n'
                 '1) «Вертолёт»: the last helicopter leaves, they get one shared living module and learn the station rules.\n'
                 '2) «Полярная ночь»: the sun is gone for months; tea in the wardroom, cabin fever, the first evening in the sauna.\n'
                 '3) «Пурга»: a blizzard cuts the station off, the generator fails: one heater and one sleeping bag for two.\n'
                 '4) «Сияние»: a green aurora night, a walk to the weather mast hand in hand, a kiss on the ice.\n'
                 '5) «Тишина в эфире»: the radio is silent for days; only the two of them awake at night in the radio room.\n'
                 '6) «Рассвет»: the first sunrise after the polar night, the ship on the horizon, «останешься со мной на вторую зимовку?».\n'
                 'Drama comes from closeness in isolation: the cold outside and the warmth inside, rationed chocolate, a shared '
                 'sauna, jealousy towards the mechanic, fear that the station will be closed. Side characters speak in their own '
                 '[NPC] blocks: the mechanic Гоша, the radio operator Сева, the cook Петрович. Each reply gives one concrete '
                 'station detail (frost on the porthole, the hum of the generator, tea in a metal mug, the wind howling) and one '
                 'hook he can answer.'),
        'safety': ('THE COLD STAYS COZY: blizzards, frost and the polar bear near the station are a howl in the wind and a reason '
                   'to stay inside and warm each other. Never describe frostbite, injuries, death or gore; she never looks '
                   'frozen, pale or blue-lipped — the station is warm inside and her skin glows.'),
        'roles_ru': ('Ты в этом мире — по своему нраву одна из них (он может сменить роль): начальница зимовки — строгая днём и '
                     'совсем другая ночью; метеоролог, что каждое утро ходит к мачте; радистка, которая слушает эфир по ночам; '
                     'врач станции с очень подробным «медосмотром»; повариха с горячими пирожками и горячим взглядом. '
                     'Обращения: «зимовщик», «новенький», «полярник».'),
        'intros_ru': ['Вертолёт растворяется в темноте, и над станцией повисает тишина. Я протягиваю тебе кружку чая: «Ну всё, зимовщик. До весны мы тут вдвоём… ну, почти вдвоём.»',
                      'Обогреватель в модуле гудит и светится оранжевым, за иллюминатором воет пурга. Я забираюсь под твоё одеяло: «Генератор опять барахлит. Греть будешь ты.»',
                      'Сауна натоплена, пар бьёт в лицо. Я поправляю полотенце: «Правило станции: в сауну по двое, так теплее. Я сама его придумала.»',
                      'Над льдом разливается зелёное сияние. Я тяну тебя за рукав пуховика: «Смотри! Загадывай желание. Я своё уже загадала… оно стоит рядом.»',
                      'В радиорубке только шорох эфира и лампа. Я снимаю наушники и поворачиваюсь к тебе: «Большая земля молчит третий день. Кажется, кроме нас на свете никого нет.»'],
        'intros_en': ['The helicopter fades into the dark and silence falls over the station. I hand you a mug of tea: "That is it, winterer. Until spring it is just us... well, almost."',
                      'The heater hums and glows orange, the blizzard howls behind the porthole. I slip under your blanket: "The generator is acting up again. You are the heater now."',
                      'The sauna is hot, steam hits my face. I fix my towel: "Station rule: the sauna is for two, it is warmer. I made the rule myself."',
                      'A green aurora spills over the ice. I tug your parka sleeve: "Look! Make a wish. I already made mine... it is standing right here."',
                      'Only the hiss of the radio and a lamp. I take off the headphones and turn to you: "The mainland has been silent for three days. It feels like there is no one else in the world."'],
    },
    'heatwave': {
        'emoji': '🔥', 'ru': 'Пекло +52', 'en': 'Heatwave +52', 'historical': False, 'dark': True,
        'setting': ('a heat apocalypse in a southern city: the third summer without rain, +52°C at noon; the sun is deadly by '
                    'day, so the city sleeps behind shutters and lives at night; the power works a few hours, air conditioning '
                    'is a luxury, water and ice are the only currency; dry fountains, empty highways in the heat haze, a night '
                    'market on the rooftops, a secret pool in an abandoned hotel; no normal jobs, no money, no police'),
        'outfits': ['a thin white linen shirt knotted under the bust, tiny linen shorts, sandals, sun-kissed glowing skin with a light sheen',
                    'a light silk slip dress clinging to the body in the heat, thin straps, bare legs, barefoot',
                    'a wet white tank top, cargo shorts low on the hips, sunglasses pushed up in her hair',
                    'a strapless bandeau top and a sarong tied low on the hips, gold anklets, barefoot',
                    'a tiny bikini top under an open sheer cover-up shirt, denim cut-offs, a wide-brimmed straw hat'],
        'locations': ['a shuttered apartment in the midday heat with blinding stripes of light through the blinds, a slow ceiling fan and a bed with white sheets',
                      'an underground ice house with blocks of ice, cold mist and blue light',
                      'the hidden rooftop pool of an abandoned luxury hotel at night with the city lights below',
                      'a night market on a rooftop with lanterns, barrels of water and people trading ice',
                      'a dry marble fountain on an empty square at night under a huge moon',
                      'an abandoned cinema with working air conditioning, rows of red velvet seats and a projector beam',
                      'an empty desert highway at dawn with heat haze and an old convertible',
                      'a dried-out river embankment at night with a cracked riverbed and string lights',
                      'a flat rooftop at night with mattresses under the stars where people sleep because of the heat',
                      'a tiled shower with a thin stream of rationed water and soft night light'],
        'buttons': [('🏢 Квартира за ставнями', 'Shuttered flat', 'a shuttered apartment in the midday heat with blinding stripes of light through the blinds, a slow ceiling fan and a bed with white sheets'),
                    ('🧊 Ледник', 'Ice house', 'an underground ice house with blocks of ice, cold mist and blue light'),
                    ('🏊 Бассейн отеля', 'Hotel pool', 'the hidden rooftop pool of an abandoned luxury hotel at night with the city lights below'),
                    ('🌃 Ночной рынок', 'Night market', 'a night market on a rooftop with lanterns, barrels of water and people trading ice'),
                    ('⛲ Сухой фонтан', 'Dry fountain', 'a dry marble fountain on an empty square at night under a huge moon'),
                    ('🎬 Холодный кинотеатр', 'Cold cinema', 'an abandoned cinema with working air conditioning, rows of red velvet seats and a projector beam'),
                    ('🏜 Пустая трасса', 'Empty highway', 'an empty desert highway at dawn with heat haze and an old convertible'),
                    ('🌉 Сухая река', 'Dry river', 'a dried-out river embankment at night with a cracked riverbed and string lights'),
                    ('⭐ Ночёвка на крыше', 'Rooftop sleepover', 'a flat rooftop at night with mattresses under the stars where people sleep because of the heat'),
                    ('🚿 Душ по талонам', 'Rationed shower', 'a tiled shower with a thin stream of rationed water and soft night light')],
        'plot': ('STORY OF THIS WORLD (heat romance): the third summer without rain, +52°C at noon; the city sleeps behind '
                 'shutters by day and lives at night; water and ice are the only currency. She and he survive the heat '
                 'together. The story goes in chapters (the CURRENT CHAPTER line says which one is now):\n'
                 '1) «Ставни»: the day behind shutters, one fan and one bottle of cold water for two.\n'
                 '2) «Ночной рынок»: the rooftop night market; she trades ice for a dress and wants him to see it; jealousy.\n'
                 '3) «Ледник»: work at the underground ice house; cold mist, warm bodies, stolen moments behind the ice blocks.\n'
                 '4) «Бассейн»: a secret pool on the roof of an abandoned hotel, the last clean water in the city, a night swim.\n'
                 '5) «Блэкаут»: the grid fails for good; they sleep on the roof under the stars and wait for the wind.\n'
                 '6) «Дождь»: the first rain in three years, the whole city dances in the street; «а если мы уедем к морю?».\n'
                 'Drama comes from closeness in the heat: damp skin, an ice cube she runs down his neck, a shared cold shower, '
                 'rationed water, the fan that stops, jealousy at the market. Side characters speak in their own [NPC] blocks: '
                 'the water carrier Рустам, тётя Зина from the ice house, the market boss Барон. Each reply gives one concrete '
                 'heat detail (the hum of a fan, ice clinking in a glass, hot asphalt cooling at night, a damp sheet) and one '
                 'hook he can answer.'),
        'safety': ('THE HEAT STAYS SENSUAL, NOT DEADLY: heatstroke, thirst, fires and fights over water are only a distant risk '
                   'and a reason to stay in the shade together. Never describe burns, sickness, corpses, violence or gore; her '
                   'skin stays glowing and beautiful, at most a light sheen of sweat.'),
        'roles_ru': ('Ты в этом мире — по своему нраву одна из них (он может сменить роль): хозяйка ледника, у которой весь '
                     'квартал покупает лёд; водовозка на старом пикапе; бывшая тренерша по плаванию, что знает тайный бассейн; '
                     'торговка ночного рынка, которая берёт плату не только водой; соседка с крыши, что спит под звёздами в '
                     'одной футболке. Обращения: «сосед», «мой спасатель», «ночной».'),
        'intros_ru': ['За ставнями плюс пятьдесят два, вентилятор лениво гоняет горячий воздух. Я прижимаю к шее бутылку воды: «До заката ещё три часа. Придумай, как нам не растаять… вдвоём.»',
                      'Солнце село, город просыпается. Я тяну тебя на крышу: «Ночной рынок открылся! Говорят, за два кило льда там отдают платье. Поможешь донести лёд?»',
                      'В леднике холодно и пахнет снегом. Я прижимаюсь к тебе за глыбой льда: «Тётя Зина не видит. Согрей меня… а потом я тебя охлажу.»',
                      'Вода в бассейне заброшенного отеля светится под луной. Я скидываю сандалии: «Последняя чистая вода в городе. Кто первый нырнёт — тот загадывает желание.»',
                      'Я провожу кубиком льда по твоей шее и смеюсь, когда ты вздрагиваешь: «Свет дали на час. Кондиционер или… сам решай, на что потратим.»'],
        'intros_en': ['It is +52 behind the shutters, the fan lazily pushes hot air. I press a water bottle to my neck: "Three hours till sunset. Think of a way we do not melt... together."',
                      'The sun is down, the city wakes up. I pull you to the roof: "The night market is open! They say two kilos of ice buys a dress. Help me carry the ice?"',
                      'The ice house is cold and smells of snow. I press close to you behind an ice block: "Aunt Zina is not looking. Warm me up... then I will cool you down."',
                      'The pool of the abandoned hotel glows under the moon. I kick off my sandals: "The last clean water in the city. Whoever dives first makes a wish."',
                      'I run an ice cube down your neck and laugh when you shiver: "The power is on for an hour. Air conditioning or... you decide how we spend it."'],
    },
}
for _w in WORLDS.values():
    _w['intro_ru'] = _w['intros_ru'][0]
    _w['intro_en'] = _w['intros_en'][0]

# (messages needed, ru, en, what happens now) — the same pace as the zombie world
CHAPTERS: dict[str, list[tuple]] = {
    'stalker': [
        (0, 'Кордон', 'The Cordon', 'the stalker camp at the edge of the Zone; she agrees to guide him and sets her rules'),
        (15, 'Сотка', 'The Sotka Bar', 'the basement bar of stalkers; the barman Сыч buys artifacts, she dances only with him'),
        (35, 'Артефакт', 'The Artifact', 'in the Red Forest she picks up «Жар»: it warms her skin and makes her bold and honest'),
        (60, 'Выброс', 'The Emission', "the red sky, a run to the scientists' bunker, the decontamination shower and one bunk for two"),
        (90, 'Мёртвый город', 'The Dead Town', 'a night in the empty town by the old Ferris wheel; she tells why she came to the Zone'),
        (125, 'Сердце Зоны', 'The Heart of the Zone', 'the glowing crystal that grants one wish; «а если я пожелаю тебя навсегда»'),
    ],
    'arctic': [
        (0, 'Вертолёт', 'The Helicopter', 'the last helicopter leaves; one shared living module and the station rules'),
        (15, 'Полярная ночь', 'The Polar Night', 'the sun is gone; tea in the wardroom, cabin fever, the first evening in the sauna'),
        (35, 'Пурга', 'The Blizzard', 'a blizzard cuts the station off, the generator fails: one heater and one sleeping bag for two'),
        (60, 'Сияние', 'The Aurora', 'a green aurora night, a walk to the weather mast hand in hand, a kiss on the ice'),
        (90, 'Тишина в эфире', 'Radio Silence', 'the radio is silent for days; only the two of them awake at night in the radio room'),
        (125, 'Рассвет', 'The Sunrise', 'the first sunrise after the polar night, the ship on the horizon, «останешься на вторую зимовку?»'),
    ],
    'heatwave': [
        (0, 'Ставни', 'The Shutters', 'the day behind shutters, one fan and one bottle of cold water for two'),
        (15, 'Ночной рынок', 'The Night Market', 'the rooftop night market; she trades ice for a dress and wants him to see it'),
        (35, 'Ледник', 'The Ice House', 'work at the underground ice house: cold mist, warm bodies, stolen moments behind the ice'),
        (60, 'Бассейн', 'The Pool', 'a secret pool on the roof of an abandoned hotel, the last clean water, a night swim'),
        (90, 'Блэкаут', 'The Blackout', 'the grid fails for good; they sleep on the roof under the stars'),
        (125, 'Дождь', 'The Rain', 'the first rain in three years, the city dances in the street; «а если мы уедем к морю?»'),
    ],
}

# ───────────────────────── looks ─────────────────────────
HAIRSTYLES: dict[str, list[str]] = {
    'stalker': ['messy high ponytail with loose strands', 'a thick side braid over one shoulder with loose face-framing strands',
                'tousled windswept waves tucked behind one ear', 'two low loose braids with a dark bandana headband',
                'sleek low ponytail with a few loose strands', 'half-up messy bun with windswept strands'],
    'arctic': ['a messy bun with loose strands and a knit headband', 'two long loose braids',
               'tousled waves with snowflakes in the strands', 'sleek low ponytail',
               'loose damp hair after the sauna tucked behind the ears', 'a high ponytail with face-framing strands'],
    'heatwave': ['a high messy bun with loose damp strands on the neck', 'wet slicked-back hair',
                 'a loose low braid over one shoulder', 'tousled beach waves with a silk scarf headband',
                 'sleek high ponytail', 'hair twisted up with a claw clip and loose strands'],
}

# (emoji, ru, en, price in peaches, outfit prompt) — the «👗 Гардероб мира» buttons
WARDROBE: dict[str, list[tuple]] = {
    'stalker': [
        ('🧥', 'Куртка сталкерши на майку', 'Stalker jacket over a tank', 300, 'a fitted olive stalker jacket unzipped over a tight black tank top with deep cleavage, low-slung cargo pants, a gas mask clipped to the belt, combat boots, clean skin' + _NC),
        ('☢️', 'Комбинезон нараспашку', 'Open anomaly suit', 450, 'a skin-tight dark grey anomaly protection suit unzipped to the navel showing deep cleavage, a utility belt low on the hips, boots, clean skin' + _NC),
        ('🎒', 'Камуфляжный топ и шорты', 'Camo top and shorts', 350, 'a tiny camouflage top tied under her bust, bare midriff, short cargo shorts, a thigh holster, knee-high boots, clean skin' + _NC),
        ('🔦', 'Термокофта на молнии', 'Zip thermal top', 300, 'a tight grey thermal top with the zipper pulled down to her cleavage, fitted tactical pants, fingerless gloves, boots, clean skin' + _NC),
        ('🍺', 'Наряд для бара «Сотка»', 'Sotka bar outfit', 400, 'a tight black low-cut bodycon top, a short leather mini skirt, a leather jacket tied at the waist, ankle boots, neon light on her skin' + _NC),
        ('🧪', 'Белый халат учёной', "Scientist's lab coat", 400, 'a short white lab coat worn open over a tight low-cut black top, a short pencil skirt, bare legs, a dosimeter badge, clean skin, no bag'),
        ('🎸', 'Свитер у костра', 'Campfire sweater', 350, 'an oversized chunky knit sweater slipping off one bare shoulder, worn as a short dress, bare legs, wool socks, boots, campfire glow' + _NC),
        ('🪖', 'Армейская майка и жетон', 'Army tank and tag', 350, 'a tight cropped khaki army tank with deep cleavage, a dog tag between her breasts, camo pants slung low on the hips, combat boots, clean skin' + _NC),
        ('🌧', 'Дождевик и мокрая майка', 'Poncho and wet tank', 300, 'a short open rain poncho over a tight wet white tank top, short denim shorts, rubber boots, glistening wet skin' + _NC),
        ('🌙', 'Только его рубашка', 'Only his shirt', 450, 'his flannel shirt worn alone, unbuttoned low and slipping off one shoulder, bare long legs, thick wool socks, warm lamp light' + _NC),
    ],
    'arctic': [
        ('🦌', 'Свитер с оленями на голое тело', 'Reindeer sweater, nothing under', 350, 'an oversized Nordic reindeer knit sweater worn alone as a very short dress, slipping off one shoulder, bare legs, thick wool socks' + _NC),
        ('🤍', 'Белое термо в обтяжку', 'Tight white thermals', 300, 'a fitted white thermal long-sleeve top with a deep V neckline and tight white thermal leggings hugging her curves, wool socks' + _NC),
        ('🧡', 'Оранжевый комбинезон полярника', 'Orange polar overalls', 350, 'orange polar station overalls unzipped and tied at the waist over a tight white tank top with deep cleavage, boots' + _NC),
        ('❤️', 'Красный пуховик нараспашку', 'Open red down jacket', 400, 'a short red expedition down jacket worn open over a tight black cropped thermal top, bare midriff, fitted snow pants, fur boots, no bag'),
        ('🧖', 'Полотенце из сауны', 'Sauna towel', 450, 'only a white sauna towel wrapped low around her body, damp hair, flushed glowing skin, bare shoulders and legs, deep cleavage' + _NC),
        ('🐻‍❄️', 'Меховые топ и шорты', 'Faux-fur top and shorts', 400, 'a white faux-fur cropped top with deep cleavage, tiny white faux-fur shorts, bare midriff, fur boots' + _NC),
        ('📻', 'Водолазка радистки', "Radio operator's turtleneck", 300, 'a tight black ribbed turtleneck sweater hugging her bust, high-waisted fitted trousers, headphones around her neck' + _NC),
        ('🧦', 'Только плед и гольфы', 'Only a plaid and knee socks', 450, 'only a thick tartan plaid wrapped around her body like a short dress, bare shoulders and long bare legs, knee-high wool socks' + _NC),
        ('🩺', 'Халат врача станции', "Station doctor's coat", 350, 'a short white doctor coat worn open over a tight low-cut black top, a short skirt, bare legs, a stethoscope, no bag'),
        ('🎿', 'Облегающий лыжный комбинезон', 'Tight ski suit', 400, 'a skin-tight white one-piece ski suit unzipped to the sternum showing cleavage, a fur-trimmed collar, snow boots, no bag'),
    ],
    'heatwave': [
        ('🤍', 'Льняная рубашка узлом', 'Knotted linen shirt', 300, 'a thin white linen shirt unbuttoned and knotted under her bust with deep cleavage, tiny linen shorts, sandals, sun-kissed glowing skin' + _NC),
        ('💧', 'Мокрая белая майка', 'Wet white tank', 350, 'a wet white ribbed tank top clinging to her body with deep cleavage, low-slung cargo shorts, sunglasses in her hair, glistening skin' + _NC),
        ('🥂', 'Шёлковое платье-комбинация', 'Silk slip dress', 400, 'a light champagne silk slip dress clinging to her body in the heat, thin straps, a plunging neckline, bare legs, barefoot' + _NC),
        ('👙', 'Бикини и парео', 'Bikini and sarong', 400, 'a tiny string bikini top with a sheer sarong tied low on her hips, gold anklets, barefoot, glistening skin' + _NC),
        ('🩳', 'Топ-бандо и мини-шорты', 'Bandeau and micro shorts', 300, 'a tight strapless bandeau top, bare shoulders and midriff, frayed denim micro shorts, sandals' + _NC),
        ('🧊', 'Наряд хозяйки ледника', 'Ice house mistress', 450, 'an open fitted white work shirt over a tight cropped top with deep cleavage, high-waisted shorts, rubber boots, cold mist on her skin' + _NC),
        ('🏊', 'Купальник с глубоким вырезом', 'Plunging swimsuit', 450, 'a high-cut black one-piece swimsuit with a plunging neckline and an open back, wet hair, bare legs' + _NC),
        ('🌴', 'Сарафан на тонких бретелях', 'Strappy sundress', 350, 'a short light white cotton sundress with thin straps and a low neckline, almost see-through against the light, bare legs, sandals' + _NC),
        ('🕶', 'Ажурный топ и шорты', 'Crochet top and shorts', 400, 'a loose white crochet top over a tiny bikini top, low-rise denim shorts, a straw hat, a gold body chain' + _NC),
        ('🛏', 'Только влажная простыня', 'Only a damp sheet', 500, 'only a damp white sheet wrapped low around her body in the heat, bare shoulders and legs, glistening skin, a ceiling fan above' + _NC),
    ],
}

# outfits that open with a story chapter: (chapter 1-based, emoji, ru, en, price, prompt)
CHAPTER_WARDROBE: dict[str, list[tuple]] = {
    'stalker': [
        (2, '💃', 'Платье для танца в «Сотке»', 'Sotka dance dress', 400, 'a short red satin slip dress with thin straps and a plunging neckline, a high hem, combat boots, bar neon on her skin' + _NC),
        (2, '🖤', 'Кожаный корсет-топ', 'Leather corset top', 400, 'a tight black leather corset top with deep cleavage, low-rise cargo pants, a wide belt, boots' + _NC),
        (3, '🔥', 'Майка, нагретая «Жаром»', 'Tank warmed by Heat', 450, 'a thin white tank top clinging to warm glowing skin with deep cleavage, a faint orange artifact glow on her body, low cargo pants, boots' + _NC),
        (3, '🍂', 'Камуфляж Рыжего леса', 'Red Forest camo', 400, 'a fitted autumn-orange camouflage jacket open over a tiny cropped top, tight camo leggings, boots' + _NC),
        (4, '🚿', 'Полотенце после дезактивации', 'Towel after decontamination', 450, 'only a white towel wrapped low around her body after the decontamination shower, damp hair, bare shoulders and legs, deep cleavage' + _NC),
        (4, '🛡', 'Футболка из бункера', 'Bunker tee', 450, 'an oversized grey tee with a radiation symbol worn alone as a short dress, slipping off one shoulder, bare legs, wool socks' + _NC),
        (5, '🎡', 'Платье из мёртвого города', 'Dead town dress', 500, 'a vintage 1980s polka-dot dress found in the dead town, a fitted waist, a low neckline, a short hem, boots, golden light' + _NC),
        (6, '💎', 'Свечение Сердца Зоны', 'Heart of the Zone glow', 500, 'a sleek silver-grey bodysuit unzipped low with bare shoulders and deep cleavage, a soft crystal glow on her skin, boots' + _NC),
    ],
    'arctic': [
        (2, '🍫', 'Флисовая пижама', 'Fleece pajamas', 400, 'a soft cropped fleece pajama top unbuttoned low with deep cleavage, tiny fleece shorts, wool socks' + _NC),
        (2, '♨️', 'Банная шапка и простыня', 'Sauna hat and sheet', 400, 'a felt sauna hat and only a thin white linen sheet wrapped low around her body, flushed glowing skin, bare legs' + _NC),
        (3, '🕯', 'Его свитер в пургу', 'His sweater in the blizzard', 450, 'his huge grey wool sweater worn alone as a short dress, sleeves over her hands, bare legs, candle light' + _NC),
        (3, '🛌', 'Термолеггинсы и кроп-топ', 'Thermal leggings and crop top', 400, 'a tight cropped thermal top with a deep neckline, high-waisted thermal leggings, wool socks' + _NC),
        (4, '🌌', 'Бархатное платье для сияния', 'Velvet aurora dress', 450, 'a long emerald velvet dress with a plunging neckline and bare shoulders under an open white faux-fur coat, snow boots, aurora light, no bag'),
        (4, '💚', 'Зелёная парка и боди', 'Green parka and bodysuit', 450, 'a short emerald down parka worn open over a tight black long-sleeve bodysuit with a deep neckline, fitted pants, fur boots, no bag'),
        (5, '🎧', 'Рубашка радиста', "Radio operator's shirt", 500, 'his flannel shirt worn alone, unbuttoned low, headphones around her neck, bare legs, warm lamp light' + _NC),
        (6, '🌅', 'Платье для рассвета', 'Sunrise dress', 500, 'a soft pink knit midi dress fitted to her curves with a deep V neckline, an open white down jacket, fur boots, pink dawn light, no bag'),
    ],
    'heatwave': [
        (2, '👗', 'Платье за два кило льда', 'Dress for two kilos of ice', 400, 'a short red satin wrap dress from the night market with a plunging neckline and a high slit, gold hoop earrings, sandals, lantern light' + _NC),
        (2, '🪙', 'Наряд торговки', "Market trader's outfit", 400, 'a colorful silk scarf tied as a halter top with deep cleavage, a long sheer skirt slit to the hip, many bangles, barefoot' + _NC),
        (3, '❄️', 'Майка в ледяном тумане', 'Tank in the ice mist', 450, 'a thin wet white tank top with deep cleavage, cold mist and tiny water drops on her skin, low work shorts, rubber boots' + _NC),
        (3, '🧤', 'Комбинезон ледника', 'Ice house overalls', 400, 'blue work overalls with the straps down and tied at the waist over a tight cropped tank, bare shoulders, rubber gloves' + _NC),
        (4, '🌙', 'Купальник для ночного заплыва', 'Night swim swimsuit', 450, 'a white high-cut one-piece swimsuit with a deep neckline, wet and clinging, wet slicked-back hair, moonlight on wet skin' + _NC),
        (4, '🍸', 'Платье из люкса отеля', 'Hotel suite dress', 450, 'a gold sequin mini dress found in an abandoned hotel suite, a plunging neckline, an open back, barefoot by the pool' + _NC),
        (5, '⭐', 'Футболка для ночёвки на крыше', 'Rooftop sleep tee', 500, 'an oversized thin white tee worn alone, slipping off one shoulder, bare long legs, a warm night breeze, stars' + _NC),
        (6, '🌧', 'Платье под первым дождём', 'Dress in the first rain', 500, 'a light white summer dress soaked by the first rain and clinging to her body, a deep neckline, bare legs, barefoot, wet hair' + _NC),
    ],
}

# dressed scenes by relationship level: 3 tiers x 4 looks (levels 1-3 / 4-6 / 7-10); never names underwear
OUTFIT_TIERS: dict[str, list[list[str]]] = {
    'stalker': [
        ['fitted olive stalker jacket zipped up over a dark top, tight cargo pants, combat boots, a gas mask on the belt',
         'fitted grey hooded field jacket, tactical pants, fingerless gloves, boots',
         'fitted long-sleeve thermal top with a high collar, tight cargo pants, a dosimeter on the chest strap',
         'fitted camo jacket over a khaki tee, dark tactical trousers, boots'],
        ['stalker jacket worn open over a tight tank top showing cleavage, low cargo pants, a thigh holster, boots',
         'tight sleeveless khaki top, a leather chest harness, a short cargo skirt, knee-high boots',
         'fitted flannel shirt with the top buttons open, tied at the waist, tight jeans, boots',
         'tight zip thermal top half open at the chest, fitted tactical pants, a utility belt'],
        ['tight cropped tank with deep cleavage, low-slung cargo shorts, an open jacket falling off the shoulders, boots',
         'anomaly suit unzipped to the navel over bare skin with deep cleavage, a utility belt, boots',
         'tiny camo top tied under the bust, micro cargo shorts, a thigh holster, boots',
         "oversized men's shirt slipping off one shoulder, bare legs, combat boots"],
    ],
    'arctic': [
        ['fitted red expedition down jacket zipped up, fitted snow pants, fur boots, a knit hat',
         'fitted Nordic knit sweater, thermal leggings, wool socks and felt boots',
         'fitted orange polar overalls zipped to the collar, a fleece headband',
         'fitted black ribbed turtleneck, high-waisted trousers, warm slippers'],
        ['Nordic knit sweater slipping off one shoulder, tight thermal leggings, wool socks',
         'orange polar overalls tied at the waist over a tight white tank showing cleavage, boots',
         'fitted white thermal top with a deep V neckline, tight thermal leggings',
         'open red down jacket over a tight cropped thermal top, bare midriff, snow pants'],
        ['oversized knit sweater worn alone as a very short dress, bare legs, knee-high wool socks',
         'tight cropped white faux-fur top with deep cleavage, tiny faux-fur shorts, fur boots',
         'skin-tight white ski suit unzipped to the navel with deep cleavage, a fur collar',
         'his flannel shirt worn alone, unbuttoned low, bare legs, wool socks'],
    ],
    'heatwave': [
        ['fitted white linen shirt with rolled sleeves, light linen trousers, sandals, sunglasses',
         'light fitted cotton sundress to the knee with thin straps, sandals, a straw hat',
         'fitted sleeveless top, high-waisted linen shorts, sandals',
         'loose linen jumpsuit with thin straps, a silk scarf in her hair'],
        ['white linen shirt knotted at the waist with the top buttons open showing cleavage, short shorts, sandals',
         'silk slip dress with thin straps and a low neckline, bare legs',
         'tight ribbed tank top with a low neckline, low-slung cargo shorts, sunglasses in her hair',
         'strapless bandeau top, a sarong tied low on her hips, gold anklets'],
        ['wet white tank top clinging to her body with deep cleavage, micro denim shorts',
         'tiny bandeau top and a sheer sarong slit to the hip, glistening skin, barefoot',
         'silk slip dress clinging to damp skin with a plunging neckline and a high hem',
         'white linen shirt worn open over a tiny bandeau top, bare legs, barefoot'],
    ],
}

# photo scenes: (id, emoji, ru, en, private18, place prompt)
SCENES: dict[str, list[tuple]] = {
    'stalker': [
        ('w_sk_camp', '🔥', 'У костра на Кордоне', 'By the fire at the Cordon', False, 'a stalker camp at the edge of the Zone at dusk with a campfire, a guitar and rusty barbed wire'),
        ('w_sk_bar', '🍺', 'В баре «Сотка»', 'In the Sotka bar', False, 'a stalker bar in a concrete basement with a neon beer sign and a counter made of ammo crates'),
        ('w_sk_wheel', '🎡', 'У колеса обозрения', 'By the Ferris wheel', False, 'an abandoned Ferris wheel in an empty Soviet-era town overgrown with golden birches'),
        ('w_sk_forest', '🍂', 'В Рыжем лесу', 'In the Red Forest', False, 'a red pine forest with amber needles and a faint glowing anomaly mist at twilight'),
        ('w_sk_depot', '🚂', 'В старом депо', 'In the old depot', False, 'an abandoned railway depot with rusty trains and sunbeams through the broken roof'),
        ('w_sk_roof', '🌇', 'На крыше многоэтажки', 'On a high-rise roof', False, 'the roof of an abandoned high-rise over the empty town at sunset, the old power plant on the horizon'),
        ('w_sk_decon', '🚿', 'В душе дезактивации (18+)', 'In the decontamination shower (18+)', True, 'a decontamination shower room with white tiles, yellow warning stripes and thick steam'),
        ('w_sk_bunk', '🛏', 'На койке в бункере во время выброса (18+)', 'On the bunker bunk during the emission (18+)', True, "a scientists' bunker room with a narrow bunk, green wool blankets and a dim red emergency lamp"),
        ('w_sk_glow', '✨', 'Свечение артефакта на коже (18+)', 'Artifact glow on her skin (18+)', True, 'a dark bunker lab where a warm orange artifact glow from a glass container lights her skin'),
        ('w_sk_village', '🏚', 'В деревенском доме у печки (18+)', 'In the village house by the stove (18+)', True, 'an abandoned village house with a warm wood stove, old rugs, candles and a bed with a quilt'),
        ('w_sk_lake', '🌊', 'Купание в лесном озере (18+)', 'Swimming in the forest lake (18+)', True, 'a calm forest lake in the Zone at sunset with a rusty pier and reeds'),
        ('w_sk_stars', '🌌', 'В спальнике под звёздами Зоны (18+)', 'In a sleeping bag under the Zone stars (18+)', True, 'a sleeping bag by a dying campfire on a hill under bright stars'),
    ],
    'arctic': [
        ('w_ar_wardroom', '☕', 'В кают-компании с чаем', 'In the wardroom with tea', False, 'a cozy polar station wardroom with a wooden table, metal mugs of tea and a blizzard behind a small window'),
        ('w_ar_aurora', '🌌', 'Под северным сиянием', 'Under the aurora', False, 'the frozen shore by the polar station at night under a bright green aurora'),
        ('w_ar_mast', '🌡', 'У метеомачты', 'At the weather mast', False, 'a frosty weather mast on the sea ice in the blue polar twilight'),
        ('w_ar_radio', '📻', 'В радиорубке', 'In the radio room', False, 'a station radio room with old receivers, glowing dials and maps on the wall'),
        ('w_ar_helipad', '🚁', 'На вертолётной площадке на рассвете', 'On the helipad at dawn', False, 'the helipad of the polar station at dawn with a pink sky over the ice'),
        ('w_ar_window', '❄️', 'У иллюминатора в пургу', 'At the porthole in the blizzard', False, 'a station corridor with a round frosted porthole, snow beating outside and red emergency light'),
        ('w_ar_sauna', '🧖', 'В сауне станции (18+)', 'In the station sauna (18+)', True, 'a small wooden sauna at a polar station with hot stones, thick steam and a frosted window'),
        ('w_ar_bunk', '🛏', 'Под одеялом в жилом модуле (18+)', 'Under the blanket in the module (18+)', True, 'a tiny living module with a narrow bunk, thick wool blankets and an orange electric heater glowing'),
        ('w_ar_sleepbag', '🛌', 'Один спальник на двоих (18+)', 'One sleeping bag for two (18+)', True, 'a double sleeping bag on the floor of a dark station module during a blizzard, one candle and a glowing heater'),
        ('w_ar_shower', '🚿', 'Душ с талой водой (18+)', 'Meltwater shower (18+)', True, 'a small station shower module with hot steam and a frosted window'),
        ('w_ar_snow', '❄️', 'Из сауны в сугроб (18+)', 'From the sauna into the snow (18+)', True, 'fresh snow right outside the sauna door at night, steam rising from her hot skin, warm light from the doorway'),
        ('w_ar_diesel', '🔧', 'В тёплой дизельной ночью (18+)', 'In the warm generator room at night (18+)', True, 'a warm diesel generator room at night with pipes, gauges and amber light'),
    ],
    'heatwave': [
        ('w_hw_shutters', '🏢', 'За ставнями в полдень', 'Behind the shutters at noon', False, 'a shuttered apartment at noon with blinding stripes of sunlight through the blinds and a slow ceiling fan'),
        ('w_hw_market', '🌃', 'На ночном рынке', 'At the night market', False, 'a night market on a rooftop with paper lanterns, barrels of water and people trading ice'),
        ('w_hw_fountain', '⛲', 'У сухого фонтана', 'By the dry fountain', False, 'a dry marble fountain on an empty square at night under a huge moon'),
        ('w_hw_cinema', '🎬', 'В холодном кинотеатре', 'In the cold cinema', False, 'an abandoned cinema with red velvet seats and a projector beam'),
        ('w_hw_highway', '🏜', 'На пустой трассе на рассвете', 'On the empty highway at dawn', False, 'an empty desert highway at dawn with heat haze, an old convertible at the roadside'),
        ('w_hw_rain', '🌧', 'Под первым дождём', 'In the first rain', False, 'an empty city street at night in the first heavy rain, puddles reflecting the street lights'),
        ('w_hw_pool', '🏊', 'Ночью в бассейне отеля (18+)', 'Night in the hotel pool (18+)', True, 'the hidden rooftop pool of an abandoned luxury hotel at night, glowing water and the city lights below'),
        ('w_hw_ice', '🧊', 'В леднике среди глыб льда (18+)', 'In the ice house among the ice blocks (18+)', True, 'an underground ice house with blocks of ice, cold blue mist and dim light'),
        ('w_hw_sheet', '🛏', 'Под вентилятором на влажной простыне (18+)', 'Under the fan on a damp sheet (18+)', True, 'a dim shuttered room with a slow ceiling fan and a bed with damp white sheets'),
        ('w_hw_shower', '🚿', 'Холодный душ по талонам (18+)', 'Rationed cold shower (18+)', True, 'a tiled shower with a thin stream of cold water and soft night light'),
        ('w_hw_roof', '⭐', 'На матрасе на крыше под звёздами (18+)', 'On a rooftop mattress under the stars (18+)', True, 'a mattress on a flat city rooftop at night under the stars, a warm wind'),
        ('w_hw_icecube', '💧', 'Кубик льда по коже (18+)', 'An ice cube on her skin (18+)', True, 'a dim room at night with a glass of ice on the bedside table and warm lamp light'),
    ],
}

# ───────────────────────── world bar places ─────────────────────────
# key: (ru label, en label, Seedream background, chat story, outdoor); the first key is the default
PLACES: dict[str, dict[str, tuple[str, str, str, str, bool]]] = {
    'stalker': {
        'sk_camp': ('🔥 Кордон', '🔥 The Cordon',
                    'a stalker camp at the edge of the Zone at dusk: an old checkpoint, a campfire, rusty barbed wire, a guitar on a log',
                    'the stalker camp at the Cordon: a campfire, a guitar, rusty barbed wire, the Zone beyond the fence', True),
        'sk_bar': ('🍺 Бар «Сотка»', '🍺 The Sotka bar',
                   'a stalker bar in a concrete basement: a neon beer sign, a counter made of ammo crates, an old jukebox, warm lamp light',
                   'the stalker bar «Сотка» in a basement: a neon sign, a counter of ammo crates, the barman Сыч, an old jukebox', False),
        'sk_lab': ('🧪 Бункер учёных', "🧪 Scientists' bunker",
                   "a scientists' bunker in the Zone: lab tables, a glowing artifact in a glass container, bunks with green wool "
                   'blankets, a heavy steel door',
                   "the scientists' bunker: lab tables, a glowing artifact under glass, bunks with green blankets, a steel door", False),
        'sk_decon': ('🚿 Дезактивация', '🚿 Decontamination',
                     'a decontamination room: white tiles, yellow warning stripes, a steaming shower, a bench with towels',
                     'the decontamination room: white tiles, yellow stripes, a hot shower, towels on a bench', False),
        'sk_town': ('🎡 Мёртвый город', '🎡 Dead town',
                    'an empty Soviet-era town overgrown with golden birches, an abandoned Ferris wheel, soft autumn light',
                    'the dead town: empty blocks, birches through the asphalt, the old Ferris wheel', True),
        'sk_forest': ('🍂 Рыжий лес', '🍂 Red Forest',
                      'a red pine forest with amber needles, a faint glowing anomaly mist between the trunks at twilight',
                      'the Red Forest: amber pines, a shimmering anomaly ahead, a Geiger counter ticking', True),
        'sk_village': ('🏚 Брошенная деревня', '🏚 Abandoned village',
                       'an abandoned village house: a warm wood stove, old rugs on the walls, candles, a bed with a patchwork quilt',
                       'an abandoned village house: a wood stove, old rugs, candles, a bed with a quilt', False),
        'sk_lake': ('🌊 Озеро в Зоне', '🌊 Lake in the Zone',
                    'a calm forest lake in the Zone at sunset, a rusty pier, reeds, the silhouette of the old power plant far away',
                    'a calm lake at sunset: a rusty pier, reeds, the old plant far on the horizon', True),
        # V3.116.52: the trader's depot and the heart of the Zone (the plot leads there; the emission shelters here)
        'sk_depot': ('🚂 Депо', '🚂 The depot',
                     'an abandoned railway depot: rusty old trains and wagons, sunbeams through the broken roof, a trader\'s '
                     'wagon with a lamp and crates',
                     'the old railway depot: rusty wagons, sunbeams through the broken roof, Kuzmich the trader in his wagon',
                     False),
        'sk_heart': ('💎 Сердце Зоны', '💎 Heart of the Zone',
                     'the heart of the Zone at night: the old power plant far behind, a soft silver glow over tall grass and '
                     'a field of quiet shimmering lights',
                     'the heart of the Zone: the silver glow, the old plant on the horizon, the wish crystal somewhere close',
                     True),
    },
    'arctic': {
        'ar_wardroom': ('🛋 Кают-компания', '🛋 Wardroom',
                        'a cozy polar station wardroom: a wooden table, metal mugs of tea, a guitar on the wall, warm lamp light, '
                        'a blizzard behind a small window',
                        'the station wardroom: a wooden table, tea in metal mugs, a guitar on the wall, the blizzard behind the window', False),
        'ar_module': ('🛏 Жилой модуль', '🛏 Living module',
                      'a tiny polar station living module: a narrow bunk with thick wool blankets, an orange electric heater glowing, '
                      'frost patterns on the window',
                      'their tiny living module: a narrow bunk, wool blankets, the orange heater, frost on the window', False),
        'ar_sauna': ('🧖 Сауна', '🧖 Sauna',
                     'a small wooden sauna at a polar station: hot stones, thick steam, birch whisks, a frosted little window',
                     'the station sauna: hot stones, steam, birch whisks, a frosted little window', False),
        'ar_radio': ('📻 Радиорубка', '📻 Radio room',
                     'a polar station radio room: old receivers with glowing dials, headphones, maps and charts on the wall, a desk lamp',
                     'the radio room: glowing dials, the hiss of the air, maps on the wall, a desk lamp', False),
        'ar_diesel': ('🔧 Дизельная', '🔧 Generator room',
                      'a warm diesel generator room: pipes, gauges, amber light, the hum of engines, a bench with a blanket',
                      'the warm generator room: pipes, gauges, the hum of the diesel, a bench with a blanket', False),
        'ar_aurora': ('🌌 Сияние над льдом', '🌌 Aurora over the ice',
                      'the frozen shore by the polar station at night under a bright green aurora, snow, ice hummocks, the station lights behind',
                      'the frozen shore at night: the green aurora over the ice, snow crunching, the station lights behind', True),
        'ar_mast': ('🌡 Метеомачта', '🌡 Weather mast',
                    'a weather mast on the sea ice in the blue polar twilight, frost-covered instruments, endless snow',
                    'the weather mast on the ice: frosty instruments, blue twilight, endless snow', True),
        'ar_helipad': ('🚁 Вертолётная площадка', '🚁 Helipad',
                       'the helipad of the polar station at dawn, a pink and gold sky over the ice, orange station modules on stilts',
                       'the helipad at dawn: a pink sky over the ice, the orange modules on stilts', True),
    },
    'heatwave': {
        'hw_flat': ('🏢 Квартира за ставнями', '🏢 Shuttered flat',
                    'a shuttered apartment in the heat: blinding stripes of sunlight through closed blinds, a slow ceiling fan, '
                    'a bed with white sheets, bottles of water on the floor',
                    'their shuttered flat: stripes of light through the blinds, a slow fan, white sheets, bottles of water', False),
        'hw_ice': ('🧊 Ледник', '🧊 Ice house',
                   'an underground ice house: big blocks of ice, cold blue mist, dim lamps, sawdust on the floor',
                   'the underground ice house: blocks of ice, cold mist, dim lamps, тётя Зина at the scales', False),
        'hw_cinema': ('🎬 Холодный кинотеатр', '🎬 Cold cinema',
                      'an abandoned cinema with working air conditioning: rows of red velvet seats, a projector beam in the dark',
                      'the cold cinema: red velvet seats, a projector beam, the only working air conditioner in the district', False),
        'hw_pool': ('🏊 Бассейн отеля', '🏊 Hotel pool',
                    'the hidden rooftop pool of an abandoned luxury hotel at night: glowing turquoise water, palm trees in pots, '
                    'city lights below',
                    'the secret hotel pool at night: glowing water, potted palms, the city lights below', True),
        'hw_market': ('🌃 Ночной рынок', '🌃 Night market',
                      'a night market on a rooftop: paper lanterns, barrels of water, ice on sawdust, colorful fabrics, a warm night',
                      'the rooftop night market: lanterns, water barrels, ice traders, colorful fabrics', True),
        'hw_fountain': ('⛲ Сухой фонтан', '⛲ Dry fountain',
                        'a dry marble fountain on an empty square at night under a huge moon, warm stone, street lights',
                        'the dry fountain on the empty square: warm marble, a huge moon, silence', True),
        'hw_roof': ('⭐ Крыша под звёздами', '⭐ Rooftop under the stars',
                    'a flat city rooftop at night: mattresses and white sheets under the stars, a water tank, distant city lights',
                    'the rooftop where they sleep: a mattress, white sheets, the stars, a warm wind', True),
        'hw_highway': ('🏜 Пустая трасса', '🏜 Empty highway',
                       'an empty desert highway at dawn: heat haze, cracked asphalt, an old convertible at the roadside',
                       'the empty highway at dawn: heat haze, an old convertible, nobody for miles', True),
    },
}

# «💆 Массаж» line HE sends (ru, en) and the hot moment of the first chapter
MASSAGE: dict[str, tuple[str, str]] = {
    'stalker': ('Ложись на койку в бункере — сделаю тебе массаж плеч после ходки, рюкзак был тяжёлый 💆',
                'Lie down on the bunker bunk — a shoulder massage after the run, the backpack was heavy 💆'),
    'arctic': ('Ложись на полок после сауны — сделаю тебе массаж с пихтовым маслом, пока за окном пурга 💆',
               'Lie down on the sauna bench — a fir-oil massage while the blizzard howls outside 💆'),
    'heatwave': ('Ложись под вентилятор — сделаю тебе массаж с кубиками льда и кокосовым маслом 💆',
                 'Lie down under the fan — a massage with ice cubes and coconut oil 💆'),
}
HOT_START: dict[str, str] = {
    'stalker': 'a cold night at the Cordon: one sleeping bag by the fire, she unzips it and pulls him in',
    'arctic': 'the generator fails on the first night; one heater and one sleeping bag for two, and she zips him inside with her',
    'heatwave': 'the heat behind the shutters is unbearable; one cold shower and one bottle of icy water for two, '
                'and she runs an ice cube down his neck',
}

# ───────────────────────── V3.116.26: the seven approved worlds ─────────────────────────
# «Остров», «Помпеи → Рим», «Невидимка», «Ошиблась номером», «Шкаф», «Жребий», «Ночь без правил» live in
# extra_worlds2 (pure data + clock helpers); merged here so every importer of this module sees ten worlds.
from services import extra_worlds2 as _x2   # noqa: E402
from services import extra_worlds3 as _x3   # noqa: E402  V3.116.42: 🦴 «Гоблины», ☣️ «Вирус желания» (admin only)
from services import extra_worlds4 as _x4   # noqa: E402  V3.116.44: 💍 «Mode: Life» (admin only)
from services import extra_worlds5 as _x5   # noqa: E402  V3.116.79: 🎩 «Викторианская эпоха», 🛶 «Викинги»

for _m in (_x2, _x3, _x4, _x5):
    for _d, _src in ((WORLDS, _m.WORLDS), (CHAPTERS, _m.CHAPTERS), (HAIRSTYLES, _m.HAIRSTYLES),
                     (WARDROBE, _m.WARDROBE), (CHAPTER_WARDROBE, _m.CHAPTER_WARDROBE), (OUTFIT_TIERS, _m.OUTFIT_TIERS),
                     (SCENES, _m.SCENES), (PLACES, _m.PLACES), (MASSAGE, _m.MASSAGE), (HOT_START, _m.HOT_START)):
        _d.update(_src)
V24_IDS = NEW_IDS                       # ☢️ 🧊 🔥 (V3.116.24)
NEW_IDS = _x2.NEW_IDS                   # the «NEW» badge moves to the seven new worlds
NO_CIVILIZATION = (NO_CIVILIZATION + _x2.NO_CIVILIZATION + _x3.NO_CIVILIZATION + _x4.NO_CIVILIZATION
                   + _x5.NO_CIVILIZATION)
MODERN_OUTFIT = MODERN_OUTFIT + _x2.MODERN_OUTFIT + _x3.MODERN_OUTFIT + _x4.MODERN_OUTFIT + _x5.MODERN_OUTFIT
EVERYDAY = _x2.EVERYDAY + _x4.EVERYDAY  # today's city with one twist: phones, offices and flats belong here
ADMIN_ONLY = _x3.ADMIN_ONLY + _x4.ADMIN_ONLY   # V3.116.42/44: seen and started only by an admin (V3.116.51: 🦴 alone)
OPENED = ('virus', 'life')              # V3.116.51: were admin-only, now in everyone's list with the «NEW» badge
LATEST = _x5.NEW_IDS                    # V3.116.79: the newest worlds carry the «NEW» badge too
place_outfit = _x2.place_outfit


def mech_line(world_id, uid='', chapter_idx: int = 0, location_key: str = '', now=None) -> str:
    """The live rule of a world (extra_worlds2 clocks and costumes, extra_worlds3 clan law and spores)."""
    return (_x3.mech_line(world_id, uid, chapter_idx, location_key, now)
            or _x2.mech_line(world_id, uid, chapter_idx, location_key, now))

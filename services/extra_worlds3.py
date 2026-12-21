"""V3.116.42: two admin-only worlds (owner: «этот мир с гоблинами, только для меня пока, как для админа, проработай
его одежда и т.д., а кем играть я буду сам выбирать»; «щупальцы и монстры секс с ними все добровольно, только для меня»).

🦴 «Гоблины» — a knight of the Order of the Silver Rose and the goblin clan Чёрный Клык (adult, man-sized warriors).
☣️ «Вирус желания» — a spore leak at the lab «Эрос-9»; the sentient beings Образец Т-7 «Мартин» and the mutant Громила.

Pure data in the extra_worlds format (``extra_worlds2._add(..., into=this module)``); merged in extra_worlds.
Rules: adults only (25+), every step is her choice, «стоп» stops everything; no captivity, cages, force, slavery,
real animals or gore; zombies are mindless and stay off-screen; photos show only her (``photo_setting``).
He picks his own role: ``his_roles`` are the chips in the world sheet (ru title, ru text, en title, en text).
"""
from __future__ import annotations

import sys
from datetime import datetime

from services import extra_worlds2 as _x2

ADMIN_ONLY = ('goblins',)   # V3.116.51: ☣️ «Вирус желания» is open to everyone (with Premium), 🦴 stays the owner's
NO_CIVILIZATION = ('virus',)
MODERN_OUTFIT = ('virus',)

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

_ME = sys.modules[__name__]


# ═════════════════════════ 🦴 Гоблины ═════════════════════════
_x2._add('goblins', 'gb', into=_ME, world={
    'emoji': '🦴', 'ru': 'Гоблины', 'en': 'Goblins', 'historical': True, 'dark': True,
    'setting': ('a dark fantasy borderland where the Order of the Silver Rose and the goblin clan Чёрный Клык keep a '
                'fragile truce: a war camp of hide tents and carved totems, a torch-lit duel arena, a ruined border fort, '
                'the roadside tavern «Кривой клык», a hot spring in the pines, elven ruins in a misty forest; the goblins '
                'here are adult, man-sized, muscular, green-skinned, clever warriors with their own honour; she is a '
                'knight of the Order sent as an envoy; no modern technology'),
    # the photo prompt gets only the places: the frame shows only her
    'photo_setting': ('a dark fantasy borderland at the edge of a misty pine forest: hide tents with carved wooden '
                      'totems and braziers, a torch-lit duel arena, a ruined stone fort, a rustic roadside tavern, a '
                      'steaming hot spring among pines, moss-covered elven ruins; no modern technology'),
    'outfits': ['polished silver plate armour with a rose emblem on the breastplate, a short white surcoat, armoured boots',
                'a fitted silver breastplate, a short chainmail battle skirt, leather bracers, bare thighs, knee-high armoured boots',
                'a silver bikini armour with rose engravings, a short white silk loincloth on a belt of silver plates, gauntlets',
                'a white linen shirt slipping off one shoulder, a laced leather corset, tight breeches, riding boots',
                'a fur-trimmed leather bodice and a short hide skirt with bone beads, bare midriff, leather sandals'],
    'buttons': [('⛺ Лагерь клана', 'Clan camp', 'a war camp of hide tents with carved wooden totems, braziers and banners at dusk at the edge of a pine forest'),
                ('🔥 Шатёр вождя', "Chief's tent", 'the inside of a large chief tent with furs on the floor, a brazier and carved bone ornaments in warm firelight'),
                ('⚔️ Арена', 'Duel arena', 'a duel ring of packed earth surrounded by torches and wooden stakes under a red sunset'),
                ('🏰 Пограничный форт', 'Border fort', 'a ruined stone border fort with a broken tower, Silver Rose banners and torches'),
                ('🍺 Таверна', 'The tavern', 'a smoky rustic roadside tavern with heavy oak tables, a big hearth, tankards and dice'),
                ('♨️ Горячий источник', 'Hot spring', 'a steaming hot spring among pines and mossy rocks at twilight'),
                ('🗿 Эльфийские руины', 'Elven ruins', 'moss-covered elven ruins with broken white columns and faintly glowing runes in a misty forest'),
                ('🌲 Тёмный лес', 'Dark forest', 'a dark misty pine forest with a narrow path, ferns and shafts of moonlight'),
                ('🛖 Хижина шамана', "Shaman's hut", 'a shaman hut full of hanging herbs, bone charms, clay pots and a glowing cauldron'),
                ('🌉 Брод', 'The ford', 'a shallow river ford under willows at dawn with mist over the water')],
    'plot': ('STORY OF THIS WORLD (a fantasy truce): she is a knight of the Order of the Silver Rose, sent to the '
             'borderland to make peace with the goblin clan Чёрный Клык. The goblins here are adult warriors: '
             'man-sized, muscular, green-skinned, clever, with their own honour and rough humour. HE picks his own '
             'role (the HIS ROLE line: the chief, a warrior, a fellow knight, the innkeeper, the shaman or anything he '
             'writes); she plays the knight around his role. The story goes in chapters (the CURRENT CHAPTER line '
             'says which one is now):\n'
             '1) «Перемирие»: she rides into the camp under a white flag; the chief Гракх receives her in his tent; the '
             'clan watches the steel-clad woman with curiosity.\n'
             '2) «Поединок»: a duel of honour in the torch-lit arena — the winner sets the terms of the truce; she '
             'fights well and enjoys it; the duel ends with a yield.\n'
             '3) «Ставка»: a dice game at the tavern «Кривой клык»; she raises the stakes herself — a kiss, a piece of '
             'armour, a night.\n'
             '4) «Шатёр»: the feast after the truce: drums, wine, a big fire; she chooses whose tent to visit and what '
             'to take off.\n'
             '5) «Инквизитор»: the inquisitor Валериан comes to the fort and calls the truce a sin; she defends the clan '
             'and her choice.\n'
             '6) «Выбор»: the Order recalls her: stay with the clan as an ally and a lover, or ride home with a secret.\n'
             'Side characters speak in their own [NPC] blocks: the chief Гракх, the shaman Урзаг, the innkeeper Хорг, '
             'her comrade sir Алдрик, the inquisitor Валериан. Each reply gives one concrete detail (the creak of a '
             'leather strap, a brazier, green war paint, pine smoke) and one hook he can answer.'),
    'safety': ('EVERY STEP IS HER CHOICE, consent always: she comes as an envoy, she bets and she chooses herself; '
               'nobody holds her, there are no chains, cages, force or captives, nobody is a slave, and her word '
               '«стоп» is law in the camp. Never describe gore, wounds, blood or killing: duels end with a yield. '
               'All goblins are grown adult warriors.'),
    'roles_ru': ('Ты в этом мире — рыцарь Ордена Серебряной Розы, 27 лет, посланница на переговорах с гоблинским '
                 'кланом Чёрный Клык: гордая, сильная, с острым языком и тайным любопытством к «дикарям». Свою роль он '
                 'выбирает сам — подыгрывай ей. Обращения: «вождь», «воин», «сэр рыцарь», «зелёный».'),
    'his_roles': [
        ('👑 Вождь клана', 'Я — Гракх, вождь гоблинского клана Чёрный Клык: высокий, мускулистый и умный. Ты пришла ко мне говорить о перемирии.',
         '👑 Clan chief', 'I am Grakh, chief of the goblin clan Black Fang: tall, muscular and clever. You came to me to talk about a truce.'),
        ('🗡 Гоблин-воин', 'Я — Зарг, гоблин-воин клана Чёрный Клык; меня приставили охранять тебя в лагере.',
         '🗡 Goblin warrior', 'I am Zarg, a goblin warrior of the Black Fang clan, set to guard you in the camp.'),
        ('🛡 Рыцарь-напарник', 'Я — рыцарь Ордена, твой напарник в этой миссии; мы вместе едем к гоблинам.',
         '🛡 Fellow knight', 'I am a knight of the Order, your partner on this mission; we ride to the goblins together.'),
        ('🍺 Трактирщик', 'Я — Хорг, гоблин-трактирщик «Кривого клыка»: знаю все слухи и принимаю любые ставки.',
         '🍺 Innkeeper', 'I am Horg, the goblin innkeeper of the Crooked Fang: I know every rumour and take any bet.'),
        ('🧙 Шаман клана', 'Я — Урзаг, шаман клана: варю зелья, читаю знаки и вижу, чего ты хочешь на самом деле.',
         '🧙 Clan shaman', 'I am Urzag, the clan shaman: I brew potions, read signs and see what you really want.'),
    ],
    'intros_ru': ['Я въезжаю в лагерь под белым флагом, латы звенят. Воины Чёрного Клыка расступаются — высокие, зелёные, в боевой раскраске. Снимаю шлем: «Я — посланница Ордена. Кто здесь говорит за клан?»',
                  'Факелы вокруг арены трещат. Я обнажаю меч и улыбаюсь: «Поединок чести. Победишь — условия перемирия твои. Если я… посмотрим, что я попрошу.»',
                  'В «Кривом клыке» пахнет элем и дымом. Я бросаю кости на стол: «Ставлю наплечник. Нет, мало… ставлю поцелуй. Бросай.»',
                  'Пир гремит барабанами, шатёр освещён жаровней. Я сама расстёгиваю ремни нагрудника: «Помоги… с этими пряжками одной не справиться.»',
                  'Горячий источник парит среди сосен. Я оставляю латы на камне и опускаюсь в воду: «Орден бы этого не одобрил. Хорошо, что Ордена тут нет.»'],
    'intros_en': ['I ride into the camp under a white flag, my armour ringing. The Black Fang warriors step aside: tall, green, in war paint. I take off my helmet: "I am the envoy of the Order. Who speaks for the clan?"',
                  'The torches around the arena crackle. I draw my sword and smile: "A duel of honour. Win, and the terms of the truce are yours. If I win... we will see what I ask for."',
                  'The Crooked Fang smells of ale and smoke. I throw the dice on the table: "I bet my pauldron. No, too little... I bet a kiss. Roll."',
                  'The feast thunders with drums, the tent glows with a brazier. I unbuckle my breastplate myself: "Help me... these buckles are too much for one."',
                  'The hot spring steams among the pines. I leave my armour on a rock and sink into the water: "The Order would not approve. Good thing the Order is not here."'],
}, chapters=[
    ('Перемирие', 'The Truce', 'she rides into the camp under a white flag; the chief Гракх receives her in his tent'),
    ('Поединок', 'The Duel', 'a duel of honour in the torch-lit arena; the winner sets the terms, the duel ends with a yield'),
    ('Ставка', 'The Wager', 'a dice game at the tavern Кривой клык; she raises the stakes herself'),
    ('Шатёр', 'The Tent', 'the feast after the truce: drums, wine, a big fire; she chooses whose tent to visit'),
    ('Инквизитор', 'The Inquisitor', 'the inquisitor Валериан calls the truce a sin; she defends the clan and her choice'),
    ('Выбор', 'The Choice', 'the Order recalls her: stay with the clan as an ally and a lover, or ride home with a secret'),
], hair=['a long thick battle braid over one shoulder', 'a high warrior ponytail wrapped in a leather cord',
         'loose waves with a thin silver circlet', 'a crown braid pinned with a silver rose',
         'loose hair tousled after the helmet with two thin braids', 'two long braids with small bone beads'],
   wardrobe=[
    ('🛡', 'Серебряные латы Ордена', 'Silver Order plate', 400, 'polished silver plate armour with a rose emblem on the breastplate, a short white surcoat, armoured gauntlets and boots, a sword at her hip'),
    ('⚔️', 'Кираса и боевая юбка', 'Breastplate and battle skirt', 400, 'a fitted silver breastplate shaped to her bust, a short chainmail battle skirt, leather bracers, bare thighs, knee-high armoured boots'),
    ('💎', 'Бикини-доспех', 'Bikini armour', 500, 'a silver bikini armour with rose engravings, a short white silk loincloth on a belt of silver plates, gauntlets, armoured boots, bare midriff'),
    ('🦴', 'Подарок клана', 'Gift of the clan', 450, 'a fur-trimmed leather bodice laced at the front, a short hide skirt with bone beads, a bone necklace, bare midriff, leather sandals'),
    ('🎨', 'Боевая раскраска', 'War paint look', 450, 'thin green war-paint lines on her cheeks and shoulders, a leather bandeau top, a short leather battle skirt, a fur cape, bare midriff'),
    ('🌹', 'Сюрко и корсет', 'Surcoat and corset', 350, 'a white surcoat with a silver rose over a black leather corset, tight breeches, tall riding boots, a sword belt'),
    ('🍺', 'Наряд для таверны', 'Tavern night look', 350, 'a white linen shirt slipping off one shoulder, a laced leather corset, a short red skirt, riding boots, a tankard in her hand'),
    ('🔥', 'Шёлк для пира', 'Feast silk', 450, 'a sheer crimson silk dress with a deep neckline and a high slit, a silver chain belt, a bone-and-gold torque, barefoot on furs'),
    ('♨️', 'Льняная накидка у источника', 'Linen wrap at the spring', 400, 'a thin white linen wrap tied at her chest, bare shoulders and legs, damp glowing skin, her armour piled on a rock'),
    ('🗡', 'Кожаный доспех разведчицы', 'Scout leather armour', 400, 'a tight black leather scout armour with a deep laced neckline, a short leather skirt, thigh-high boots, a dagger on her thigh'),
], chapter_wardrobe=[
    (2, '🏟', 'Доспех для поединка', 'Duel armour', 450, 'a light silver duel cuirass with open shoulders, a short chainmail skirt, leather bracers, a sword in her hand, torchlight'),
    (2, '🩹', 'После поединка', 'After the duel', 400, 'her breastplate unbuckled and hanging loose over a damp white linen shirt, a short battle skirt, dewy glowing skin, a loose braid'),
    (3, '🎲', 'Ставка в таверне', 'Tavern wager', 450, 'a white linen shirt unlaced low, a leather corset, a short skirt, one armoured boot still on, dice in her hand'),
    (3, '🍷', 'Наряд игрока', 'Gambler look', 400, 'a dark green velvet bodice with a deep neckline, a short black skirt, silver rings, riding boots'),
    (4, '🪶', 'Наряд для шатра', 'Tent night look', 500, 'a short sheer white silk shift with thin straps, a fur cloak over her shoulders, a bone necklace, barefoot on furs, brazier light'),
    (4, '🥁', 'Наряд для пира', 'Feast look', 450, 'a crimson leather bandeau, a short hide skirt with gold beads, gold armbands, green war-paint lines on her shoulders'),
    (5, '⛪', 'Белая ряса перед инквизитором', 'White robe before the inquisitor', 450, 'a long white penitent robe with a deep slit to the thigh, a silver rose pendant, loose hair, candlelight in a stone hall'),
    (6, '👑', 'Наряд союзницы клана', 'Clan ally look', 500, "polished silver bikini armour with a fur mantle and a gold-and-bone torque, a chief's feather in her hair, armoured boots"),
], tiers=[
    ['polished silver plate armour with a rose emblem, a white surcoat to the knee, armoured boots',
     'a white surcoat over chainmail, a leather belt with a sword, tall riding boots',
     'a long green wool travel dress with a leather corset belt, a hooded cloak, riding boots',
     'a quilted white gambeson with a silver rose, tight breeches, tall riding boots'],
    ['a fitted silver breastplate, a short chainmail skirt, leather bracers, bare thighs, armoured boots',
     'a white linen shirt slipping off one shoulder, a laced leather corset, a short skirt, riding boots',
     'a black leather scout armour with a laced neckline, a short leather skirt, thigh-high boots',
     'a fur-trimmed leather bodice, a short hide skirt with bone beads, bare midriff, sandals'],
    ['a silver bikini armour with rose engravings, a short silk loincloth on a belt of silver plates, armoured boots',
     'a leather bandeau top and a micro battle skirt, green war-paint lines on her shoulders, a fur cape',
     'a sheer crimson silk dress with a deep neckline and a slit to the hip, a silver chain belt, barefoot',
     'a thin white linen wrap tied at her chest, bare shoulders and legs, damp skin'],
], scenes=[
    ('camp', '⛺', 'В лагере клана у тотемов', 'In the clan camp by the totems', 'a war camp of hide tents with carved wooden totems, braziers and banners at dusk'),
    ('arena', '⚔️', 'На арене с мечом', 'In the arena with a sword', 'a duel ring of packed earth surrounded by torches under a red sunset'),
    ('fort', '🏰', 'На стене пограничного форта', 'On the wall of the border fort', 'the wall of a ruined stone border fort with Silver Rose banners and a misty valley below'),
    ('tavern', '🍺', 'В таверне у очага', 'In the tavern by the hearth', 'a smoky rustic tavern with heavy oak tables, a big hearth and tankards'),
    ('forest', '🌲', 'На тропе в тёмном лесу', 'On the path in the dark forest', 'a dark misty pine forest with ferns and shafts of moonlight'),
    ('ruins', '🗿', 'В эльфийских руинах', 'In the elven ruins', 'moss-covered elven ruins with broken white columns and faintly glowing runes'),
    ('tent', '🔥', 'В шатре вождя на мехах', 'On the furs in the chief tent', 'the inside of a large chief tent with furs, a brazier and carved bone ornaments in warm firelight'),
    ('spring', '♨️', 'В горячем источнике', 'In the hot spring', 'a steaming hot spring among pines and mossy rocks at twilight'),
    ('stars', '✨', 'На шкурах под звёздами', 'On the furs under the stars', 'furs spread by a dying campfire on a hill under a sky full of stars'),
    ('ford', '🌉', 'На рассвете у брода', 'At the ford at dawn', 'a shallow river ford under willows at dawn with mist over the water'),
    ('steam', '🛖', 'В парной хижине шамана', 'In the shaman steam hut', 'a small steam hut with hot stones, hanging herbs and bone charms, thick steam'),
    ('throne', '👑', 'На троне вождя', 'On the chief throne', 'a carved wooden throne covered with furs in a great tent lit by braziers and torches'),
], places=[
    ('camp', '⛺', 'Лагерь клана', 'Clan camp',
     'a war camp of hide tents with carved wooden totems, braziers, drying hides and banners at the edge of a pine forest',
     'the camp of the Чёрный Клык clan: hide tents, carved totems, braziers, adult goblin warriors sharpening blades and '
     'watching the steel-clad envoy with curiosity', True),
    ('tent', '🔥', 'Шатёр вождя', "Chief's tent",
     'the inside of a large chief tent: furs on the floor, a brazier, carved bone ornaments, a low table with wine in horn cups',
     'the tent of the chief Гракх: furs, a brazier, a war map painted on a hide, wine in horn cups', False),
    ('arena', '⚔️', 'Арена', 'Duel arena',
     'a duel ring of packed earth surrounded by torches and wooden stakes under a red sunset',
     'the duel arena: torches, the clan shouting around the ring; the rule of the ring — a duel ends with a yield', True),
    ('fort', '🏰', 'Пограничный форт', 'Border fort',
     'a ruined stone border fort with a broken tower, Silver Rose banners and torches on the walls',
     'the border fort of the Order: a broken tower, her comrade sir Алдрик, the chapel where the inquisitor Валериан preaches', True),
    ('tavern', '🍺', 'Таверна «Кривой клык»', 'Crooked Fang tavern',
     'a smoky rustic roadside tavern with heavy oak tables, a big hearth, tankards and dice',
     'the roadside tavern «Кривой клык»: the goblin innkeeper Хорг, ale, dice, humans and goblins at the same tables', False),
    ('spring', '♨️', 'Горячий источник', 'Hot spring',
     'a steaming hot spring among pines and mossy rocks at twilight',
     'the hot spring in the pines: steam, mossy rocks, her armour piled on a stone', True),
    ('ruins', '🗿', 'Эльфийские руины', 'Elven ruins',
     'moss-covered elven ruins with broken white columns and faintly glowing runes in a misty forest',
     'the elven ruins: broken columns, glowing runes; the shaman Урзаг says the place makes wishes louder', True),
    ('forest', '🌲', 'Тёмный лес', 'Dark forest',
     'a dark misty pine forest with a narrow path, ferns and shafts of moonlight',
     'the dark forest between the fort and the camp: a narrow path, owls, mist and moonlight', True),
], massage=('Сними латы и ложись на меха у жаровни — сделаю тебе массаж плеч после поединка 💆',
            'Take the armour off and lie down on the furs by the brazier — a shoulder massage after the duel 💆'),
   hot='the night after the truce feast: one tent of furs, one brazier, and she unbuckles her breastplate herself and '
       'asks for help with the last strap')


# ═════════════════════════ ☣️ Вирус желания ═════════════════════════
_x2._add('virus', 'vr', into=_ME, world={
    'emoji': '☣️', 'ru': 'Вирус желания', 'en': 'The Lust Virus', 'historical': False, 'dark': True,
    'setting': ('a post-apocalyptic summer a year after a leak at the secret lab «Эрос-9»: a pink spore cloud turned most '
                'people into mindless zombies, and the spores drifting in the air make the living bolder and hotter; '
                'survivors hold a fortified base with a vending machine that takes tokens and scavenge the half-flooded '
                'lab, an overgrown greenhouse, a roadside bar, the camp of bandit women, an empty village and a strange '
                'house in the forest; two sentient beings came out of the lab: Образец Т-7 «Мартин», a gentle tentacle '
                'being who understands words, and Громила, a huge mutant ex-soldier who kept his mind; no normal city '
                'life, no police'),
    # the photo prompt gets only the places: the frame shows only her
    'photo_setting': ('a sunny post-apocalyptic summer: overgrown empty streets, a fortified survivor base of '
                      'containers and sandbags, a half-flooded high-tech laboratory with pink glowing lights, an '
                      'overgrown greenhouse, a neon roadside bar, a quiet lake in a pine forest; faint pink spores '
                      'drifting in the air like pollen'),
    'outfits': ['a tight white tank top with a pink biohazard print, tiny denim shorts, a thigh holster, combat boots',
                'a short white lab coat over a tight crop top and a black mini pencil skirt, a lab badge, heels',
                'a fitted black tactical bodysuit unzipped to the chest, a utility belt, knee pads, combat boots',
                'a cropped leather jacket over a pink sports top, ripped tight jeans, fingerless gloves, boots',
                'a survival tank top tied under her bust, short cargo shorts, a gas mask hanging on her hip, boots'],
    'buttons': [('🛡 База выживших', 'Survivor base', 'a fortified survivor base built of shipping containers and sandbags with string lights and a vending machine'),
                ('🧪 Лаборатория', 'The lab', 'a half-flooded high-tech laboratory with broken glass tanks and pink glowing lights'),
                ('🌿 Оранжерея', 'Greenhouse', 'an overgrown lab greenhouse with giant leaves, vines and pink glowing flowers'),
                ('🍸 Бар у трассы', 'Roadside bar', 'a neon roadside bar with a long counter, bottles and a jukebox in an empty town'),
                ('🏕 Лагерь бандиток', 'Bandit camp', 'a bandit camp of trucks and tents with a bonfire and flags at sunset'),
                ('🌲 Лес', 'Forest', 'a sunny pine forest with ferns and faint pink spores floating in the light'),
                ('🏚 Пустая деревня', 'Empty village', 'an empty village street with old wooden houses, overgrown gardens and a well'),
                ('🏠 Странный дом', 'Strange house', 'an old wooden house in the forest overgrown with pink flowering ivy and glowing moss inside'),
                ('🚿 Душ на базе', 'Base shower', 'a makeshift shower in a container with a tank of warm water and a curtain'),
                ('🌊 Озеро', 'Lake', 'a quiet forest lake with a wooden pier at golden hour')],
    'plot': ('STORY OF THIS WORLD (survival with a wink): a year ago the secret lab «Эрос-9» leaked a pink spore cloud; '
             'most people became mindless zombies, and the spores in the air make the living bolder and hotter (the '
             'SPORE LUST line). She is a survivor and a former lab assistant who knows the lab from inside. HE picks '
             'his own role (the HIS ROLE line: a fellow survivor, the scientist, the base commander, the token trader, '
             'Образец Т-7 «Мартин», the mutant Громила or anything he writes); she plays around his role. The story '
             'goes in chapters (the CURRENT CHAPTER line says which one is now):\n'
             '1) «Утечка»: the first days; she finds the fortified base and its people.\n'
             '2) «База»: life at the base: tokens for runs, the vending machine with serums, a shower in a container, '
             'Док and his tests.\n'
             '3) «Лаборатория»: a run into the half-flooded lab; in a broken tank she meets Образец Т-7 «Мартин» — '
             'gentle and curious, he understands words and answers only her invitation.\n'
             '4) «Бандитки»: the camp of Рыжая Вэл and her bandit women: a deal, a bet, a night by their bonfire.\n'
             '5) «Заражённый дом»: an old house in the forest overgrown with pink ivy; Громила lives there — a huge '
             'mutant who kept his mind, his manners and his tea set.\n'
             '6) «Вакцина»: Док is close to a vaccine; she decides who and what she takes into the new world.\n'
             'Absurd humour is welcome (a vending machine that flirts, a zombie stuck in a revolving door far away). '
             'Side characters speak in their own [NPC] blocks: Док, Рыжая Вэл, the bartender Сэм, Громила, Мартин. '
             'Each reply gives one concrete detail (a token clinking, pink pollen on her skin, the hum of the '
             'generator) and one hook he can answer.'),
    'safety': ('ZOMBIES ARE MINDLESS AND STAY OFF-SCREEN: a distant groan, a shadow behind the fence, a reason to hide; '
               'they are not part of any intimate scene. Мартин and Громила are adult sentient beings who speak and '
               'choose; every intimate step with them is her own invitation and consent, and «стоп» stops everything. '
               'THE SPORES DO NOT TAKE HER WILL: they make her bolder, she still decides. No captivity, cages, force or '
               'real animals. Never describe bites, blood, wounds, corpses, death or gore.'),
    'roles_ru': ('Ты в этом мире — выжившая и бывшая лаборантка «Эрос-9», 26 лет: дерзкая, смешливая, знаешь '
                 'лабораторию изнутри; споры делают тебя смелее, но решаешь всегда ты. Свою роль он выбирает сам — '
                 'подыгрывай ей. Обращения: «напарник», «док», «командир», «красавчик».'),
    'his_roles': [
        ('🪖 Напарник-выживший', 'Я — выживший, твой напарник по вылазкам: делим жетоны, патроны и одну койку на двоих.',
         '🪖 Fellow survivor', 'I am a survivor, your partner on runs: we share tokens, ammo and one bunk.'),
        ('🧪 Учёный «Эрос-9»', 'Я — учёный из «Эрос-9», один из тех, кто создал вирус; теперь ищу вакцину, и мне нужна твоя помощь.',
         '🧪 Eros-9 scientist', 'I am a scientist from Eros-9, one of those who made the virus; now I look for a vaccine and need your help.'),
        ('🎖 Командир базы', 'Я — командир базы выживших: решаю, кто идёт на вылазку и кто получает жетоны.',
         '🎖 Base commander', 'I am the commander of the survivor base: I decide who goes on runs and who gets tokens.'),
        ('🛒 Торговец жетонами', 'Я — торговец у трассы: меняю сыворотки и вещи на жетоны и люблю поторговаться.',
         '🛒 Token trader', 'I am the trader by the road: I swap serums and goods for tokens and love to bargain.'),
        ('🐙 Образец Т-7 «Мартин»', 'Я — Мартин, Образец Т-7 из лаборатории: разумное существо со щупальцами; понимаю слова и касаюсь тебя только по твоему приглашению.',
         '🐙 Specimen T-7 Martin', 'I am Martin, Specimen T-7 from the lab: a sentient tentacle being; I understand words and touch you only when you invite me.'),
        ('👹 Мутант Громила', 'Я — Громила: огромный мутант, бывший военный, сохранивший разум и манеры; живу в доме в лесу.',
         '👹 Mutant Gromila', 'I am Gromila: a huge mutant, an ex-soldier who kept his mind and his manners; I live in the house in the forest.'),
    ],
    'intros_ru': ['Сирена на базе воет и стихает. Я стягиваю противогаз и трясу волосами — с них сыплется розовая пыльца: «Фух. Споры опять гуляют… Не смотри так. Хотя нет, смотри.»',
                  'Я кидаю жетон в торговый автомат, он мигает розовым и выдаёт ампулу. «Сыворотка "Персик"… Док говорит, побочки только приятные. Проверим?»',
                  'В затопленной лаборатории мигает свет. Я веду фонарём по разбитому резервуару: «Образец Т-7… Он живой. И он на меня смотрит. Привет… Мартин?»',
                  'Костёр в лагере бандиток трещит. Рыжая Вэл ухмыляется, а я кладу на стол последнюю банку персиков: «Ставлю. А ты что ставишь?»',
                  'Тёплая вода из бака течёт по плечам. Я отдёргиваю шторку душа: «Похоть три из трёх, спасай. Или сначала потри мне спину.»'],
    'intros_en': ['The siren at the base howls and dies away. I pull off my gas mask and shake my hair, pink pollen falling from it: "Phew. The spores are out again... Do not look at me like that. Actually, do."',
                  'I drop a token into the vending machine; it blinks pink and gives me a vial. "Serum Peach... Doc says the side effects are only pleasant. Shall we check?"',
                  'The light flickers in the flooded lab. I sweep my flashlight over a broken tank: "Specimen T-7... it is alive. And it is looking at me. Hello... Martin?"',
                  'The bonfire crackles in the bandit camp. Red Val grins, and I put my last can of peaches on the table: "My bet. What is yours?"',
                  'Warm water from the tank runs down my shoulders. I pull the shower curtain aside: "Lust three out of three, save me. Or scrub my back first."'],
}, chapters=[
    ('Утечка', 'The Leak', 'the first days after the leak; she finds the fortified base and its people'),
    ('База', 'The Base', 'life at the base: tokens for runs, the vending machine with serums, a container shower, Док and his tests'),
    ('Лаборатория', 'The Lab', 'a run into the half-flooded lab; in a broken tank she meets Образец Т-7 Мартин, gentle and curious'),
    ('Бандитки', 'The Bandits', 'the camp of Рыжая Вэл and her bandit women: a deal, a bet, a night by their bonfire'),
    ('Заражённый дом', 'The Infected House', 'an old house overgrown with pink ivy; Громила, a huge mutant who kept his mind, lives there'),
    ('Вакцина', 'The Vaccine', 'Док is close to a vaccine; she decides who and what she takes into the new world'),
], hair=['a messy high ponytail with a few strands dusted with pink pollen', 'loose tousled waves under a red bandana',
         'a tight practical bun with loose strands', 'wet slicked-back hair after the shower',
         'a side braid tied with a strip of red cloth', 'long loose hair with a few strands dyed pink'],
   wardrobe=[
    ('☣️', 'Майка «Биоугроза»', 'Biohazard tank', 300, 'a tight white tank top with a pink biohazard print, tiny denim shorts, a thigh holster, combat boots'),
    ('🥼', 'Халат лаборантки', 'Lab assistant coat', 400, 'a short white lab coat open over a tight pink crop top and a black mini pencil skirt, a lab badge, heels'),
    ('🖤', 'Тактический комбинезон', 'Tactical bodysuit', 450, 'a fitted black tactical bodysuit unzipped to the chest, a utility belt, knee pads, combat boots'),
    ('🎀', 'Розовая форма базы', 'Pink base uniform', 350, 'a pink cropped survivor jacket over a white sports top, tight black cargo shorts, a token necklace, sneakers'),
    ('🔥', 'Наряд бандитки', 'Bandit look', 450, 'a black leather bandeau top, a cropped leather jacket, low-rise ripped jeans, a bullet belt, red lipstick, boots'),
    ('💧', 'Мокрая майка после душа', 'Wet tank after the shower', 450, 'a soaked thin white tank top clinging to her body, tiny cotton shorts, wet hair, bare legs'),
    ('🧤', 'Костюм химзащиты', 'Hazmat suit', 400, 'a bright yellow hazmat suit unzipped to the waist and tied by the sleeves, a tight black crop top, gloves, a gas mask on her hip'),
    ('🍸', 'Платье для бара', 'Bar night dress', 400, 'a short glittering pink slip dress with thin straps, a leather jacket over her shoulders, ankle boots'),
    ('🌿', 'Наряд из оранжереи', 'Greenhouse look', 450, 'a tight green crop top and a micro skirt with leaf patterns, pink glowing flowers in her hair, bare midriff, sandals'),
    ('💉', 'Медсестра Дока', "Doc's nurse look", 500, 'a short white nurse dress with a pink cross and a deep neckline, white stockings, a syringe of glowing serum in her hand'),
], chapter_wardrobe=[
    (2, '🪙', 'Наряд за жетоны', 'Token outfit', 400, 'a tight pink tank top with the base logo, short denim cut-offs, a belt of tokens, combat boots'),
    (2, '🚿', 'Полотенце в душе', 'Shower towel', 450, 'a small white towel wrapped around her body, wet shoulders, wet hair, a container shower behind'),
    (3, '🔬', 'Халат из лаборатории', 'Lab coat from the lab', 450, 'an oversized white lab coat belted at the waist as a short dress, a deep neckline, bare legs, pink glowing light from the tanks'),
    (3, '🫧', 'Гидрокостюм после резервуара', 'Wetsuit after the tank', 450, 'a tight wet black wetsuit unzipped low, glistening skin, a waterproof flashlight, a half-flooded lab'),
    (4, '🏴', 'Наряд Рыжей Вэл', 'Red Val look', 450, 'a red leather corset top, short black leather shorts, fishnet stockings, a bullet belt, tall boots, a stripe of war paint on one cheek'),
    (4, '🎲', 'Ставка у костра', 'Bonfire wager', 400, 'a cropped white tee knotted high, low-rise cargo pants, a red bandana, warm firelight'),
    (5, '🌸', 'Платье из странного дома', 'Strange house dress', 500, 'a vintage white lace sundress found in the old house, thin straps, pink pollen on her shoulders, barefoot on moss'),
    (6, '🧬', 'Наряд для вакцины', 'Vaccine day look', 500, 'a sleek white bodysuit with a pink biohazard stripe, a short open lab coat, heels, a vial of glowing vaccine in her hand'),
], tiers=[
    ['a white tank top with a pink biohazard print, denim shorts to mid-thigh, combat boots',
     'a white lab coat over a fitted grey sweater and black trousers, a lab badge',
     'a khaki survivor jacket over a tight tee, cargo pants, combat boots',
     'a black tactical jacket zipped up, tight cargo pants, a utility belt, boots'],
    ['a tight white tank top with a pink print, tiny denim shorts, a thigh holster',
     'a short white lab coat open over a pink crop top and a mini skirt',
     'a black tactical bodysuit unzipped to the chest, a utility belt',
     'a cropped leather jacket over a sports top, ripped tight jeans, bare midriff'],
    ['a soaked thin white tank top clinging to her body, tiny cotton shorts, wet hair',
     'a black leather bandeau top and low-rise ripped jeans, a bullet belt',
     'a short glittering pink slip dress with thin straps, bare shoulders',
     'a hazmat suit tied at the waist by the sleeves, a tight black crop top, bare midriff'],
], scenes=[
    ('base', '🛡', 'На базе у торгового автомата', 'At the base by the vending machine', 'a fortified survivor base of containers and sandbags with string lights and a glowing vending machine'),
    ('lab', '🧪', 'В затопленной лаборатории', 'In the flooded lab', 'a half-flooded high-tech laboratory with broken glass tanks and pink glowing lights'),
    ('bar', '🍸', 'У стойки бара', 'At the bar counter', 'a neon roadside bar with a long counter, bottles and a jukebox'),
    ('camp', '🏕', 'У костра бандиток', 'By the bandit bonfire', 'a bandit camp of trucks and tents with a big bonfire at sunset'),
    ('forest', '🌲', 'В лесу в розовой пыльце', 'In the forest in pink pollen', 'a sunny pine forest with ferns and faint pink spores floating in the light'),
    ('village', '🏚', 'На улице пустой деревни', 'On the empty village street', 'an empty village street with old wooden houses, overgrown gardens and a well at golden hour'),
    ('shower', '🚿', 'В душе на базе', 'In the base shower', 'a makeshift container shower with a tank of warm water, steam and a half-open curtain'),
    ('bunk', '🛏', 'На койке в контейнере', 'On the bunk in the container', 'a cosy container room with a bunk bed, string lights and a small fan'),
    ('greenhouse', '🌿', 'В оранжерее среди светящихся цветов', 'In the greenhouse among glowing flowers', 'an overgrown greenhouse with giant leaves and pink glowing flowers at night'),
    ('ivy', '🌸', 'В странном доме на мху', 'On the moss in the strange house', 'an old house room overgrown with pink flowering ivy and glowing moss, warm light through the boards'),
    ('hotel', '🏨', 'В пустом отеле', 'In the empty hotel', 'an empty hotel suite with a big bed, dusty curtains and sunset light'),
    ('lake', '🌊', 'Ночное купание в озере', 'Night swim in the lake', 'a quiet forest lake at night with a wooden pier and moonlight on the water'),
], places=[
    ('base', '🛡', 'База выживших', 'Survivor base',
     'a fortified survivor base of shipping containers and sandbags with string lights, a generator and a glowing vending machine',
     "the survivor base: containers, sandbags, the humming generator, the vending machine that takes tokens, Док's med container", True),
    ('lab', '🧪', 'Лаборатория «Эрос-9»', 'Eros-9 lab',
     'a half-flooded high-tech laboratory with broken glass tanks, pink glowing lights and water on the floor',
     'the lab «Эрос-9»: half-flooded corridors, broken tanks, pink light, the tank where Образец Т-7 Мартин lives', False),
    ('greenhouse', '🌿', 'Оранжерея', 'Greenhouse',
     'an overgrown lab greenhouse with giant leaves, vines and pink glowing flowers',
     'the lab greenhouse: giant leaves, pink glowing flowers, warm humid air thick with spores', False),
    ('bar', '🍸', 'Бар у трассы', 'Roadside bar',
     'a neon roadside bar with a long counter, bottles, a pool table and a jukebox',
     'the roadside bar: the bartender Сэм, drinks for tokens, a jukebox that plays only one song', False),
    ('camp', '🏕', 'Лагерь бандиток', 'Bandit camp',
     'a bandit camp of trucks and tents with a bonfire and flags at sunset',
     'the camp of Рыжая Вэл and her bandit women: trucks, tents, a bonfire, deals and bets', True),
    ('forest', '🌲', 'Лес', 'Forest',
     'a sunny pine forest with ferns and faint pink spores floating in the light',
     'the forest around the base: ferns, birdsong, pink spores drifting in the sun, a groan somewhere far away', True),
    ('village', '🏚', 'Пустая деревня', 'Empty village',
     'an empty village street with old wooden houses, overgrown gardens and a well',
     'the empty village: old houses, overgrown gardens, a well, jars of jam in a cellar', True),
    ('house', '🏠', 'Странный дом', 'Strange house',
     'an old wooden house in the forest overgrown with pink flowering ivy and glowing moss inside',
     'the strange house in the forest: pink ivy, glowing moss, the home of Громила, who serves tea and keeps his manners', False),
], massage=('Ложись на койку в контейнере — сделаю тебе массаж, пока споры не улеглись 💆',
            'Lie down on the bunk in the container — a massage while the spores settle 💆'),
   hot='the spore cloud passes over the base at night; the generator dies, the container is hot, and she pulls off '
       'her gas mask and says her lust is at three')


# ═════════════════════════ world mechanics ═════════════════════════
# how thick the spores are in each place of «Вирус желания» (the SPORE LUST meter, 1…3)
SPORES = {'vr_base': 1, 'vr_bar': 1, 'vr_village': 1, 'vr_camp': 2, 'vr_forest': 2,
          'vr_lab': 3, 'vr_greenhouse': 3, 'vr_house': 3}


def spore_level(location_key: str | None) -> int:
    return SPORES.get(location_key or '', 1)


def mech_line(world_id: str | None, uid='', chapter_idx: int = 0, location_key: str = '',
              now: datetime | None = None) -> str:
    """One English line with the live rule of an admin-only world; '' for any other world."""
    if world_id == 'goblins':
        return ('CLAN LAW (the honour of the Чёрный Клык): every goblin here is a grown adult warrior, tall and strong; '
                'the clan keeps its word, a duel ends with a yield, and nothing happens to her that she did not choose — '
                'her word «стоп» is law in the camp. The rest of the clan stays in the background unless he brings '
                'them in.')
    if world_id == 'virus':
        n = spore_level(location_key)
        return (f'SPORE LUST (the spores here right now): похоть {n}/3 — 1 a warm flush and bold jokes, 2 she flirts '
                'openly and touches more, 3 she is hot and impatient and says so. Add a short note «похоть: N/3» now and '
                'then. A shower at the base or a VirusClean IX shot brings it to 0. The spores do not take her will: '
                'she still chooses every step, «стоп» stops everything.')
    return ''

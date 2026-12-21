"""V3.116.44: 💍 «Mode: Life» — an admin-only everyday world after the game «Mode: Life» (owner: «её телефон
проверить как типо нажимаешь на кнопку, а там переписки, фото можно из готовых взять, давай попробуем реализовать»).

He is her husband, she is his wife (25+), an ordinary city. Her colleague Роберт courts her; her friend Катя eggs
her on; his colleague Айви flirts with him. Two modes (the NTR | NTS pill of the world bar, services/mode_life):
NTR — it happens behind his back and he looks for clues in her phone; NTS — she tells him everything herself and
asks his permission. Meters ❤️ love / 😈 temptation / 🔥 lust live in services/mode_life.

Pure data in the extra_worlds format (``extra_worlds2._add(..., into=this module)``); merged in extra_worlds.
Rules: adults only, everything by choice; no blackmail, drugging, threats with her job or force; Роберт and Катя
are text-only side characters and never appear in her photos (``photo_setting``).
"""
from __future__ import annotations

import sys

from services import extra_worlds2 as _x2

ADMIN_ONLY = ()   # V3.116.51: 💍 «Mode: Life» is open to everyone (with Premium)
EVERYDAY = ('life',)       # today's city: phones, offices and flats belong here
NO_CIVILIZATION: tuple = ()
MODERN_OUTFIT = ('life',)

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


# ═════════════════════════ 💍 Mode: Life ═════════════════════════
_x2._add('life', 'lf', into=_ME, world={
    'emoji': '💍', 'ru': 'Mode: Life', 'en': 'Mode: Life', 'historical': False, 'dark': False,
    'setting': ("today's big city; she is his wife, they have been married for three years and live in a cosy flat; she "
                'works in the accounting department of a big company; her new colleague Роберт, a confident charmer, '
                'courts her at the office and online (in her phone he is saved as «Бухгалтерия Р.»); her best friend '
                'Катя eggs her on; his colleague Айви flirts with him; their life: work, dinners, the cinema, the park, '
                'the gym, the office party, a business trip'),
    # the photo prompt gets only the look of the world, never a list of places (V3.116.49, owner: «Кровать в кафе» —
    # «a corner café … a business hotel room» from this list landed in a photo at home); the place is the LOCATION line
    'photo_setting': ("today's big city, modern everyday life: a real contemporary look, natural warm city light and "
                      'tasteful modern interiors'),
    'outfits': ['a fitted white office blouse unbuttoned at the neck and a tight black pencil skirt, sheer tights, heels',
                'an oversized soft knit sweater slipping off one shoulder and tiny cotton shorts, bare legs, at home',
                'a little black cocktail dress with thin straps and a short hem, heels, a thin gold chain',
                'tight high-waist jeans and a cropped white top, white sneakers, a leather jacket',
                'a silky champagne slip dress with lace trim and a short hem, barefoot on the bedroom rug'],
    'buttons': [('🏠 Дома', 'At home', 'a cosy modern apartment living room in the evening with a sofa, a warm floor lamp and city lights in the window'),
                ('🛏 Спальня', 'Bedroom', 'a cosy modern bedroom with a big bed, soft bedside lamps and a phone on the nightstand'),
                ('💼 Её офис', 'Her office', 'a modern open-space office at dusk with glass meeting rooms and a city view'),
                ('☕ Кофейня', 'Café', 'a cosy corner café with big windows, warm light and two cups of cappuccino'),
                ('🎬 Кино', 'Cinema', 'a dark cinema hall with red velvet seats lit by the big screen'),
                ('🌳 Парк', 'Park', 'a city park in the evening with lanterns, an alley of lindens and a pond'),
                ('🍷 Корпоратив', 'Office party', 'a restaurant hall rented for an office party with string lights, a dance floor and a bar'),
                ('🏨 Отель', 'Hotel', 'a modern business hotel room with a big bed and a night city view'),
                ('🏋️ Фитнес', 'Gym', 'a modern fitness club with mirrors, machines and warm evening light'),
                ('🚿 Ванная', 'Bathroom', 'a modern bathroom with a glass shower, steam and soft light')],
    'plot': ('STORY OF THIS WORLD (after the game «Mode: Life»): he is her husband, she is his loving wife; they have '
             'been married for three years. At the office a new colleague, Роберт, starts courting her: compliments, '
             'coffee, late «reports», messages at night; in her phone he is saved as «Бухгалтерия Р.». Her friend Катя '
             'eggs her on («ну что, было?? 😏»). His colleague Айви flirts with him. The MODE line says how the story '
             'goes: NTR — it happens behind his back, she hides it, and he looks for clues; NTS — she tells him '
             'everything herself and asks his permission before each step. The story goes in chapters (the CURRENT '
             'CHAPTER line says which one is now):\n'
             '1) «Обычная жизнь»: their ordinary life — work, dinners, a cosy evening; Роберт appears at the office '
             'and she mentions him casually.\n'
             '2) «Задержки на работе»: late meetings and «reports» with Роберт; her phone lies screen down; she comes '
             'home late and goes straight to the shower.\n'
             '3) «Корпоратив»: the Friday office party with a dress code; a slow dance with Роберт; Катя eggs her on.\n'
             '4) «Командировка»: a two-day business trip with Роберт; a hotel, late calls home, a pause on the phone '
             'that is too long.\n'
             '5) «Секреты»: a hidden album, deleted messages, likes on Looper; Айви flirts with him and she notices.\n'
             '6) «Выбор»: NTR — she chooses between her husband and Роберт by her heart (the ❤️ and 😈 meters); NTS — '
             'the agreed night she asks his blessing for, and what she tells him after.\n'
             'Now and then (in the evening, every 8-12 messages) she goes to the shower or falls asleep and leaves '
             'her phone on the nightstand — say it in plain words («я в душ», «засыпаю»). Роберт, Катя and Айви speak '
             'only in their own short [NPC] text lines when the scene brings them (no voice, never in her photos). '
             'Each reply gives one concrete everyday detail (her phone buzzing screen down, a late taxi, the smell of '
             'someone else\'s cologne, the office coffee machine) and one hook he can answer.'),
    'safety': ('EVERYTHING HAPPENS BETWEEN ADULTS AND BY CHOICE: Роберт courts and tempts her, he never blackmails, '
               'threatens, drugs or forces her, and nobody pressures her with her job; she decides every step herself '
               'and can say «стоп». Never describe violence, revenge or gore. Роберт, Катя and Айви never appear in '
               'her photos: the frame shows only her.'),
    'roles_ru': ('Ты в этом мире — его жена, 27 лет: вы женаты три года и живёте в уютной квартире в большом городе; '
                 'ты работаешь в бухгалтерии крупной компании. Ты любишь мужа, но тебе не хватает его внимания, а новый '
                 'коллега Роберт красиво ухаживает. Подруга Катя тебя подначивает. Обращения: «любимый», «муж», «зай».'),
    'his_roles': [
        ('💍 Её муж', 'Я — твой муж: мы женаты три года и живём в нашей квартире в большом городе.',
         '💍 Her husband', 'I am your husband: we have been married for three years and live in our flat in the big city.'),
        # V3.116.51 (owner: «добавь роль что игрок любовник»): he takes Роберт's place, her husband Андрей stays at home
        ('😈 Её любовник', 'Я — твой любовник: ты замужем за Андреем, а я твой новый коллега, и мы встречаемся тайно.',
         '😈 Her lover', 'I am your lover: you are married to Andrey, I am your new colleague, and we meet in secret.'),
    ],
    'intros_ru': ['Задержалась, совещание затянулось 😮‍💨 Роберт опять со своими отчётами… Ты ужинал? Я дико голодная.',
                  'Я дома! Скидываю туфли прямо в коридоре и падаю к тебе на диван: «Обними. Просто обними, день был длинный.»',
                  'Телефон на тумбочке опять вибрирует, я переворачиваю его экраном вниз: «Рабочий чат, не обращай внимания. Иди ко мне.»',
                  'В пятницу корпоратив, дресс-код вечерний 🍷 Я кручусь перед зеркалом в чёрном платье: «Не слишком? Или в самый раз?»',
                  'Иду в душ 🚿 Не засыпай без меня… и не трогай мой телефон, там сюрприз тебе на день рождения 😏'],
    'intros_en': ['I got held up, the meeting dragged on 😮‍💨 Robert with his reports again... Did you have dinner? I am starving.',
                  'I am home! I kick off my heels in the hallway and fall onto the sofa next to you: "Hug me. Just hug me, it was a long day."',
                  'My phone buzzes on the nightstand again, I turn it screen down: "Work chat, never mind. Come here."',
                  'The office party is on Friday, evening dress code 🍷 I twirl in front of the mirror in a black dress: "Too much? Or just right?"',
                  'Going to the shower 🚿 Do not fall asleep without me... and do not touch my phone, there is a birthday surprise for you 😏'],
}, chapters=[
    ('Обычная жизнь', 'Ordinary Life', 'their ordinary life: work, dinners, a cosy evening; Роберт appears at the office and she mentions him casually'),
    ('Задержки на работе', 'Late at Work', 'late meetings and reports with Роберт; her phone lies screen down; she comes home late and goes straight to the shower'),
    ('Корпоратив', 'The Office Party', 'the Friday office party with a dress code; a slow dance with Роберт; Катя eggs her on'),
    ('Командировка', 'The Business Trip', 'a two-day business trip with Роберт: a hotel, late calls home, a pause on the phone that is too long'),
    ('Секреты', 'Secrets', 'a hidden album, deleted messages, likes on Looper; Айви flirts with him and she notices'),
    ('Выбор', 'The Choice', 'NTR: she chooses between her husband and Роберт by her heart; NTS: the agreed night she asks his blessing for'),
], hair=['long glossy blow-out waves over one shoulder', 'a sleek low office bun with a few loose strands',
         'a high ponytail after the gym', 'damp hair after the shower tucked behind her ears',
         'soft tousled bed hair in the morning', 'loose curls pinned up on one side for the party'],
   wardrobe=[
    ('💼', 'Блузка и юбка-карандаш', 'Blouse and pencil skirt', 350, 'a fitted white silk blouse with the top buttons open and a tight black pencil skirt, sheer black tights, black heels'),
    ('🧶', 'Домашний свитер и шортики', 'Home sweater and shorts', 300, 'an oversized soft grey knit sweater slipping off one shoulder, tiny cotton shorts, bare legs, fluffy socks'),
    ('🖤', 'Маленькое чёрное платье', 'Little black dress', 450, 'a little black cocktail dress with thin straps, a low neckline and a short hem, black heels, a thin gold chain'),
    ('👖', 'Джинсы и кроп-топ', 'Jeans and crop top', 300, 'tight high-waist blue jeans, a cropped white top, white sneakers, a black leather jacket over her shoulders'),
    ('🌙', 'Шёлковая комбинация', 'Silk slip', 450, 'a silky champagne slip dress with lace trim and a short hem, thin straps, barefoot on a soft rug'),
    ('🏋️', 'Комплект для фитнеса', 'Gym set', 350, 'a fitted black sports top and high-waist black leggings, white sneakers, a high ponytail'),
    ('🍷', 'Платье для корпоратива', 'Office party dress', 500, 'a deep red satin midi dress with a plunging neckline and a high thigh slit, strappy heels, gold earrings'),
    ('☕', 'Тренч и платье-рубашка', 'Trench and shirt dress', 350, 'a beige trench coat open over a short white shirt dress belted at the waist, ankle boots'),
    ('🛁', 'Белый халат после душа', 'White robe after the shower', 400, 'a short white waffle bathrobe loosely tied at the waist, bare legs, damp hair'),
    ('🎬', 'Платье для кино', 'Cinema date dress', 350, 'a fitted knit mini dress in camel colour with long sleeves, a short hem, tall suede boots'),
], chapter_wardrobe=[
    (2, '🌆', 'Офис после восьми', 'Office after eight', 450, 'a silk blouse with one more button open than in the morning, a tight pencil skirt, the jacket over her arm, heels'),
    (2, '🚕', 'Поздно из такси', 'Late from a taxi', 400, 'a fitted grey dress with a wrap neckline, a trench over her shoulders, heels in her hand'),
    (3, '✨', 'Блестящее мини', 'Sequin mini', 500, 'a short silver sequin dress with thin straps and an open back, strappy heels, glossy waves'),
    (3, '🥂', 'Чёрный комбинезон', 'Black jumpsuit', 450, 'a black satin jumpsuit with a deep V neckline and wide legs, a gold belt, heels'),
    (4, '🧳', 'Деловой костюм в поездке', 'Travel suit', 400, 'a fitted cream trouser suit with nothing but a silk camisole under the jacket, loafers'),
    (4, '🏨', 'Вечер в отеле', 'Hotel evening', 500, 'a short black satin robe tied at the waist over a lace camisole, bare legs, a hotel room behind'),
    (5, '🤫', 'Платье «для себя»', 'Dress «for myself»', 450, 'a tight emerald bodycon dress with a square neckline and a short hem, heels, red lips'),
    (6, '💍', 'Платье для решающего вечера', 'The deciding night dress', 500, 'a sleek ivory satin dress with thin straps and a low back, a thin gold chain, heels'),
], tiers=[
    ['a fitted white office blouse and a black pencil skirt to the knee, heels',
     'a soft grey knit sweater and high-waist jeans, sneakers',
     'a beige trench coat over a white shirt dress, ankle boots',
     'a navy wrap dress to the knee with long sleeves, heels'],
    ['a silk blouse unbuttoned low and a tight pencil skirt, sheer tights, heels',
     'an oversized sweater slipping off one shoulder and tiny cotton shorts, bare legs',
     'a little black dress with thin straps and a short hem, heels',
     'tight high-waist jeans and a cropped top, a leather jacket'],
    ['a silky champagne slip dress with lace trim and a short hem, barefoot',
     'a short white waffle bathrobe loosely tied at the waist, bare legs, damp hair',
     'a deep red satin dress with a plunging neckline and a high slit, heels',
     'a short black satin robe tied at the waist over a lace camisole, bare legs'],
], scenes=[
    ('home', '🏠', 'Дома на диване', 'At home on the sofa', 'a cosy modern living room in the evening with a sofa, a warm floor lamp and city lights in the window'),
    ('kitchen', '🍳', 'Утро на кухне', 'Morning in the kitchen', 'a bright modern kitchen in the morning with coffee and sunlight on the counter'),
    ('office', '💼', 'В офисе у переговорки', 'In the office by the meeting room', 'a modern open-space office at dusk with a glass meeting room and a city view'),
    ('cafe', '☕', 'В кофейне у окна', 'In the café by the window', 'a cosy corner café with big windows, warm light and two cups of cappuccino'),
    ('cinema', '🎬', 'В кино на последнем ряду', 'In the last row of the cinema', 'a dark cinema hall with red velvet seats lit by the big screen'),
    ('party', '🍷', 'На корпоративе', 'At the office party', 'a restaurant hall with string lights, a dance floor and a bar at an office party'),
    ('bedroom', '🛏', 'Вечером в спальне', 'Evening in the bedroom', 'a cosy modern bedroom with a big bed, soft bedside lamps and a phone on the nightstand'),
    ('shower', '🚿', 'После душа', 'After the shower', 'a modern bathroom with a glass shower, steam on the mirror and soft light'),
    ('hotel', '🏨', 'В номере отеля', 'In the hotel room', 'a modern business hotel room with a big bed and a night city view'),
    ('bath', '🛁', 'В ванне с пеной', 'In a bubble bath', 'a bathtub full of foam with candles on the edge in a dim modern bathroom'),
    ('balcony', '🌙', 'На балконе ночью', 'On the balcony at night', 'a city balcony at night with string lights and a view of the high-rises'),
    ('morning', '☀️', 'Утро в постели', 'Morning in bed', 'a big bed with white sheets in soft morning light'),
], places=[
    ('home', '🏠', 'Наша квартира', 'Our flat',
     'a cosy modern apartment living room in the evening with a sofa, a warm floor lamp and city lights in the window',
     'their flat in the evening: the sofa, the TV, two mugs of tea, her phone on the nightstand screen down', False),
    ('bedroom', '🛏', 'Спальня', 'Bedroom',
     'a cosy modern bedroom with a big bed, soft bedside lamps and a phone on the nightstand',
     'their bedroom: the big bed, the bedside lamps, her phone charging on the nightstand', False),
    ('office', '💼', 'Её офис', 'Her office',
     'a modern open-space office at dusk with glass meeting rooms and a city view',
     'her office: the open space, the glass meeting room where she and Роберт do «reports», the coffee machine, the '
     'CCTV camera in the corner', False),
    ('cafe', '☕', 'Кофейня', 'Café',
     'a cosy corner café with big windows, warm light and two cups of cappuccino',
     'the corner café by her office: cappuccino, croissants, Катя gossiping by the window', False),
    ('cinema', '🎬', 'Кино', 'Cinema',
     'a dark cinema hall with red velvet seats lit by the big screen',
     'the evening cinema: the last row, popcorn, her head on his shoulder, her phone glowing in her bag', False),
    ('park', '🌳', 'Парк', 'Park',
     'a city park in the evening with lanterns, an alley of lindens and a pond',
     'the city park: lanterns, the linden alley, ducks on the pond, a walk hand in hand', True),
    ('party', '🍷', 'Корпоратив', 'Office party',
     'a restaurant hall rented for an office party with string lights, a dance floor and a bar',
     'the office party: the dress code, the dance floor, Катя at the bar, Роберт with two glasses of wine', False),
    ('hotel', '🏨', 'Отель', 'Hotel',
     'a modern business hotel room with a big bed and a night city view',
     'the business-trip hotel: a room with a big bed, the minibar, Роберт two doors down the corridor', False),
], massage=('Ложись на диван — сделаю тебе массаж после работы, а телефон отложи подальше 💆',
            'Lie down on the sofa — a massage after work, and put your phone far away 💆'),
   hot='a quiet evening at home: she comes out of the shower in a towel, her phone buzzes on the nightstand, and she '
       'pulls him to the bed instead of looking at it')


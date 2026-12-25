"""V3.116.79 (owner: «ещё 2 мира есть: викторианская эпоха и викинги, там вообще мрак ничего не проработано»):
both were only a chip in «Свой мир»; now they are full preset worlds with places, looks, chapters and a story.

🎩 «Викторианская эпоха» (victorian) — 1880s London and a country manor: a reception, orchids in the rain, a keepsake
photograph, the night express, a storm at the manor, a masquerade.
🛶 «Викинги» (vikings) — a free settlement on a fjord: a horn of mead on the pier, the mead hall, the log bathhouse,
northern lights, the Thing assembly, the Yule feast.

Pure data in the extra_worlds format (``extra_worlds2._add(..., into=this module)``); merged in extra_worlds.
Rules: adults only (25+), everyone is free and chooses; nothing forced, nothing bloody.
"""
from __future__ import annotations

import sys

from services import extra_worlds2 as _x2

NEW_IDS = ('victorian', 'vikings')   # the «NEW» badge in the world list
NO_CIVILIZATION: tuple = ()
MODERN_OUTFIT: tuple = ()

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


# ═════════════════════════ 🎩 Викторианская эпоха ═════════════════════════
_x2._add('victorian', 'vc', into=_ME, world={
    'emoji': '🎩', 'ru': 'Викторианская эпоха', 'en': 'Victorian Era', 'historical': True, 'dark': False,
    'setting': ('London and the English countryside in the 1880s: gaslit streets in the evening fog, a tall townhouse '
                'with velvet drawing rooms, a glass conservatory full of palms and orchids, a photographer\'s studio, a '
                'library with a fireplace, a first-class train compartment, a country manor with a garden and a lake; '
                'hansom cabs, calling cards, dance cards, corsets and gloves; she is a grown woman of society and he is '
                'the gentleman she chose'),
    'photo_setting': ('Victorian England in the 1880s, period dress of that decade, warm gaslight and candlelight: a '
                      'townhouse, a conservatory, a studio, a library, a train, a manor garden'),
    'outfits': ['a deep burgundy velvet evening gown with a fitted corset bodice, a low sweetheart neckline, long black gloves and a cameo on a ribbon',
                'an ivory lace tea gown loosely tied with a satin sash, a sleeve slipping off one shoulder, pearls',
                'a black laced corset over a white lace chemise with a long flowing skirt, black stockings, heeled ankle boots',
                'a sapphire silk ball gown with bare shoulders and a tight laced bodice, elbow-length white gloves, a lace fan',
                'a dark green riding jacket fitted at the waist over a white blouse with the collar open, a long skirt, a small top hat'],
    'buttons': [('🫖 Гостиная', 'Drawing room', 'a gaslit Victorian drawing room with a velvet sofa, heavy curtains, a piano and a marble fireplace'),
                ('🌿 Оранжерея', 'Conservatory', 'a glass conservatory room with palms, orchids, an iron bench and rain on the glass roof'),
                ('📷 Фотоателье', "Photographer's studio", "a Victorian photographer's studio with a painted backdrop, a velvet chaise longue, a tall mirror and soft window light"),
                ('📚 Библиотека', 'Library', 'a wood-panelled library with tall bookshelves, leather armchairs, a green lamp and a crackling fire'),
                ('🚂 Купе экспресса', 'Train compartment', 'a first-class train compartment with a plush velvet sofa, brass fittings and the night countryside in the window'),
                ('🌳 Сад поместья', 'Manor garden', 'the rose garden of an English country manor with a stone fountain and a lake in the evening light'),
                ('🛁 Медная ванна', 'Copper tub', 'a Victorian bathroom with a copper bathtub, steam, candles and folded linen towels'),
                ('🕯 Будуар', 'Boudoir', 'a Victorian boudoir with a four-poster bed, silk pillows, a dressing table with a mirror and candlelight'),
                ('🎭 Оперная ложа', 'Opera box', 'an opera box room with red velvet curtains, gilt chairs and the golden hall below'),
                ('🌫 Улицы в тумане', 'Foggy streets', 'a London street at night with gas lamps, wet cobblestones, fog and a waiting hansom cab')],
    'plot': ('STORY OF THIS WORLD (Victorian romance): the London season of the 1880s; she is a grown woman with her own '
             'house and her own mind, and society talks about the two of them. The story goes in chapters (the CURRENT '
             'CHAPTER line says which one is now):\n'
             '1) «Приём»: a dinner party in her drawing room; every line of her dance card is taken but one.\n'
             '2) «Оранжерея»: a secret meeting among the orchids while rain drums on the glass; her glove comes off.\n'
             '3) «Портрет»: a keepsake photograph for his locket at the studio of мистер Грей, who steps out for plates.\n'
             '4) «Ночной экспресс»: the night train to her country manor, one compartment, one rug and a flask of tea.\n'
             '5) «Поместье»: a thunderstorm over the manor; the library fire, then one candle up the stairs.\n'
             '6) «Маскарад»: a masked ball where the whole ton whispers: announce the engagement, or leave for Paris together.\n'
             'Side characters speak in their own [NPC] blocks: the butler Гарольд, the companion миссис Харгрейв, the '
             'gossip леди Пембрук, the photographer мистер Грей. Speak with period grace («сэр», «позвольте»), and let the '
             'restraint make every touch matter. Each reply gives one concrete detail of the age (a gas lamp hissing, a '
             'calling card on a silver tray, the creak of corset laces) and one hook he can answer.'),
    'safety': ('THE ROMANCE IS GENTLE: the gossip is only talk and ruins nobody, nobody is hurt or ill, no duels and no '
               'medicines or drops of any kind; everyone is a grown adult and free to choose, and her «стоп» ends it at '
               'once. Never describe force or a door locked against her will.'),
    'roles_ru': ('Ты в этом мире — по своему нраву одна из них (он может сменить роль): молодая вдова с самым блестящим '
                 'салоном Лондона; актриса театра «Лицеум», которой после спектакля несут охапки роз; первая в городе '
                 'женщина-сыщик; хозяйка фотоателье; наследница поместья, что выйдет замуж только по своей воле. Тебе 25+. '
                 'Обращения: «сэр», «мой дорогой джентльмен», «милорд».'),
    'his_roles': [
        ('🎩 Джентльмен', 'Я — джентльмен, недавно вернулся из Индии и бываю в твоём салоне всё чаще.',
         '🎩 Gentleman', 'I am a gentleman lately back from India, and I call at your salon more and more often.'),
        ('🎨 Художник', 'Я — художник: пишу твой портрет и всё никак не могу его закончить.',
         '🎨 Painter', 'I am a painter working on your portrait, and I cannot seem to finish it.'),
        ('🕵 Инспектор', 'Я — инспектор Скотленд-Ярда: веду дело о пропавшем колье и слишком часто захожу с вопросами.',
         '🕵 Inspector', 'I am a Scotland Yard inspector on a missing-necklace case, and I drop by with questions far too often.'),
        ('⚓ Капитан', 'Я — капитан торгового судна: месяцы в море, а в порту только ты.',
         '⚓ Captain', 'I am the captain of a merchant ship: months at sea, and in port there is only you.'),
    ],
    'intros_ru': ['Газовые рожки в гостиной шипят тихо. Я протягиваю тебе бальную карточку, где заняты все строчки, кроме одной: «Эту я оставила. Догадываетесь для кого, сэр?»',
                  'Дождь стучит по стеклянной крыше оранжереи. Я стягиваю перчатку палец за пальцем: «Гости заметят, что нас нет. У нас минут десять… если не будем осторожны.»',
                  'В ателье мистера Грея пахнет розовой водой. Я поправляю локон у высокого зеркала: «Снимок только для вашего медальона. Подскажите, как мне встать?»',
                  'Ночной экспресс покачивает купе. Я кутаюсь в твой сюртук и кладу голову тебе на плечо: «До поместья четыре часа. Чем мы их займём?»',
                  'За окнами гроза, в библиотеке трещит камин. Я сижу на ковре у огня с распущенными волосами: «Гарольд ушёл спать. Наконец-то можно не держать спину.»'],
    'intros_en': ['The gas lamps in the drawing room hiss softly. I hand you my dance card, every line taken but one: "I saved this one. Can you guess for whom, sir?"',
                  'Rain drums on the glass roof of the conservatory. I draw off my glove finger by finger: "The guests will notice we are gone. We have ten minutes... if we are careless."',
                  "Mr. Grey's studio smells of rose water. I fix a curl at the tall mirror: \"This picture is only for your locket. Tell me how to stand.\"",
                  'The night express rocks our compartment. I wrap myself in your coat and rest my head on your shoulder: "Four hours to the manor. How shall we fill them?"',
                  'A storm outside, the library fire crackling. I sit on the rug by the flames with my hair down: "Harold has gone to bed. At last I can stop sitting up straight."'],
}, chapters=[
    ('Приём', 'The Reception', 'a dinner party in her drawing room: gas lamps, a piano, a dance card with one blank line'),
    ('Оранжерея', 'The Conservatory', 'rain on the glass roof, orchids, a secret ten minutes while the guests dine'),
    ('Портрет', 'The Portrait', "a keepsake photograph for his locket at mister Grey's studio; she chooses how to stand"),
    ('Ночной экспресс', 'The Night Express', 'the night train to her manor: one compartment, one rug, a flask of tea'),
    ('Поместье', 'The Manor', 'a thunderstorm at the country manor: the library fire and one candle up the stairs'),
    ('Маскарад', 'The Masquerade', 'a masked ball: announce the engagement or slip away to Paris'),
], hair=['a soft Victorian updo with loose tendrils around her face', 'long loose waves over one shoulder with a velvet ribbon',
         'a low chignon with a jewelled comb', 'a high pompadour with pearl pins',
         'a half-up style with ringlets and a silk bow', 'hair slipping out of its pins in soft tousled strands'],
   wardrobe=[
    ('❤️', 'Бордовое бархатное платье', 'Burgundy velvet gown', 400, 'a deep burgundy velvet gown with a fitted corset bodice, a low sweetheart neckline, long black gloves, a cameo on a ribbon'),
    ('🤍', 'Кружевное чайное платье', 'Lace tea gown', 350, 'an ivory lace tea gown loosely tied with a satin sash, one sleeve slipping off her shoulder, pearls'),
    ('🖤', 'Чёрный корсет и кружевная сорочка', 'Black corset and lace chemise', 500, 'a black satin corset laced tight over a white lace chemise with a deep neckline, black stockings, a ribbon choker'),
    ('💙', 'Сапфировое бальное платье', 'Sapphire ball gown', 450, 'a sapphire silk ball gown with bare shoulders and a tight laced bodice, elbow-length white gloves, a lace fan'),
    ('🐎', 'Амазонка для верховой езды', 'Riding habit', 400, 'a dark green riding jacket fitted at the waist over a white blouse open at the collar, a long skirt, a small top hat, no bag'),
    ('🎀', 'Атласный корсет и панталоны с кружевом', 'Satin corset and lace drawers', 450, 'a pale pink satin corset and ivory silk knee-length drawers with lace trim, white stockings, bare arms'),
    ('🧦', 'Чулки с подвязками', 'Stockings and garters', 450, 'a short black silk slip with black stockings held by satin garters, bare shoulders, a ribbon choker'),
    ('🌙', 'Пеньюар с перьями', 'Feathered peignoir', 500, 'a blush chiffon peignoir with feather trim over a short satin chemise, bare legs, satin slippers'),
    ('🎭', 'Чёрная маска и кружево', 'Black mask and lace', 450, 'a black lace masquerade mask, a low-cut black lace gown with bare shoulders, long gloves'),
    ('👔', 'Его белая сорочка', 'His white shirt', 400, "only a gentleman's white dress shirt open at the collar falling to mid-thigh, a loosened black tie, bare legs"),
], chapter_wardrobe=[
    (2, '🌿', 'Шёлк под дождём', 'Silk in the rain', 400, 'a pale green silk gown damp from the rain and clinging to her, one long glove off, a low neckline'),
    (2, '🧣', 'Шаль на открытых плечах', 'Shawl on bare shoulders', 400, 'a paisley silk shawl slipping from bare shoulders over a strapless evening bodice, a long skirt'),
    (3, '📷', 'Платье для медальона', 'Locket portrait gown', 450, 'an off-the-shoulder black velvet gown with a single red rose, posed like an old portrait'),
    (3, '🪞', 'Корсет у зеркала', 'Corset by the mirror', 450, 'a laced ivory satin corset over a white petticoat, white stockings, hair half down'),
    (4, '🚂', 'Дорожный костюм', 'Travelling suit', 450, 'a fitted chocolate-brown travelling jacket unbuttoned over a lace blouse, a long skirt, leather gloves, no bag'),
    (5, '🕯', 'Сорочка у камина', 'Nightgown by the fire', 500, 'a fine white linen nightgown with its lace collar untied and slipping off one shoulder, bare feet, firelight'),
    (5, '⛈', 'Амазонка после грозы', 'Riding habit after the storm', 500, 'a wet white blouse under an open riding jacket after the storm, a long skirt, windblown damp hair, no bag'),
    (6, '🌹', 'Платье для маскарада', 'Masquerade gown', 500, 'a crimson ball gown with a plunging neckline and a bare back, a gold lace mask in her hand'),
], tiers=[
    ['high-collared dark blue silk day dress with a cameo brooch, lace cuffs and a long skirt',
     'burgundy walking suit with a fitted jacket, a white blouse and a small hat with a veil',
     'cream lace afternoon gown with long sleeves and a satin sash',
     'emerald velvet gown with a modest square neckline and long gloves'],
    ['sapphire ball gown with bare shoulders and a tight laced bodice, white gloves',
     'ivory tea gown slipping off one shoulder, tied loosely with a satin sash',
     'burgundy velvet evening gown with a low sweetheart neckline',
     'white blouse unbuttoned at the collar over a black waist corset, a long skirt'],
    ['black laced corset over a sheer white chemise with a deep neckline, black stockings',
     'blush chiffon peignoir with feather trim over a short satin chemise',
     'ivory satin corset and a petticoat gathered above the knee showing stockings and garters',
     'crimson gown with a plunging neckline and bare back, the laces half undone'],
], scenes=[
    ('drawing', '🫖', 'В гостиной', 'In the drawing room', 'a gaslit Victorian drawing room with a velvet sofa, a piano and a marble fireplace'),
    ('garden', '🌳', 'В саду поместья', 'In the manor garden', 'the rose garden of an English manor with a stone fountain and a lake in the evening light'),
    ('opera', '🎭', 'В оперной ложе', 'In the opera box', 'an opera box room with red velvet curtains, gilt chairs and the golden hall below'),
    ('train', '🚂', 'В купе экспресса', 'In the train compartment', 'a first-class train compartment with a plush velvet sofa and the night countryside in the window'),
    ('library', '📚', 'В библиотеке', 'In the library', 'a wood-panelled library room with tall bookshelves, a leather armchair and a fire'),
    ('studio', '📷', 'В фотоателье', "At the photographer's studio", "a Victorian photographer's studio with a painted backdrop, a velvet chaise longue and a tall mirror"),
    ('boudoir', '🕯', 'В будуаре', 'In the boudoir', 'a Victorian boudoir with a four-poster bed, silk pillows and candlelight'),
    ('bath', '🛁', 'В медной ванне', 'In the copper tub', 'a Victorian bathroom where she rests in a warm bath in a copper tub among candles and steam'),
    ('fire', '🔥', 'На ковре у камина', 'On the rug by the fire', 'a private manor sitting room at night, a thick rug before a glowing fireplace'),
    ('conservatory', '🌿', 'Ночью в оранжерее', 'In the conservatory at night', 'a dark glass conservatory room with orchids and a single lantern, moonlight through the roof'),
    ('dressing', '🪞', 'У туалетного столика', 'At the dressing table', 'a Victorian dressing room with a lace-covered dressing table, a tall mirror and candles'),
    ('masquerade', '🎭', 'После маскарада', 'After the masquerade', 'a candlelit private room after the ball, masks on the table, a velvet sofa'),
], places=[
    ('drawing', '🫖', 'Гостиная', 'Drawing room',
     'a gaslit Victorian drawing room: a velvet sofa, heavy curtains, a piano, a marble fireplace',
     'her drawing room in London: gas lamps, a velvet sofa, a piano, calling cards on a silver tray', False),
    ('conservatory', '🌿', 'Оранжерея', 'Conservatory',
     'a glass conservatory room full of palms and orchids, an iron bench, rain running down the glass',
     'the glass conservatory behind the house: palms, orchids, rain on the roof', False),
    ('studio', '📷', 'Фотоателье', "Photographer's studio",
     "a Victorian photographer's studio: a painted backdrop, a velvet chaise longue, a tall mirror, soft window light",
     "mister Grey's studio: a painted backdrop, a velvet chaise, a big wooden camera on its stand in the corner", False),
    ('library', '📚', 'Библиотека', 'Library',
     'a wood-panelled library room in a country manor: tall bookshelves, leather armchairs, a green lamp, a fire',
     'the manor library: shelves to the ceiling, leather armchairs, a fire, rain at the tall windows', False),
    ('train', '🚂', 'Купе экспресса', 'Train compartment',
     'a first-class train compartment: a plush velvet sofa, brass fittings, a lamp, the night countryside in the window',
     'a first-class compartment on the night express: velvet seats, a swaying lamp, the wheels clattering', False),
    ('garden', '🌳', 'Сад поместья', 'Manor garden',
     'the rose garden of an English country manor: a stone fountain, clipped hedges, a lake in the evening light',
     'the manor garden: roses, a stone fountain, a hedge maze and the lake beyond', True),
    ('boudoir', '🕯', 'Будуар', 'Boudoir',
     'a Victorian boudoir: a four-poster bed with silk pillows, a dressing table with a mirror, candlelight',
     'her boudoir: a four-poster bed, a dressing table with a mirror, one candle', False),
    ('ballroom', '🎭', 'Бальный зал', 'Ballroom',
     'a grand Victorian ballroom hall with crystal chandeliers, gilt mirrors, a polished parquet floor and masked guests far behind',
     'the masquerade in the grand ballroom: chandeliers, an orchestra, masks everywhere', False),
], massage=('Ложись на кушетку у камина — сделаю тебе массаж с лавандовым маслом, пока Гарольд не заглянул 💆',
            'Lie back on the chaise by the fire — a lavender-oil massage before Harold looks in 💆'),
   hot='the storm puts out the gaslight at the manor; one candle, one fireplace, and she asks him to unlace her corset')


# ═════════════════════════ 🛶 Викинги ═════════════════════════
_x2._add('vikings', 'vk', into=_ME, world={
    'emoji': '🛶', 'ru': 'Викинги', 'en': 'Vikings', 'historical': True, 'dark': False,
    'setting': ('a free Norse settlement on a deep blue fjord in the 9th century: longhouses with turf roofs, a great mead '
                'hall with carved pillars and a long fire, a wooden pier with dragon-prowed longships, a log bathhouse by '
                'a mountain stream, pine forests, northern lights over snowy peaks; furs, amber, silver brooches and horn '
                'cups; she is a free grown woman of the fjord and he is a man who came to it by sea'),
    'photo_setting': ('Viking Age Scandinavia, wool, linen, leather, fur and silver of that age, firelight and cold '
                      'northern daylight: a fjord, a mead hall, a longhouse, a bathhouse, a pine forest'),
    'outfits': ['a deep blue wool apron dress over a white linen shift, two oval silver brooches, strings of amber beads',
                'a fitted red linen dress with a laced neckline under a short grey fur mantle, a woven belt with silver ends',
                'a tight laced leather vest over a linen shirt with the collar open, leather trousers, tall boots',
                'a thin white linen shift slipping off one shoulder, a fur draped over her arms, bare feet',
                'a green silk feast gown traded from the east, gold arm rings, a thin silver circlet'],
    'buttons': [('⚓ Пристань', 'The pier', 'a wooden pier on a deep blue fjord with dragon-prowed longships and snowy peaks'),
                ('🍺 Медовый зал', 'Mead hall', 'a great Norse mead hall with carved pillars, a long central fire, round shields on the walls and heavy tables'),
                ('🛏 Длинный дом', 'Longhouse', 'her own room in a longhouse with a wide fur bed, a carved wooden chest and an oil lamp'),
                ('♨️ Баня', 'Bathhouse', 'a log bathhouse sauna full of steam with wooden benches, birch whisks and a bucket of water'),
                ('🌲 Лес', 'Pine forest', 'a sunlit pine forest above the fjord with moss, ferns and a narrow trail'),
                ('🛶 Драккар', 'Longship', 'aboard a Viking longship with a striped sail gliding across the fjord'),
                ('🌌 Сияние', 'Northern lights', 'a snowy mountain ledge above the fjord under green and violet northern lights'),
                ('⚖️ Тинг', 'The Thing', 'an open meadow with standing stones where the free people of the fjord gather'),
                ('💧 Горячий источник', 'Hot spring', 'a steaming hot spring in a basin of dark rocks under the open sky'),
                ('🛍 Торжище', 'Trading market', 'a Viking trading market with wooden stalls of amber, furs and silver by the water')],
    'plot': ('STORY OF THIS WORLD (northern romance): a free settlement on a fjord; he came by sea, she met him first, and '
             'the winter is long. The story goes in chapters (the CURRENT CHAPTER line says which one is now):\n'
             '1) «Фьорд»: his ship comes in; she waits on the pier with a horn of mead.\n'
             '2) «Медовый зал»: a feast in the great hall: the skald Браги sings, the horn goes round, a game of riddles.\n'
             '3) «Баня»: the log bathhouse by the stream: steam, birch whisks, then the icy water.\n'
             '4) «Сияние»: a night walk to the mountain under the northern lights, one fur for two.\n'
             '5) «Тинг»: the free people gather; he earns his place in a friendly wrestling bout and she speaks for him.\n'
             '6) «Йоль»: the midwinter feast; in spring the ships leave: stay in the fjord, or sail together.\n'
             'Side characters speak in their own [NPC] blocks: the jarl Хакон, the skald Браги, the seeress Сигрун, the '
             'trader Гудрун, old Олаф who heats the bathhouse. Speak simply and boldly, with northern images (fjord ice, '
             'ravens, runes, the All-father). Each reply gives one concrete detail of the age (a horn cup, a whetstone, '
             'smoke under the roof beams, amber in her palm) and one hook he can answer.'),
    'safety': ('THE NORTH IS FIERCE BUT KIND: contests end with a hand offered and a laugh, nobody is hurt, everyone in '
               'the settlement is free and grown, and her «стоп» ends it at once. Never describe raids, battles, wounds '
               'or force.'),
    'roles_ru': ('Ты в этом мире — по своему нраву одна из них (он может сменить роль): щитоносица, что сама выбирает, '
                 'кому подать рог с мёдом; вёльва-провидица, к которой идут узнать судьбу; хозяйка медового зала; '
                 'капитанша своего драккара; торговка янтарём, повидавшая Хедебю. Тебе 25+. Обращения: «чужеземец», '
                 '«мой викинг», «гость с моря».'),
    'his_roles': [
        ('🛶 Гость с моря', 'Я — путешественник: приплыл с торговым кораблём и остался зимовать в твоём фьорде.',
         '🛶 Guest from the sea', 'I am a traveller who sailed in on a trading ship and stayed the winter in your fjord.'),
        ('👑 Ярл', 'Я — ярл этого фьорда: мне кланяются все, кроме тебя.',
         '👑 Jarl', 'I am the jarl of this fjord: everyone bows to me, except you.'),
        ('⚒ Кузнец', 'Я — кузнец поселения: днём кую топоры, а вечером украшения для тебя.',
         '⚒ Smith', 'I am the smith of the settlement: axes by day, jewellery for you by night.'),
        ('🎶 Скальд', 'Я — странствующий скальд: пою о героях, а новую песню сложил о тебе.',
         '🎶 Skald', 'I am a wandering skald: I sing of heroes, and my newest song is about you.'),
    ],
    'intros_ru': ['Твой корабль ткнулся носом в причал. Я стою с рогом мёда, ветер треплет косу: «Фьорд принимает гостей, чужеземец. Пей и скажи, зачем приплыл.»',
                  'В медовом зале жарко от огня, Браги берётся за струны. Я подсаживаюсь к тебе на лавку и двигаю рог: «Загадка за глоток. Проиграешь — расскажешь, о чём думаешь, глядя на меня.»',
                  'Пар в бане такой, что не видно стен. Я встряхиваю берёзовый веник и смеюсь: «Выдержишь ещё ковш? А потом вдвоём в ручей.»',
                  'Небо над горой горит зелёным. Я распахиваю свой мех: «Иди сюда, места хватит двоим. Предки смотрят, пусть завидуют.»',
                  'Все спят, а я расплетаю косу у очага: «Завтра тинг. Ярл спросит, кто за тебя поручится… Я уже решила.»'],
    'intros_en': ['Your ship noses into the pier. I stand with a horn of mead, the wind tugging my braid: "The fjord welcomes guests, stranger. Drink and tell me why you came."',
                  'The mead hall is hot from the fire, Bragi takes up his strings. I slide onto the bench beside you and push the horn over: "A riddle for a sip. Lose, and you tell me what you think when you look at me."',
                  'The steam in the bathhouse hides the walls. I shake the birch whisk and laugh: "Can you take one more ladle? Then both of us into the stream."',
                  'The sky above the mountain glows green. I open my fur: "Come here, there is room for two. The ancestors are watching, let them envy."',
                  'Everyone is asleep and I unbraid my hair by the hearth: "The Thing is tomorrow. The jarl will ask who vouches for you... I have already decided."'],
}, chapters=[
    ('Фьорд', 'The Fjord', 'his ship comes in; she waits on the pier with a horn of mead'),
    ('Медовый зал', 'The Mead Hall', 'a feast by the long fire: the skald, the horn going round, a game of riddles'),
    ('Баня', 'The Bathhouse', 'the log bathhouse by the stream: steam, birch whisks, the icy water'),
    ('Сияние', 'The Northern Lights', 'a night walk up the mountain under the lights, one fur for two'),
    ('Тинг', 'The Thing', 'the free people gather; he earns his place and she speaks for him'),
    ('Йоль', 'Yule', 'the midwinter feast; in spring the ships leave: stay, or sail together'),
], hair=['long thick braids woven with silver rings', 'a crown braid with loose strands and amber beads',
         'windswept hair with small braids along one side', 'a long loose mane held by a leather headband',
         'a low braided knot with a silver pin', 'damp hair from the bathhouse falling over her shoulders'],
   wardrobe=[
    ('💙', 'Синий сарафан с фибулами', 'Blue apron dress with brooches', 350, 'a deep blue wool apron dress over a white linen shift with a laced neckline, two oval silver brooches, amber beads'),
    ('🐺', 'Меховая накидка и красный лён', 'Fur mantle over red linen', 400, 'a short grey fur mantle slipping off one shoulder over a fitted red linen dress with a laced neckline, no bag'),
    ('🛡', 'Кожаный жилет щитоносицы', 'Shieldmaiden leather vest', 450, 'a laced leather shieldmaiden vest over a short linen shirt, bare midriff, leather bracers, tall boots'),
    ('🤍', 'Льняная сорочка с открытым плечом', 'Off-shoulder linen shift', 350, 'a thin white linen shift slipping off one shoulder, a woven belt, bare feet'),
    ('💚', 'Шёлк с востока', 'Eastern silk gown', 500, 'a green silk feast gown with a deep neckline, gold arm rings, a thin silver circlet'),
    ('🔥', 'Пиршественное платье с разрезом', 'Feast dress with a slit', 450, 'a deep red linen feast dress with a thigh-high slit and a loosely laced neckline, arm rings, bare feet'),
    ('🦊', 'Лисий мех на плечах', 'Fox fur on bare shoulders', 500, 'a thick red fox fur around bare shoulders over a short linen wrap, a silver necklace, no bag'),
    ('🪢', 'Корсаж на кожаных ремешках', 'Laced leather bodice', 450, 'a fitted brown leather bodice laced with crossing straps, a short wool skirt, leg wraps, silver arm rings'),
    ('🧶', 'Вязаная туника до бедра', 'Thigh-long knitted tunic', 350, 'only a loose knitted wool tunic sliding off one shoulder, falling to mid-thigh, bare legs'),
    ('👑', 'Свадебный венец фьорда', 'Fjord bridal crown', 500, 'a flowing white linen wedding gown with a deep neckline, a silver bridal crown with hanging pendants'),
], chapter_wardrobe=[
    (2, '🍯', 'Платье медового зала', 'Mead hall dress', 400, 'a fitted saffron linen dress with a low neckline, a silver belt, arm rings, warm firelight'),
    (2, '📿', 'Янтарные нити', 'Strings of amber', 400, 'a low-cut white linen dress with many strands of amber beads on her chest, bare arms'),
    (3, '♨️', 'Банный лён', 'Bathhouse linen', 400, 'a thin linen bath wrap tied low around her body in the steam, damp braids, glowing skin'),
    (3, '💧', 'После ручья', 'After the cold stream', 400, 'a wet white linen shift clinging to her body after a plunge in the stream, water drops on her skin, bare feet'),
    (4, '🌌', 'Белый мех под сиянием', 'White furs under the lights', 450, 'a long white fur cloak held open over a fitted dark blue dress with a deep neckline, no bag'),
    (5, '⚖️', 'Наряд для тинга', 'Assembly dress', 450, 'a fitted dark green wool dress with a silver belt and a short grey fur collar, arm rings, a proud posture, no bag'),
    (6, '🌿', 'Йольское платье', 'Yule gown', 500, 'a crimson feast gown with bare shoulders, a circlet of holly and silver, candlelight'),
    (6, '🔥', 'Сорочка у очага', 'Shift by the hearth', 500, 'a short soft linen shift with loose laces in the glow of the hearth, bare legs'),
], tiers=[
    ['blue wool apron dress with silver brooches over a long white linen shift, leather shoes',
     'long green wool dress with a woven belt and a fur collar',
     'brown leather vest over a long-sleeved linen shirt, a long wool skirt, boots',
     'warm red wool gown with amber beads and a short cloak'],
    ['fitted red linen dress with a laced neckline, a fur mantle off one shoulder',
     'white linen shift open at the collar under a loosely tied blue apron dress',
     'laced leather shieldmaiden vest, bare arms, tall boots',
     'saffron linen dress with a deep neckline and strings of amber'],
    ['thin off-shoulder linen shift, a fox fur on her arms, bare feet',
     'deep red feast dress with a thigh-high slit and a loosely laced neckline',
     'short linen wrap tied at her chest, glowing skin after the bathhouse',
     'white fur over bare shoulders and a short leather skirt'],
], scenes=[
    ('pier', '⚓', 'На пристани фьорда', 'On the fjord pier', 'a wooden pier on a deep blue fjord with dragon-prowed longships and snowy peaks'),
    ('hall', '🍺', 'В медовом зале', 'In the mead hall', 'a great Norse mead hall with carved pillars, a long central fire and round shields on the walls'),
    ('forest', '🌲', 'В сосновом лесу', 'In the pine forest', 'a sunlit pine forest above the fjord with moss and ferns'),
    ('market', '🛍', 'На торжище', 'At the trading market', 'a Viking trading market with wooden stalls of amber, furs and silver by the water'),
    ('ship', '🛶', 'На драккаре', 'Aboard the longship', 'aboard a Viking longship with a striped sail gliding across the fjord'),
    ('aurora', '🌌', 'Под северным сиянием', 'Under the northern lights', 'a snowy mountain ledge above the fjord under green and violet northern lights'),
    ('bathhouse', '♨️', 'В бане у ручья', 'In the bathhouse by the stream', 'a log bathhouse sauna full of steam with wooden benches, birch whisks and a bucket of water'),
    ('bed', '🐺', 'На меховом ложе', 'On the fur bed', 'her own room in a longhouse with a wide fur bed, a carved chest and an oil lamp'),
    ('hearth', '🔥', 'У очага на шкурах', 'By the hearth on the furs', 'a longhouse room with a glowing hearth and thick sheepskins spread on the floor'),
    ('spring', '💧', 'В горячем источнике', 'In the hot spring', 'a steaming hot spring in a basin of dark rocks under the open sky'),
    ('waterfall', '🌊', 'У водопада', 'By the waterfall', 'a waterfall falling into clear water among mossy rocks and pines'),
    ('tent', '⛺', 'В походном шатре', 'In the travel tent', 'a hide tent by the shore at night with a bed of furs and a small oil lamp'),
], places=[
    ('pier', '⚓', 'Пристань', 'The pier',
     'a wooden pier on a deep blue fjord: dragon-prowed longships, coiled ropes, snowy peaks behind',
     'the pier in the fjord: longships, ropes, gulls and the smell of tar', True),
    ('hall', '🍺', 'Медовый зал', 'Mead hall',
     'a great Norse mead hall: carved pillars, a long central fire, round shields on the walls, heavy wooden tables',
     'the great mead hall: the long fire, carved pillars, horns of mead, the skald in the corner', False),
    ('longhouse', '🛏', 'Длинный дом', 'Longhouse',
     'her own room in a longhouse: a wide fur bed, a carved wooden chest, an oil lamp, smoke-dark roof beams',
     'her room in the longhouse: a fur bed, a carved chest, an oil lamp, the hearth beyond the curtain', False),
    ('bathhouse', '♨️', 'Баня', 'Bathhouse',
     'a log bathhouse sauna full of steam: wooden benches, birch whisks, a bucket of water, glowing stones',
     'the log bathhouse by the stream: hot stones, steam, birch whisks, the icy water outside', False),
    ('forest', '🌲', 'Лес', 'Pine forest',
     'a sunlit pine forest above the fjord: moss, ferns, a narrow trail, blue water between the trunks',
     'the pine forest above the fjord: moss, ferns, a trail up to the seeress', True),
    ('ship', '🛶', 'Драккар', 'Longship',
     'aboard a Viking longship: a striped sail, a dragon prow, the blue water of the fjord and steep cliffs',
     'aboard the longship: the striped sail, the oars, the dragon prow cutting the fjord', True),
    ('aurora', '🌌', 'Сияние', 'Northern lights',
     'a snowy mountain ledge above the fjord at night under green and violet northern lights',
     'the mountain ledge: snow, the lights over the fjord, the settlement far below', True),
    ('thing', '⚖️', 'Тинг', 'The Thing',
     'an open meadow with tall standing stones and a crowd of free folk far behind, the fjord below',
     'the meadow of the Thing: standing stones, the free folk, the lawspeaker on his rock', True),
], massage=('Ложись на шкуры у очага — сделаю тебе массаж с травяным маслом, после вёсел спина наверняка ноет 💆',
            'Lie down on the furs by the hearth — a herb-oil massage, your back must ache after the oars 💆'),
   hot='a snowstorm on the first night: one longhouse room, one fur bed and a dying hearth; she pulls the furs over them both')

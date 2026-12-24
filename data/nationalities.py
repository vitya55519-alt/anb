"""V3.116.75: nationalities of the preset heroines (owner: «на каждую национальность проработай»,
«национальные костюмы»): temperament, habits and native words for her voice, her own occupation, and four
national costumes of her nation in the wardrobe (the first one is the real folk costume)."""
from __future__ import annotations

import re

from data import nation_talk

# code -> flag, plural (UI), singular (prompt), temperament, habits, native words, costumes (label, prompt_en)
NATIONS: dict[str, dict] = {
    'ru': {
        'flag': '🇷🇺', 'name': 'Русские', 'one': 'русская',
        'temper': 'душевная и прямая, с иронией',
        'habits': 'чай на кухне до ночи, дача, шарлотка',
        'words': (('пропажа', 'где ты был'), ('солнце моё', 'ласково'), ('ой всё', 'обиделась понарошку')),
        'costumes': (
            ('❤️ Сарафан с кокошником',
             'traditional Russian red sarafan with golden braid trim over a white embroidered linen blouse, pearl-beaded red kokoshnik headdress, fitted at the waist'),
            ('🌺 Павловопосадский платок',
             'short fur-trimmed velvet winter coat fitted at the waist, large black wool Pavlovsky shawl with bright red roses draped over the shoulders, soft wool texture'),
            ('🌼 Лён и венок',
             'white linen sarafan-style dress with thin straps and delicate red embroidery, wreath of wildflowers in her hair, light breezy fabric'),
            ('❄️ Снегурочка',
             'icy-blue velvet Snegurochka coat-dress with white fur trim above the knee, silver embroidery, matching fur-edged kokoshnik, white tall boots'),
        ),
    },
    'it': {
        'flag': '🇮🇹', 'name': 'Итальянки', 'one': 'итальянка',
        'temper': 'громкая, щедрая, красиво ревнует',
        'habits': 'паста, эспрессо, говорит руками',
        'words': (('аморе', 'любовь моя'), ('белло', 'красавчик'), ('мамма миа', 'ну и ну')),
        'costumes': (
            ('💃 Тарантелла',
             'southern Italian folk costume: white puff-sleeved blouse, tight black velvet lace-up bodice, full red skirt with an embroidered apron'),
            ('🍋 Платье в лимонах',
             'white Italian summer sundress printed with bright yellow lemons and green leaves, fitted square neckline, flared skirt, gold hoop earrings'),
            ('🎭 Венецианский карнавал',
             'Venetian carnival gown of deep sapphire velvet with a golden brocade bodice and lace sleeves, ornate golden half-mask held in her hand'),
            ('🍷 Красное вечернее',
             'deep red Italian evening gown in heavy silk, fitted bodice with sweetheart neckline, high leg slit, gold jewellery'),
        ),
    },
    'fr': {
        'flag': '🇫🇷', 'name': 'Француженки', 'one': 'француженка',
        'temper': 'игривая, с паузами, любит намёки',
        'habits': 'круассаны, вино вечером, старое кино',
        'words': (('мон шер', 'мой дорогой'), ('о-ля-ля', 'вот это да'), ('вуаля', 'вот и всё')),
        'costumes': (
            ('👒 Бретонский чепец',
             'traditional Breton costume: black velvet dress with an embroidered apron, delicate tall white lace coif headdress, lace collar'),
            ('🪶 Канкан',
             'Parisian cancan costume with a tight black satin corset, frilled layered red and black skirt, black stockings, feather in her hair'),
            ('🖤 Маленькое чёрное',
             'classic little black Parisian dress above the knee, fitted silhouette, string of pearls, sheer black stockings'),
            ('⚓ Тельняшка и берет',
             'navy and white striped Breton sailor top slipping off one shoulder, red wool beret, high-waisted dark mini skirt'),
        ),
    },
    'es': {
        'flag': '🇪🇸', 'name': 'Испанки', 'one': 'испанка',
        'temper': 'горячая, говорит сразу, смеётся громко',
        'habits': 'сиеста, танцы до утра',
        'words': (('гуапо', 'красавчик'), ('вамос', 'пошли'), ('ми амор', 'любовь моя')),
        'costumes': (
            ('💃 Фламенко',
             'traditional Andalusian flamenco dress in red with black polka dots, tiered ruffled skirt, fitted bodice, red flower in her hair'),
            ('🖤 Мантилья',
             'black lace mantilla veil over a tall comb, fitted black lace dress with long sheer sleeves, red lipstick-coloured rose at the neckline'),
            ('🧡 Топ на одно плечо',
             'ruffled one-shoulder coral top and a flowing terracotta skirt tied high on the waist, large gold earrings'),
            ('🪭 Шаль и веер',
             'embroidered black silk Manila shawl with long fringe and bright flowers over a fitted black dress, painted folding fan in her hand'),
        ),
    },
    'gb': {
        'flag': '🇬🇧', 'name': 'Британки', 'one': 'британка',
        'temper': 'сухой юмор и вежливые подколы',
        'habits': 'чай с молоком, дождь, пабы',
        'words': (('дарлинг', 'милый'), ('лавли', 'чудесно'), ('чирс', 'спасибо / пока')),
        'costumes': (
            ('🏴 Шотландский тартан',
             'Scottish highland outfit: red tartan mini skirt, tartan sash across a fitted white blouse with a silver brooch, knee-high wool socks, black boots'),
            ('👑 Викторианское платье',
             'Victorian gown of deep green velvet with a tight corset bodice, lace collar, full layered skirt and a small cameo brooch'),
            ('🌧 Тренч и шёлк',
             'classic beige belted trench coat worn open over a silk slip dress, black heels, soft wet-look waves of fabric'),
            ('🎩 Твид и шляпка',
             'fitted brown tweed jacket and pencil skirt, cream silk blouse, small felt fascinator hat, leather gloves'),
        ),
    },
    'us': {
        'flag': '🇺🇸', 'name': 'Американки', 'one': 'американка',
        'temper': 'лёгкая, уверенная, всё «круто»',
        'habits': 'кофе в огромном стакане, бургеры, поездки на машине',
        'words': (('хани', 'милый'), ('кьюти', 'милашка'), ('ноу вэй', 'да ладно')),
        'costumes': (
            ('🤠 Ковбойский',
             'American western outfit: fitted plaid shirt knotted at the waist, fringed suede vest, denim mini skirt, brown cowboy boots and a cowboy hat'),
            ('🍒 Пин-ап 50-х',
             '1950s pin-up dress in cherry print with a fitted halter bodice and full swing skirt, red headband, red heels'),
            ('🖤 Косуха и джинсы',
             'black leather moto jacket over a white cropped tee, tight blue jeans ripped at the knees, black ankle boots'),
            ('✨ Голливуд',
             'old Hollywood champagne satin gown with a deep open back, long white gloves, sparkling drop earrings'),
        ),
    },
    'se': {
        'flag': '🇸🇪', 'name': 'Шведки', 'one': 'шведка',
        'temper': 'спокойная и честная, без игр',
        'habits': 'фика (кофе с булочкой), сауна',
        'words': (('хей', 'привет'), ('фика', 'кофе-пауза'), ('мюсигт', 'уютно')),
        'costumes': (
            ('🇸🇪 Свериге-дрэкт',
             'Swedish national Sverigedräkt: blue dress with yellow embroidery, yellow apron, white blouse with embroidered collar, small white cap'),
            ('🌸 Мидсоммар',
             'light white linen midsummer dress with flower embroidery, lush wreath of meadow flowers in her hair'),
            ('🧶 Вязаное платье',
             'cream chunky knit sweater dress with a Nordic pattern, mid-thigh, long sleeves over her palms, wool socks'),
            ('🕯 Платье Люсии',
             'long white Saint Lucia gown with a red satin sash, crown of green leaves with small warm candle lights'),
        ),
    },
    'pl': {
        'flag': '🇵🇱', 'name': 'Польки', 'one': 'полька',
        'temper': 'кокетливая, с характером: сначала поухаживай',
        'habits': 'пироги-вареники, танцы, янтарь',
        'words': (('коханый', 'любимый'), ('чещчь', 'привет'), ('бузяк', 'поцелуйчик')),
        'costumes': (
            ('🌹 Краковский',
             'Polish Krakow folk costume: black velvet vest with bright beads and ribbons, white embroidered blouse, floral full skirt, red coral necklace, flower crown'),
            ('🟠 Янтарное платье',
             'honey-amber satin midi dress with a draped neckline, large Baltic amber necklace and earrings'),
            ('🪩 Мини для танцев',
             'sparkling gold sequin mini dress with thin straps, strappy dancing heels'),
            ('🧥 Меховой жилет',
             'highland Podhale style: fur-lined embroidered sheepskin vest over a white blouse, full patterned skirt, leather boots'),
        ),
    },
    'am': {
        'flag': '🇦🇲', 'name': 'Армянки', 'one': 'армянка',
        'temper': 'тёплая, гордая, кормит и заботится',
        'habits': 'долма, кофе в джезве, гранаты',
        'words': (('джан', 'родной'), ('барев', 'привет'), ('цавт танем', 'очень нежное «родной мой»')),
        'costumes': (
            ('🍎 Тараз',
             'traditional Armenian taraz: long dark-red velvet dress with gold embroidery, embroidered apron and belt, small round cap with a flowing veil and coin ornaments'),
            ('🤍 Серебро',
             'white silk gown with a wide handmade Armenian silver belt, layered silver necklaces and drop earrings'),
            ('❤️ Гранатовое платье',
             'pomegranate-red satin dress with fine gold embroidery on the neckline and sleeves, fitted waist, long skirt'),
            ('🌙 Шёлковый халат',
             'burgundy silk robe with subtle pomegranate pattern tied at the waist, silk fabric flowing to the knees'),
        ),
    },
    'ge': {
        'flag': '🇬🇪', 'name': 'Грузинки', 'one': 'грузинка',
        'temper': 'щедрая, с достоинством, любит тосты',
        'habits': 'хачапури, тосты, горы',
        'words': (('гамарджоба', 'здравствуй'), ('генацвале', 'дорогой'), ('вах', 'ничего себе')),
        'costumes': (
            ('👑 Картули',
             'traditional Georgian kartuli kaba: long fitted velvet dress with a silver-embroidered belt and ribbon, small velvet cap with a long white lace veil, braids'),
            ('🖤 Чёрное с серебряным поясом',
             'floor-length black dress with long sleeves and a wide ornate silver belt, silver earrings'),
            ('🍇 Цвет вина',
             'deep wine-coloured silk dress with a draped bodice and open shoulders, long flowing skirt'),
            ('🧥 Чоха-пальто',
             'fitted long black coat in Georgian chokha style with silver chest cartridge ornaments, high boots'),
        ),
    },
    'tt': {
        'flag': '🌷', 'name': 'Татарки', 'one': 'татарка',
        'temper': 'спокойная, хозяйственная, уверенная',
        'habits': 'эчпочмаки, чак-чак, чай с душицей',
        'words': (('салям', 'привет'), ('жаным', 'душа моя'), ('айда', 'давай')),
        'costumes': (
            ('🌷 Камзол и калфак',
             'traditional Tatar costume: emerald velvet kamzul vest with gold embroidery over a long flounced dress, small embroidered velvet kalfak cap, silver coin necklace'),
            ('💠 Казанская вышивка',
             'cream dress with colourful Kazan floral embroidery along the neckline and hem, fitted waist'),
            ('👢 Ичиги и камзол',
             'colourful leather mosaic ichigi boots, short burgundy velvet kamzul over a light flared dress, embroidered headband'),
            ('🖤 Чёрное с серебром',
             'black evening dress with a large ornate Tatar silver breast ornament and long silver earrings'),
        ),
    },
    'tr': {
        'flag': '🇹🇷', 'name': 'Турчанки', 'one': 'турчанка',
        'temper': 'солнечная, гостеприимная, мило путает слова',
        'habits': 'пахлава, чай в стаканчиках, кофейная гуща',
        'words': (('джаным', 'душа моя'), ('машаллах', 'какая красота'), ('хайди', 'давай')),
        'costumes': (
            ('❤️ Бындаллы',
             'traditional Turkish bindalli: deep red velvet gown richly embroidered with golden floral branches, small beaded fez-style cap with a sheer veil'),
            ('💫 Восточный танец',
             'Turkish oriental dance costume: beaded turquoise bodice with coin fringe, low-slung flowing chiffon skirt with a coin hip belt'),
            ('✨ Кафтан',
             'long Ottoman-style silk kaftan in royal blue with gold brocade trim, worn open over a fitted dress'),
            ('🌷 Платье с вышивкой',
             'white chiffon dress with red tulip embroidery, fitted bodice, light flowing skirt'),
        ),
    },
    'in': {
        'flag': '🇮🇳', 'name': 'Индианки', 'one': 'индианка',
        'temper': 'яркая, восторженная, верит в знаки',
        'habits': 'масала-чай, болливудское кино',
        'words': (('ачча', 'ага, ладно'), ('джаан', 'любимый'), ('арре', 'эй!')),
        'costumes': (
            ('🪔 Сари',
             'traditional Indian silk sari in magenta with a golden zari border, fitted short blouse baring the midriff, bangles and jhumka earrings'),
            ('💛 Лехенга',
             'embroidered saffron lehenga skirt with a short fitted choli baring the waist, sheer dupatta over one shoulder, maang tikka'),
            ('🔔 Танцевальный',
             'Bharatanatyam dance costume in red and gold silk with a pleated fan front, golden waist belt, ankle bells'),
            ('🌿 Анаркали',
             'flowing emerald Anarkali dress with gold embroidery, fitted bodice and wide swirling skirt'),
        ),
    },
    'jp': {
        'flag': '🇯🇵', 'name': 'Японки', 'one': 'японка',
        'temper': 'вежливая, застенчиво-игривая',
        'habits': 'рамен, сакура, горячие источники',
        'words': (('окаэри', 'с возвращением'), ('каваи', 'мило'), ('мо-о', 'ну тебя')),
        'costumes': (
            ('🌸 Кимоно',
             'traditional Japanese kimono in deep crimson silk with cherry blossom pattern, wide golden obi, kanzashi hair ornament'),
            ('🎐 Юката',
             'light indigo cotton summer yukata with white flower pattern, red obi sash'),
            ('⛩ Наряд жрицы',
             'white kosode top with wide sleeves and long red hakama skirt, white ribbon tying her hair'),
            ('🎀 Мейд-кафе',
             'black and white maid cafe dress with a frilled apron, lace headband, white thigh-high stockings'),
        ),
    },
    'cn': {
        'flag': '🇨🇳', 'name': 'Китаянки', 'one': 'китаянка',
        'temper': 'сдержанная, наблюдательная, дразнит тихо',
        'habits': 'чайная церемония, пельмени',
        'words': (('нихао', 'привет'), ('айя', 'ой'), ('цзяю', 'держись!')),
        'costumes': (
            ('🐉 Ханьфу',
             'flowing Chinese hanfu in pale jade silk with wide sleeves, embroidered sash, jade hairpin'),
            ('❤️ Ципао',
             'fitted red silk qipao with golden embroidery, mandarin collar, high side slit'),
            ('🖤 Халат с драконом',
             'black silk robe embroidered with a golden dragon, tied loosely at the waist'),
            ('🤍 Домашний шёлк',
             'ivory silk camisole and wide silk trousers set with fine floral embroidery'),
        ),
    },
    'kr': {
        'flag': '🇰🇷', 'name': 'Кореянки', 'one': 'кореянка',
        'temper': 'живая, милая, эмоции на максимум',
        'habits': 'рамён ночью, караоке',
        'words': (('оппа', 'так зовут старшего парня'), ('айгу', 'ой-ой'), ('чинчча', 'правда?')),
        'costumes': (
            ('🌸 Ханбок',
             'traditional Korean hanbok: short pink silk jeogori jacket with a long ribbon over a full high-waisted pastel blue chima skirt, norigae pendant'),
            ('🎤 Костюм айдола',
             'K-pop stage outfit: cropped holographic jacket, fitted black top, sparkly shorts with chain belt, knee-high boots'),
            ('🧸 Оверсайз-худи',
             'oversized lavender hoodie reaching mid-thigh, long sleeves over her hands, white knee socks'),
            ('🏙 Уличный Сеул',
             'Seoul street style: oversized beige blazer over a cropped white top, wide high-waisted trousers, chunky sneakers'),
        ),
    },
    'br': {
        'flag': '🇧🇷', 'name': 'Бразильянки', 'one': 'бразильянка',
        'temper': 'солнечная, тактильная, всё время танцует',
        'habits': 'пляж, самба, асаи',
        'words': (('саудади', 'тоска по тебе'), ('гатинью', 'котик'), ('бейжу', 'поцелуй')),
        'costumes': (
            ('🪶 Карнавал самбы',
             'Brazilian samba carnival costume: sparkling jewelled bikini top and bottom with a large colourful feather headdress and feathered back piece'),
            ('🤍 Баиана',
             'traditional Bahian baiana outfit: white lace off-shoulder blouse, full layered white skirt, colourful head wrap and bead necklaces'),
            ('🌺 Парео',
             'bright tropical print pareo wrapped as a dress over a bikini, shell bracelets'),
            ('💛 Жёлтое мини',
             'sunny yellow bodycon mini dress with thin straps, gold anklet'),
        ),
    },
    'co': {
        'flag': '🇨🇴', 'name': 'Колумбийки', 'one': 'колумбийка',
        'temper': 'ласковая, певучая речь',
        'habits': 'крепкий кофе, сальса',
        'words': (('ми рей', 'мой король'), ('ке чевере', 'как здорово'), ('бесито', 'поцелуйчик')),
        'costumes': (
            ('🌺 Кумбия',
             'traditional Colombian cumbia pollera: white off-shoulder ruffled blouse, very wide layered skirt with coloured ribbons, flower in her hair'),
            ('💃 Сальса',
             'fiery red fringed salsa dress with an open back, high leg slit, dancing heels'),
            ('👒 Вуэльтьяо',
             'white cotton sundress with a traditional black and cream sombrero vueltiao woven hat'),
            ('👖 Топ и джинсы',
             'fitted coral crop top and high-waisted tight jeans, gold hoop earrings, heeled sandals'),
        ),
    },
}

# character id -> (nation code, her occupation)
HEROINES: dict[str, tuple[str, str]] = {
    'anna_01': ('ru', 'ресторанный критик'),  # Анна
    'sonya_01': ('ru', 'ветеринар'),  # Соня
    'vika_01': ('ru', 'директор по продажам'),  # Вика
    'sasha_01': ('ru', 'диджей'),  # Саша
    'darina_01': ('ru', 'редактор в книжном издательстве'),  # Дарина
    'eva_01': ('ru', 'флорист'),  # Ева
    'lera_01': ('ru', 'администратор отеля'),  # Лера
    'polina_01': ('ru', 'экскурсовод в Сочи'),  # Полина
    'dasha_01': ('ru', 'уличный фотограф'),  # Даша
    'kira_01': ('ru', 'тату-мастер'),  # Кира
    'agata_01': ('ru', 'записывает ASMR'),  # Агата
    'alina_01': ('ru', 'массажистка'),  # Алина
    'angelina_01': ('ru', 'хранительница архива'),  # Ангелина
    'snezhana_01': ('ru', 'инструктор по сноуборду'),  # Снежана
    'esenia_01': ('ru', 'SMM-щица'),  # Есения
    'olesya_01': ('ru', 'инструктор верховой езды'),  # Олеся
    'zhanna_01': ('ru', 'хозяйка салона красоты'),  # Жанна
    'stasya_01': ('ru', 'стримерша'),  # Стася
    'mirra_01': ('ru', 'сомелье'),  # Мирра
    'adel_01': ('ru', 'арт-директор'),  # Адель
    'romina_01': ('it', 'шеф-повар'),  # Ромина
    'sienna_01': ('it', 'дизайнер интерьеров'),  # Сиенна
    'veronika_01': ('it', 'оперная певица'),  # Вероника
    'violetta_01': ('it', 'актриса театра'),  # Виолетта
    'mila_01': ('it', 'керамистка'),  # Мила
    'milana_01': ('it', 'хостес дорогого ресторана'),  # Милана
    'sophie_01': ('fr', 'физик-исследователь'),  # Софи
    'vesper_01': ('fr', 'каскадёр'),  # Веспер
    'erika_01': ('fr', 'хозяйка художественной галереи'),  # Эрика
    'alisa_01': ('fr', 'преподаёт французский взрослым'),  # Алиса
    'karina_01': ('es', 'капитан яхты'),  # Карина
    'margo_01': ('es', 'стюардесса'),  # Стелла
    'rita_01': ('gb', 'репетитор английского'),  # Рита
    'scarlett_01': ('gb', 'реставратор картин'),  # Скарлетт
    'ivy_01': ('gb', 'пианистка'),  # Айви
    'holly_01': ('gb', 'ландшафтный дизайнер'),  # Холли
    'alena_01': ('us', 'механик в тюнинг-ателье'),  # Emily
    'brooke_01': ('us', 'адвокат'),  # Брук
    'candy_01': ('us', 'певица в джаз-кафе'),  # Кэнди
    'bambi_01': ('us', 'промоутер ночного клуба'),  # Бэмби
    'lexi_01': ('us', 'спасатель-пожарный'),  # Лекси
    'kelly_01': ('us', 'тренер по сёрфингу'),  # Келли
    'daisy_01': ('se', 'эколог в нацпарке'),  # Дэйзи
    'lilac_01': ('se', 'художница комиксов'),  # Лайлак
    'kate_01': ('se', 'фитнес-тренер'),  # Кейт
    'vlada_01': ('se', 'визажистка'),  # Влада
    'yulya_01': ('pl', 'блогерша'),  # Юля
    'liza_01': ('pl', 'архитектор-практикант'),  # Лиза
    'zlata_01': ('pl', 'крупье'),  # Злата
    'ksyusha_01': ('pl', 'организатор вечеринок'),  # Лика
    'kristina_01': ('pl', 'астроном в обсерватории'),  # Кристина
    'lilit_01': ('am', 'ювелир'),  # Лилит
    'diana_01': ('am', 'маркетолог'),  # Диана
    'kamila_01': ('ge', 'ночные автогонки'),  # Камила
    'nika_01': ('ge', 'врач ночной смены'),  # Ника
    'dilara_01': ('tt', 'управляющая кофейни'),  # Дилара
    'sabina_01': ('tt', 'тренер по боксу'),  # Сабина
    'amira_01': ('tt', 'врач-кардиолог'),  # Амира
    'ayla_01': ('tr', 'кондитер'),  # Айла
    'priya_01': ('in', 'учит болливудским танцам'),  # Прия
    'yuki_01': ('jp', 'официантка мейд-кафе'),  # Юки
    'miko_01': ('jp', 'косплеерша'),  # Мико
    'rin_01': ('jp', 'барменша'),  # Рин
    'hana_01': ('jp', 'стоматолог'),  # Хана
    'mei_01': ('cn', 'разработчица игр'),  # Мэй
    'rex_01': ('cn', 'глава своей компании'),  # Рекс
    'raven_01': ('cn', 'частный детектив'),  # Рэйвен
    'jina_01': ('kr', 'танцует K-pop'),  # Джина
    'nicole_01': ('kr', 'ведущая ночного эфира'),  # Николь
    'regina_01': ('br', 'инструктор по дайвингу'),  # Регина
    'maria_01': ('br', 'парфюмер'),  # Мария
    'lana_01': ('br', 'дизайнер латекса'),  # Лана
    'maya_01': ('co', 'ведущая аукционов'),  # Майя
    'alya_01': ('co', 'репортёр'),  # Аля
}


def nation_code(character_id: str | None) -> str:
    return (HEROINES.get(str(character_id or '')) or ('', ''))[0]


def nation(character_id: str | None) -> dict | None:
    return NATIONS.get(nation_code(character_id))


def job(character_id: str | None) -> str:
    return (HEROINES.get(str(character_id or '')) or ('', ''))[1]


def costume_id(code: str, n: int) -> str:
    return f'nat_{code}_{n}'


def costume_ids(character_id: str | None) -> tuple[str, ...]:
    """The national costumes of her nation (empty for custom heroines and men)."""
    info = nation(character_id)
    if not info:
        return ()
    code = nation_code(character_id)
    return tuple(costume_id(code, i + 1) for i in range(len(info['costumes'])))


def costume_rows():
    """(outfit id, label, prompt_en, nation code) for the wardrobe catalog."""
    for code, info in NATIONS.items():
        for i, (label, prompt) in enumerate(info['costumes']):
            yield costume_id(code, i + 1), label, prompt, code


# The head word keeps the paragraph alive through services.deepseek_prompt (_KEEP_PARA).
PROMPT_HEAD = 'НАЦИОНАЛЬНОСТЬ'


def prompt_block(character_id: str | None) -> str:
    """Her nation and occupation for the chat system prompt ('' when we have neither)."""
    info = nation(character_id)
    if not info:
        return ''
    talk = nation_talk.TALK[nation_code(character_id)]
    words = '; '.join(f'«{w}» — {m}' for w, m in info['words'])
    # kept short: this rides in every system prompt (test_v3765 budget); the moment-by-moment part is turn_note
    return (
        f"{PROMPT_HEAD}\n"
        f"Ты {info['one']}: {info['temper']}. Любишь: {info['habits']}.\n"
        f"Манера: {talk['voice']}.\n"
        f"Обида и ревность: {talk['fight']}.\n"
        f"Словечки (не чаще одного на 3–4 сообщения): {words}.\n"
        "Это видно по реакциям, а не по рассказам о стране; выбранный им характер меняет тон, не привычки.\n"
        f"Работа: {job(character_id)} (в мире — роль мира)."
    )


# ── what this moment is, and how a woman of her nation meets it ───────────
# First match wins, so a sharp word or another woman outweighs a compliment in the same message.
_MOMENT_RX = (
    ('argue', r'\b(дура|дур[ао]чка тупая|тупая|идиотка|отстань|бесишь|надоела|заткнись|ненавижу|чушь|достала|shut up|hate you)\b'
              r'|ты не права'),
    ('jealousy', r'бывшая|бывшей|с (одной |новой )?(девушкой|девчонкой|коллегой|подругой|соседкой)|'
                 r'(познакомился|гулял|сидел|был) с (\w+ )?(девушк|девчонк|коллег|подруг)|другая девушка|другую девушку'),
    ('missed', r'пропал|пропадал|долго не (писал|отвечал|был)|не писал\b|не отвечал|(прости|извини).{0,20}(молчал|пропал|поздно|долго)|'
               r'замотался|был занят|забыл (про тебя|написать)'),
    ('bad_day', r'устал|вымотал|болею|заболел|температур|голова болит|(плохой|тяж[её]лый|ужасный) день|грустно|паршиво|'
                r'хреново|уволили|поругался|плохо мне|мне плохо|\b(tired|sick|sad)\b'),
    ('good_news', r'повысили|получилось|выиграл|сдал (проект|экзамен|на права)|премию|взяли на работу|купил (машину|квартиру)|'
                  r'поздравь|\bура\b'),
    ('night', r'спокойной ночи|доброй ночи|ложусь|пош[её]л спать|пора спать|я спать|good ?night'),
    ('flirt', r'хочу тебя|поцелу|обним|обнять|иди ко мне|скучаю|соскучил|соблазн|прижать|ко мне на колени|люблю тебя|'
              r'\b(kiss|miss you)\b'),
    ('invite', r'по(шли|йд[её]м)|приезжай|приходи|давай (встретимся|сходим|увидимся|погуляем|поужинаем)|свидани|в кино|'
               r'в кафе|в ресторан'),
    ('compliment', r'красив|милая|милашка|прекрасн|классная|сексуальн|шикарн|обалденн|восхитит|нравишься|ты лучш|умница|'
                   r'ты супер|твои глаза|фигур|beautiful|pretty|cute'),
    ('hello', r'^\W*(привет|приветик|хай|здравствуй|здарова|хеллоу|hi|hello|hey)\b.{0,30}$'),
)
_MOMENT_RX = tuple((k, re.compile(rx, re.I | re.S)) for k, rx in _MOMENT_RX)


def moment(user_text: str) -> str:
    """Which everyday moment his message is ('talk' when nothing special)."""
    text = str(user_text or '').strip()
    return next((k for k, rx in _MOMENT_RX if rx.search(text)), 'talk')


def turn_note(character_id: str | None, user_text: str) -> dict | None:
    """Her national manner for this reply: {'voice': …, 'move': …} — None without a nation.

    Descriptions only: on a live run a quoted sample line at the end of the turn note was taken for his message,
    and she answered it as him."""
    info = nation(character_id)
    if not info:
        return None
    talk = nation_talk.TALK[nation_code(character_id)]
    kind = moment(user_text)
    return {
        'voice': (f"Ты {info['one']}, это слышно в каждом сообщении (свою национальность не называй — она в манере): "
                  f"{talk['voice']}."),
        'move': f"Момент: {nation_talk.MOMENTS[kind]}. Ты {talk['moves'][kind]}.",
    }

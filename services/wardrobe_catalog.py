"""V3.114.0: the «👗 Гардероб» catalogue — pure data, no DB, so the one-off
card-art script (_gen_v3114_wardrobe_art.py) can import it on the owner's PC."""
from dataclasses import dataclass

# scene groups of services/photo_service.SCENE_GROUP an item is worn in
CASUAL = frozenset({'day_casual', 'home', 'fashion', 'warm_outdoor'})
EVENING = frozenset({'evening', 'fashion'})
HOME = frozenset({'home'})
SPORT = frozenset({'gym', 'warm_outdoor'})
ADULT_SCENES = frozenset({'lingerie', 'personal', 'private_fashion', 'bedroom_intimate', 'tease', 'changing_room'})
# her indoor home scenes where room things may appear in the background
ROOM_SCENES = frozenset({'home', 'mirror', 'personal', 'lingerie', 'private_fashion', 'bedroom_intimate',
                         'tease', 'changing_room', 'morning_nude'})


@dataclass(frozen=True)
class Item:
    id: str
    kind: str        # 'wear' | 'jewel' | 'adult' | 'room'
    section: str     # 'daily' | 'out' | 'jewel' | 'adult' | 'room'
    emoji: str
    ru: str
    en: str
    price: int       # peaches (new ×100 unit)
    prompt: str      # English, for the photo prompt
    say: str         # Russian, how she calls it in the chat
    groups: frozenset = frozenset()
    tryon: str = 'mirror'  # photo scene of the try-on render
    slot: str = ''         # V3.116.0: «🏠 Дом» — the place in her room this thing takes


ITEMS: tuple[Item, ...] = (
    # ── daily ────────────────────────────────────────────────────────────
    Item('hoodie', 'wear', 'daily', '🧥', 'Его худи оверсайз', 'His oversized hoodie', 300,
         'his oversized soft grey hoodie worn as a loose dress over bare legs, sleeves pulled over her hands',
         'его худи оверсайз', CASUAL, 'home'),
    Item('pajama', 'wear', 'daily', '💗', 'Пижама с сердечками', 'Heart pajamas', 400,
         'a cute soft pink satin pajama set with a tiny heart print, short-sleeve button top and shorts',
         'пижама с сердечками', HOME, 'home'),
    Item('jeans', 'wear', 'daily', '👖', 'Джинсы и белый топ', 'Jeans and a white top', 400,
         'high-waisted light blue straight jeans and a fitted white cotton crop top, white sneakers',
         'джинсы и белый топ', CASUAL),
    Item('sweater', 'wear', 'daily', '🧶', 'Свитер крупной вязки', 'Chunky knit sweater', 500,
         'a cozy cream chunky cable-knit oversized sweater slipping off one shoulder, with fitted dark leggings',
         'свитер крупной вязки', CASUAL, 'home'),
    Item('sport', 'wear', 'daily', '🏃‍♀️', 'Спортивный комплект', 'Sports set', 500,
         'a matching dusty-rose seamless sports bra and high-waisted leggings set, white sneakers',
         'спортивный комплект', SPORT),
    Item('sundress', 'wear', 'daily', '👗', 'Лёгкое летнее платье', 'Light summer dress', 600,
         'a light flowy white summer sundress with thin straps and a small blue floral print, knee length',
         'лёгкое летнее платье', CASUAL),
    # ── going out ────────────────────────────────────────────────────────
    Item('lbd', 'wear', 'out', '🖤', 'Маленькое чёрное платье', 'Little black dress', 1200,
         'an elegant fitted little black dress, knee length, thin straps, black heels',
         'маленькое чёрное платье', EVENING),
    Item('coat', 'wear', 'out', '🧣', 'Пальто и шарф', 'Coat and scarf', 1500,
         'a long camel wool coat over a black turtleneck and jeans, a soft red scarf, ankle boots',
         'пальто и шарф', frozenset({'day_casual', 'warm_outdoor', 'fashion'}), 'outfit'),
    Item('gown', 'wear', 'out', '✨', 'Вечернее платье в пол', 'Evening gown', 2500,
         'a floor-length emerald satin evening gown with a slit to the thigh and open shoulders, delicate heels',
         'вечернее платье в пол', EVENING, 'outfit'),
    # ── V3.84.2: «Одежда» — sexy silhouette in everyday clothes, ladder 500…1000 ──
    Item('leggings', 'wear', 'wear', '👖', 'Облегающие лосины', 'Tight leggings', 500,
         'high-waisted skin-tight black leggings that hug her hips and thighs, a short fitted top',
         'облегающие лосины', CASUAL),
    Item('bandeau', 'wear', 'wear', '👚', 'Топ без лямок', 'Strapless top', 555,
         'a fitted strapless bandeau top that shows her shoulders and collarbones, high-waisted jeans',
         'топ без лямок', CASUAL),
    Item('shirtdress', 'wear', 'wear', '👗', 'Платье-рубашка с поясом на талии', 'Belted shirt dress', 610,
         'a white shirt dress cinched at the waist with a thin belt, top buttons open, showing her waist and legs',
         'платье-рубашка с поясом на талии', CASUAL),
    Item('minidress', 'wear', 'wear', '💃', 'Облегающее мини-платье', 'Bodycon mini dress', 665,
         'a tight stretchy bodycon mini dress that follows every curve of her figure, thin straps',
         'облегающее мини-платье', EVENING),
    Item('croptop', 'wear', 'wear', '🩱', 'Кроп-топ с открытыми плечами', 'Off-shoulder crop top', 720,
         'a fitted off-the-shoulder crop top showing bare shoulders and her waist, high-waisted skirt',
         'кроп-топ с открытыми плечами', CASUAL),
    Item('leather_leggings', 'wear', 'wear', '🖤', 'Кожаные легинсы по фигуре', 'Fitted leather leggings', 775,
         'glossy fitted black leather leggings that follow her figure, a tight black top, ankle boots',
         'кожаные легинсы по фигуре', EVENING),
    Item('plunge_body', 'wear', 'wear', '🤍', 'Боди с глубоким вырезом', 'Plunge bodysuit', 835,
         'a fitted long-sleeve bodysuit with a deep plunging neckline worn with high-waisted jeans',
         'боди с глубоким вырезом', EVENING),
    Item('pencil_slit', 'wear', 'wear', '👠', 'Юбка-карандаш с разрезом', 'Pencil skirt with a slit', 890,
         'a tight pencil skirt with a high slit up the thigh and a fitted satin blouse, heels',
         'юбка-карандаш с разрезом', EVENING),
    Item('turtleneck', 'wear', 'wear', '🧣', 'Водолазка в обтяжку', 'Skin-tight turtleneck', 945,
         'a skin-tight ribbed turtleneck that outlines her bust and waist, high-waisted trousers',
         'водолазка в обтяжку', CASUAL),
    Item('hotshorts', 'wear', 'wear', '🩳', 'Короткие шорты с высокой посадкой', 'High-waisted short shorts', 1000,
         'very short high-waisted denim shorts and a tied knotted top, bare legs',
         'короткие шорты с высокой посадкой', CASUAL),
    # ── jewellery (always on once owned) ─────────────────────────────────
    Item('earrings', 'jewel', 'jewel', '💎', 'Серьги', 'Earrings', 500,
         'small sparkling diamond stud earrings', 'серьги', tryon='selfie'),
    Item('pendant', 'jewel', 'jewel', '💝', 'Кулон-сердечко', 'Heart pendant', 555,
         'a thin gold necklace with a small heart pendant', 'кулон-сердечко', tryon='selfie'),
    Item('gold_bracelet', 'jewel', 'jewel', '✨', 'Тонкий золотой браслет', 'Thin gold bracelet', 610,
         'a thin gold bracelet on her wrist', 'тонкий золотой браслет', tryon='selfie'),
    Item('collar_necklace', 'jewel', 'jewel', '🔗', 'Колье на ключицы', 'Collarbone necklace', 665,
         'a delicate necklace that sits right on her collarbones', 'колье на ключицы', tryon='selfie'),
    Item('stone_ring', 'jewel', 'jewel', '💍', 'Кольцо с камнем', 'Stone ring', 720,
         'a ring with a sparkling stone on her finger', 'кольцо с камнем', tryon='selfie'),
    Item('chain_pendant', 'jewel', 'jewel', '📿', 'Цепочка с подвеской', 'Chain with a pendant', 775,
         'a fine chain with a small pendant resting at her cleavage line', 'цепочка с подвеской', tryon='selfie'),
    Item('hoops', 'jewel', 'jewel', '⭕', 'Серьги-кольца', 'Hoop earrings', 835,
         'large gold hoop earrings', 'серьги-кольца', tryon='selfie'),
    Item('anklet', 'jewel', 'jewel', '🦶', 'Браслет на щиколотку', 'Ankle bracelet', 890,
         'a thin gold ankle bracelet', 'браслет на щиколотку', tryon='selfie'),
    Item('jewel_set', 'jewel', 'jewel', '👑', 'Комплект: колье и серьги', 'Necklace and earrings set', 945,
         'a matching necklace and earrings set with small stones', 'комплект колье и серьги', tryon='selfie'),
    Item('choker', 'jewel', 'jewel', '🖤', 'Чокер с кулоном', 'Choker with a pendant', 1000,
         'a black velvet choker with a small pendant', 'чокер с кулоном', tryon='selfie'),
    # ── 18+ (Premium + confirmed 18+) ────────────────────────────────────
    Item('peignoir', 'adult', 'adult', '🥂', 'Чёрный пеньюар и кружево', 'Black peignoir and lace', 500,
         'a sheer black peignoir over black lace lingerie, loosely tied',
         'чёрный пеньюар и кружево', tryon='lingerie'),
    Item('lace', 'adult', 'adult', '🌹', 'Красное кружевное бельё', 'Red lace lingerie', 555,
         'a red lace lingerie set, delicate balconette bra and matching panties',
         'красное кружевное бельё', tryon='lingerie'),
    Item('bodysuit', 'adult', 'adult', '🤍', 'Прозрачное боди', 'Sheer bodysuit', 610,
         'a white sheer lace bodysuit with a plunging neckline',
         'прозрачное боди', tryon='lingerie'),
    Item('corset', 'adult', 'adult', '🎀', 'Корсет с подвязками', 'Corset with garters', 665,
         'a black corset with garters and sheer stockings',
         'корсет с подвязками', tryon='lingerie'),
    Item('mesh_set', 'adult', 'adult', '🕸', 'Комплект в сетку', 'Fishnet set', 720,
         'a black fishnet lingerie set with a mesh bra and panties',
         'комплект в сетку', tryon='lingerie'),
    Item('satin_robe', 'adult', 'adult', '🛏', 'Атласный халатик на запах', 'Satin wrap robe', 775,
         'a short satin wrap robe loosely tied over matching lingerie',
         'атласный халатик на запах', tryon='lingerie'),
    Item('lace_top', 'adult', 'adult', '🖤', 'Кружевной топ и шортики', 'Lace top and shorts', 835,
         'a lace bralette top and matching lace shorts',
         'кружевной топ и шортики', tryon='lingerie'),
    Item('open_back', 'adult', 'adult', '💋', 'Бельё с открытой спиной', 'Open-back lingerie', 890,
         'an open-back lingerie set with thin crossing straps',
         'бельё с открытой спиной', tryon='lingerie'),
    Item('stockings', 'adult', 'adult', '🧦', 'Чулки и пояс', 'Stockings and garter belt', 945,
         'black lace lingerie with a garter belt and sheer black stockings',
         'чулки и пояс', tryon='lingerie'),
    Item('evening_set', 'adult', 'adult', '🔥', 'Откровенный вечерний комплект', 'Revealing evening set', 1000,
         'a revealing black evening lingerie set with sheer panels, heels',
         'откровенный вечерний комплект', tryon='lingerie'),
    # ── legacy items: still valid for those who own them, no longer listed ──
    Item('robe', 'adult', 'legacy', '🥂', 'Шёлковый халатик', 'Silk robe', 1000,
         'a short black silk robe loosely tied at the waist over matching black lace lingerie',
         'шёлковый халатик', tryon='lingerie'),
    # ── V3.116.0: «🏠 Дом» — furniture by place; one active thing per place ──
    # bed
    Item('bed_soft', 'room', 'room', '🛏', 'Кровать с мягким изголовьем', 'Bed with a soft headboard', 600,
         'a wide bed with a tall soft upholstered headboard and white linen', 'кровать с мягким изголовьем',
         tryon='home', slot='bed'),
    Item('bed_round', 'room', 'room', '⭕', 'Круглая кровать', 'Round bed', 2000,
         'a big round bed with satin sheets and many pillows', 'круглая кровать', tryon='home', slot='bed'),
    Item('canopy', 'room', 'room', '🏰', 'Кровать с балдахином', 'Canopy bed', 3000,
         'a big bed with a sheer white canopy', 'кровать с балдахином', tryon='home', slot='bed'),
    # bedding
    Item('blanket', 'room', 'room', '🧶', 'Плед и подушки', 'Throw and pillows', 400,
         'a chunky knit throw blanket and soft pillows on the bed', 'плед и подушки', tryon='home', slot='textile'),
    Item('silk_sheets', 'room', 'room', '🥀', 'Шёлковое бельё', 'Silk sheets', 800,
         'deep red silk sheets on the bed', 'шёлковое постельное бельё', tryon='home', slot='textile'),
    # seat
    Item('beanbag', 'room', 'room', '🫘', 'Кресло-мешок', 'Bean bag chair', 500,
         'a big soft bean bag chair', 'кресло-мешок', tryon='home', slot='seat'),
    Item('egg_chair', 'room', 'room', '🪺', 'Кресло-кокон', 'Hanging egg chair', 1200,
         'a hanging rattan egg chair with a white cushion in the corner', 'кресло-кокон', tryon='home', slot='seat'),
    Item('sofa_velvet', 'room', 'room', '🛋', 'Бархатный диван', 'Velvet sofa', 1500,
         'a curved velvet sofa', 'бархатный диван', tryon='home', slot='seat'),
    # light
    Item('lights', 'room', 'room', '✨', 'Гирлянда над кроватью', 'Fairy lights', 300,
         'warm fairy lights strung above the bed', 'гирлянда над кроватью', tryon='home', slot='light'),
    Item('candles', 'room', 'room', '🕯', 'Свечи', 'Candles', 500,
         'many lit candles giving a warm glow', 'свечи', tryon='home', slot='light'),
    Item('starlamp', 'room', 'room', '🌌', 'Ночник «звёздное небо»', 'Starry sky lamp', 600,
         'a star projector night lamp casting soft stars on the walls', 'ночник «звёздное небо»', tryon='home', slot='light'),
    Item('neon_heart', 'room', 'room', '💗', 'Неоновое сердце', 'Neon heart', 800,
         'a pink neon heart sign glowing on the wall', 'неоновое сердце на стене', tryon='home', slot='light'),
    # wall
    Item('tapestry', 'room', 'room', '🖼', 'Гобелен на стену', 'Wall tapestry', 500,
         'a large patterned tapestry on the wall', 'гобелен на стене', tryon='home', slot='wall'),
    Item('mirror_gold', 'room', 'room', '🪞', 'Зеркало в золотой раме', 'Gold-framed mirror', 900,
         'a tall mirror in an ornate gold frame', 'зеркало в золотой раме', tryon='home', slot='wall'),
    Item('wall_photos', 'room', 'room', '📷', 'Стена с фотками', 'Photo wall', 700,
         'a wall of small framed photos and polaroids with string lights', 'стена с нашими фотками', tryon='home', slot='wall'),
    # floor
    Item('rug_fluffy', 'room', 'room', '☁️', 'Пушистый ковёр', 'Fluffy rug', 400,
         'a big white fluffy rug on the floor', 'пушистый ковёр', tryon='home', slot='floor'),
    Item('rug_persian', 'room', 'room', '🧿', 'Персидский ковёр', 'Persian rug', 900,
         'an ornate red and gold Persian rug on the floor', 'персидский ковёр', tryon='home', slot='floor'),
    # plants
    Item('flowers', 'room', 'room', '💐', 'Цветы в вазе', 'Flowers in a vase', 300,
         'a vase of fresh pink peonies on the nightstand', 'цветы в вазе', tryon='home', slot='plants'),
    Item('monstera', 'room', 'room', '🪴', 'Монстера', 'Monstera', 500,
         'a big monstera plant in a ceramic pot', 'монстера в горшке', tryon='home', slot='plants'),
    Item('orchids', 'room', 'room', '🌸', 'Орхидеи', 'Orchids', 700,
         'white orchids on the windowsill', 'орхидеи на подоконнике', tryon='home', slot='plants'),
    # pet
    Item('kitten', 'room', 'room', '🐈', 'Котёнок', 'Kitten', 2500,
         'her small fluffy grey kitten curled up nearby', 'котёнок', tryon='home', slot='pet'),
    Item('puppy', 'room', 'room', '🐕', 'Щенок шпица', 'Pomeranian puppy', 2500,
         'her tiny fluffy cream Pomeranian puppy nearby', 'щенок шпица', tryon='home', slot='pet'),
)

_BY_ID = {i.id: i for i in ITEMS}
SECTIONS = ('wear', 'jewel', 'adult', 'room')
SECTION_TITLES = {
    'wear': ('Одежда', 'Clothes'),
    'daily': ('Домашнее и повседневное', 'Everyday'),
    'out': ('На выход', 'Going out'),
    'jewel': ('Украшения', 'Jewellery'),
    'adult': ('Для двоих · 18+', 'For two · 18+'),
    'room': ('Дом', 'Her home'),
}


# V3.116.0: «🏠 Дом» — places in her room (order = what shows first in photos)
SLOTS: tuple[tuple[str, str, str], ...] = (
    ('bed', 'Кровать', 'Bed'),
    ('light', 'Свет', 'Light'),
    ('pet', 'Питомец', 'Pet'),
    ('seat', 'Кресло или диван', 'Seat'),
    ('wall', 'Стена', 'Wall'),
    ('plants', 'Растения', 'Plants'),
    ('textile', 'Постель', 'Bedding'),
    ('floor', 'Пол', 'Floor'),
)
PHOTO_SLOTS_MAX = 5  # how many places her photos mention (prompt budget)
PETS = frozenset({'kitten', 'puppy'})


@dataclass(frozen=True)
class Style:
    id: str
    emoji: str
    ru: str
    en: str
    prompt: str
    say: str


# the first style is free; a change later costs STYLE_CHANGE_PRICE (one new render)
STYLE_CHANGE_PRICE = 500
STYLES: tuple[Style, ...] = (
    Style('modern', '🏙', 'Современная', 'Modern',
          'a modern minimalist city apartment bedroom with light grey walls, a big window with a city view and a light oak floor',
          'современная комната в городской квартире'),
    Style('scandi', '🌿', 'Скандинавская', 'Scandinavian',
          'a cozy Scandinavian bedroom with white walls, a pale wooden floor, linen textures and soft daylight from a big window',
          'светлая скандинавская комната'),
    Style('loft', '🧱', 'Лофт', 'Loft',
          'an industrial loft bedroom with a red brick wall, black metal window frames, concrete floor and high ceilings',
          'лофт с кирпичной стеной'),
    Style('arabic', '🕌', 'Арабская', 'Arabic',
          'an elegant Arabic-style bedroom with carved wooden lattice screens, arched windows, brass lanterns, warm sand-colored walls and rich jewel-tone fabrics',
          'комната в арабском стиле с резными ширмами и фонарями'),
    Style('indian', '🪷', 'Индийская', 'Indian',
          'a vibrant Indian-style bedroom with warm saffron and magenta walls, carved wooden furniture, brass details, colorful embroidered cushions and marigold accents',
          'яркая комната в индийском стиле'),
    Style('japanese', '🎋', 'Японская', 'Japanese',
          'a calm Japanese-style bedroom with tatami flooring, shoji paper sliding doors, low wooden furniture and a view of a small garden',
          'японская комната с татами и сёдзи'),
    Style('romantic', '🎀', 'Романтичная', 'Romantic',
          'a soft romantic bedroom with blush pink walls, white wood panelling, lace curtains and a crystal chandelier',
          'нежная розовая романтичная комната'),
    Style('luxury', '💎', 'Роскошная', 'Luxury',
          'a luxury penthouse bedroom with marble floor, dark walnut walls, gold accents and a floor-to-ceiling window with a night skyline',
          'роскошный пентхаус с мраморным полом'),
)
_STYLE_BY_ID = {x.id: x for x in STYLES}


def style(style_id: str) -> Style | None:
    return _STYLE_BY_ID.get(str(style_id or ''))

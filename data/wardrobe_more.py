"""V3.116.33 (owner: «выбор одежды, белья и в магазине — сделай больше, добавь шт 25 каждого, и с понятными названиями»):
25 more everyday outfits, 25 more lingerie sets and 25 more shop looks. The names say plainly what she wears.

Every ``prompt_en`` describes the clothes and fabric only — never the place — so the scene layer owns the background.
"""
from __future__ import annotations

# (id, label, prompt_en)
BASE_MORE = (
    ('base_21', '👖 Джинсы и белая футболка', 'fitted white cotton crew-neck T-shirt tucked into high-waisted straight blue jeans, white leather sneakers'),
    ('base_22', '🧥 Тренч, джинсы и ботинки', 'classic beige belted trench coat over a black fitted top, slim dark jeans, black ankle boots'),
    ('base_23', '🩳 Джинсовые шорты и топ', 'short frayed light-blue denim shorts, fitted white ribbed tank top, white sneakers, bare tanned legs'),
    ('base_24', '👗 Чёрное платье-рубашка', 'black cotton shirt dress buttoned down the front, belted at the waist, mid-thigh hem'),
    ('base_25', '🧶 Худи и велосипедки', 'oversized soft heather-grey hoodie, black fitted biker shorts, white socks and sneakers'),
    ('base_26', '🌼 Платье в цветочек мини', 'short yellow floral print mini dress with puffed sleeves and a square neckline'),
    ('base_27', '👚 Блузка с бантом и брюки', 'cream chiffon blouse with a soft pussy-bow at the neck, high-waisted wide black trousers'),
    ('base_28', '🧣 Пальто и водолазка', 'long camel wool coat open over a black fitted turtleneck and black slim trousers'),
    # V3.116.35 (owner: «этот дом убери» — the pink velour suit read as homewear): a real sporty track suit
    ('base_29', '👟 Спортивный костюм', 'sporty black athletic track suit: a fitted black zip-up track jacket with three white '
     'side stripes zipped up to the chest over a white sports top, matching full-length black track pants with white '
     'side stripes, white running sneakers'),
    ('base_30', '🖤 Чёрные кожаные брюки и топ', 'glossy black faux-leather fitted trousers and a black satin camisole top'),
    ('base_31', '💙 Голубое платье миди', 'light-blue cotton midi dress with thin straps and a fitted bodice, flowing skirt'),
    ('base_32', '🤍 Белые брюки и топ-бандо', 'high-waisted wide white linen trousers and a white ribbed bandeau top, bare shoulders'),
    ('base_33', '🧥 Джинсовка и мини-юбка', 'light-blue denim jacket over a white tee, short black A-line mini skirt'),
    ('base_34', '❤️ Красный свитер и юбка', 'soft red knit sweater tucked into a pleated beige midi skirt'),
    ('base_35', '🖤 Платье-лапша', 'black ribbed knit bodycon midi dress hugging her curves, long sleeves'),
    ('base_36', '🩷 Розовый костюм с шортами', 'pastel-pink tailored blazer and matching tailored shorts over a white top'),
    ('base_37', '🤎 Вязаный кардиган и джинсы', 'chunky caramel knit cardigan buttoned over a white top, straight blue jeans'),
    ('base_38', '💚 Зелёное платье на бретелях', 'sage-green satin slip midi dress with thin straps and a soft cowl neckline'),
    ('base_39', '🖤 Боди и джинсы', 'black long-sleeve scoop-neck bodysuit tucked into high-waisted light-blue mom jeans'),
    ('base_40', '🤍 Белое льняное платье', 'white linen button-front midi sundress with thin straps'),
    ('base_41', '🩶 Серый костюм с юбкой', 'grey tailored blazer and matching grey mini skirt over a fitted white top'),
    ('base_42', '💜 Сиреневый топ и брюки', 'lilac knit cropped cardigan-top and high-waisted lilac wide-leg trousers'),
    ('base_43', '🧡 Оранжевое платье-халтер', 'tangerine-orange halter neck midi dress with a bare back and a flowing skirt'),
    ('base_44', '🖤 Мини-платье с длинным рукавом', 'black fitted mini dress with long sleeves and a high neckline'),
    ('base_45', '🤍 Рубашка и юбка-плиссе', 'crisp white cotton shirt tucked into a silver pleated satin midi skirt'),
)

LINGERIE_MORE = (
    ('lingerie_21', '🖤 Чёрный кружевной комплект', 'black floral lace bra and matching black lace briefs'),
    ('lingerie_22', '🤍 Белый кружевной комплект', 'white floral lace bra and matching white lace briefs'),
    ('lingerie_23', '❤️ Красный кружевной комплект', 'bright red floral lace bra and matching red lace briefs'),
    ('lingerie_24', '🩷 Розовый комплект с бантиками', 'soft pink satin bra with tiny bows and matching pink satin briefs with bows'),
    ('lingerie_25', '🖤 Чёрное боди с вырезами', 'black stretch-mesh bodysuit with cut-outs at the waist and a plunging neckline'),
    ('lingerie_26', '❤️ Красное кружевное боди', 'red sheer lace bodysuit with a deep V-neck and a high-cut leg'),
    ('lingerie_27', '🤍 Белое боди с чулками', 'white lace bodysuit with attached garter straps and sheer white thigh-high stockings'),
    ('lingerie_28', '🖤 Корсет и стринги', 'black satin lace-up corset and matching black lace thong'),
    ('lingerie_29', '🍷 Бордовый корсет и чулки', 'burgundy satin corset, matching lace briefs and sheer black lace-top stockings'),
    ('lingerie_30', '🩵 Голубой сатиновый комплект', 'baby-blue satin bra and matching satin briefs with white lace trim'),
    ('lingerie_31', '💜 Фиолетовое кружево', 'deep purple lace balconette bra and matching purple lace briefs'),
    ('lingerie_32', '🖤 Сетчатый комплект', 'black sheer mesh triangle bra and matching sheer mesh briefs'),
    ('lingerie_33', '🤎 Бежевый бесшовный комплект', 'nude-beige seamless soft bra and matching seamless briefs'),
    ('lingerie_34', '🖤 Пеньюар и стринги', 'short sheer black chiffon babydoll negligee over a black lace thong'),
    ('lingerie_35', '🤍 Белая сорочка из шёлка', 'short white silk slip nightie with lace trim and thin straps'),
    ('lingerie_36', '❤️ Красная сорочка с кружевом', 'short red satin slip nightie with black lace at the neckline'),
    ('lingerie_37', '🖤 Бюстье и высокие трусики', 'black lace bustier and matching high-waisted lace briefs'),
    ('lingerie_38', '🩷 Пижама: топ и шортики', 'pink satin camisole top and matching tiny satin shorts'),
    ('lingerie_39', '🖤 Портупея и кружево', 'black lace bra and briefs with a thin black elastic harness across her chest and waist'),
    ('lingerie_40', '🤍 Белое бельё и пояс с чулками', 'white lace bra, white lace briefs, white garter belt and sheer white stockings'),
    ('lingerie_41', '🖤 Чёрные чулки в сетку', 'black lace bra, black lace briefs and black fishnet thigh-high stockings'),
    ('lingerie_42', '💚 Изумрудное кружево', 'emerald-green lace bra and matching emerald lace briefs'),
    ('lingerie_43', '🐆 Леопардовый комплект', 'leopard-print satin bra and matching leopard-print briefs'),
    ('lingerie_44', '🖤 Халатик и кружевной комплект', 'short black silk kimono robe open over a black lace bra and briefs'),
    ('lingerie_45', '❤️ Красный корсет и чулки', 'red satin corset, red lace briefs and sheer black thigh-high stockings with a garter belt'),
)

# (id, label, price, prompt_en)
SHOP_MORE = (
    ('shop_21', '🍸 Платье с открытой спиной', 180, 'black satin cocktail mini dress with a fully open back and thin straps'),
    ('shop_22', '❤️ Красное платье в обтяжку', 200, 'figure-hugging red bodycon mini dress with a square neckline'),
    ('shop_23', '✨ Серебристое мини с пайетками', 260, 'silver sequined mini dress with thin straps, sparkling under light'),
    ('shop_24', '🖤 Кожаная мини-юбка и корсет', 240, 'black faux-leather mini skirt and a black satin corset top'),
    ('shop_25', '🤍 Белый брючный костюм', 280, 'tailored white blazer worn buttoned with nothing under it, matching white flared trousers'),
    ('shop_26', '💙 Синее вечернее платье', 320, 'royal-blue satin floor-length evening gown with a thigh-high slit'),
    ('shop_27', '🩷 Розовое платье-корсет', 300, 'pink satin corset mini dress with a sweetheart neckline'),
    ('shop_28', '🖤 Кружевное чёрное платье', 340, 'black lace midi dress with sheer lace sleeves over a nude lining'),
    ('shop_29', '👙 Белое бикини', 150, 'white triangle string bikini'),
    ('shop_30', '👙 Чёрный слитный купальник', 170, 'black one-piece swimsuit with a deep plunging neckline and high-cut legs'),
    ('shop_31', '👙 Красное бикини', 160, 'red string bikini with a triangle top and tie-side bottoms'),
    ('shop_32', '🧥 Шуба и маленькое платье', 450, 'white faux-fur coat over a short black satin dress'),
    ('shop_33', '💚 Зелёное шёлковое платье в пол', 380, 'emerald-green silk floor-length gown with a cowl neckline and thin straps'),
    ('shop_34', '🖤 Латексное платье', 420, 'glossy black latex bodycon mini dress'),
    ('shop_35', '🤍 Мини-платье с перьями', 360, 'white mini dress with a feathered hem and thin straps'),
    ('shop_36', '🍷 Бордовое бархатное платье', 300, 'burgundy velvet midi dress with a deep V-neck and long sleeves'),
    ('shop_37', '✨ Золотое платье с разрезом', 400, 'gold metallic satin evening gown with a high thigh slit'),
    ('shop_38', '🖤 Комбинезон с открытыми плечами', 260, 'black off-shoulder fitted jumpsuit with wide legs'),
    ('shop_39', '🩵 Голубое платье с воланами', 220, 'sky-blue ruffled chiffon mini dress with thin straps'),
    ('shop_40', '🤎 Замшевая юбка и топ', 230, 'tan suede mini skirt and a cream lace camisole top'),
    ('shop_41', '❤️ Красный костюм с мини-юбкой', 340, 'red tailored blazer and matching red mini skirt'),
    ('shop_42', '🖤 Сетчатое платье на бельё', 380, 'sheer black mesh long-sleeve mini dress worn over a black bra and briefs'),
    ('shop_43', '🤍 Платье-рубашка из шёлка', 250, 'white silk shirt dress unbuttoned at the neck, belted at the waist'),
    ('shop_44', '💜 Сиреневое платье с разрезом', 310, 'lilac satin midi slip dress with a side slit'),
    ('shop_45', '👑 Платье принцессы (VIP)', 500, 'pale-pink tulle ball gown with a fitted corset bodice and crystal embroidery'),
)

# V3.116.33: plain names for the looks whose title did not say what she wears (ids stay; owned items keep working)
# V3.116.33 (владелец: «все вещи в гардеробе и магазине понятными названиями»): plain «что это и какого цвета»
# titles by id; the emoji stays from the old label. Owned items keep working — ownership is stored by id.
_PLAIN = {
    # base
    'base_02': 'Шёлковое платье на бретельках', 'base_03': 'Свитер с плеча и леггинсы',
    'base_05': 'Голубая рубашка бойфренда', 'base_06': 'Розовый сарафан в цветочек',
    'base_07': 'Белый жилет и брюки', 'base_08': 'Чёрное боди и широкие брюки', 'base_10': 'Зелёная юбка и топ',
    'base_11': 'Бежевый кардиган и юбка', 'base_12': 'Джинсовый комбинезон', 'base_13': 'Блузка и юбка-карандаш',
    'base_14': 'Фитнес: топ и леггинсы', 'base_15': 'Розовое платье на запах', 'base_16': 'Джинсовые шорты и корсет',
    'base_17': 'Бежевое льняное платье', 'base_18': 'Кожаная куртка и джинсы', 'base_19': 'Голубой топ и белые брюки',
    'base_20': 'Коричневое платье-свитер',
    # lingerie
    'lingerie_01': 'Чёрное кружево с бантиком', 'lingerie_02': 'Красный пуш-ап и стринги',
    'lingerie_03': 'Белый кружевной бралетт', 'lingerie_04': 'Розовый сетчатый комплект',
    'lingerie_05': 'Чёрное бельё на ремешках', 'lingerie_06': 'Изумрудный шёлковый комплект',
    'lingerie_07': 'Синий кружевной комплект', 'lingerie_08': 'Чёрное кружевное боди',
    'lingerie_09': 'Белый тюль с жемчужинами', 'lingerie_10': 'Бордовый бархатный комплект',
    'lingerie_11': 'Золотистый комплект из тюля', 'lingerie_12': 'Чёрный пояс и чулки',
    'lingerie_13': 'Сиреневый атласный комплект', 'lingerie_14': 'Коричневый сетчатый комплект',
    'lingerie_15': 'Корсет и красные чулки', 'lingerie_16': 'Голубой комплект с бантиком',
    'lingerie_17': 'Белый пояс и чулки', 'lingerie_18': 'Боди с открытой спиной',
    'lingerie_19': 'Персиковый топ и шортики', 'lingerie_20': 'Чёрный латексный комплект',
    # shop
    'shop_02': 'Платье-рубашка с поясом', 'shop_03': 'Джинсовый корсет и джинсы',
    'shop_04': 'Зелёная шёлковая сорочка', 'shop_06': 'Красный пиджак на голое тело',
    'shop_07': 'Кожаное платье-тренч', 'shop_08': 'Золотое мини с пайетками', 'shop_09': 'Белая пляжная туника',
    'shop_10': 'Чёрный бархатный комбинезон', 'shop_11': 'Бордовое вечернее с разрезом',
    'shop_12': 'Атласный халатик и шортики', 'shop_13': 'Белое греческое платье', 'shop_14': 'Корсет и юбка из тюля',
    'shop_15': 'Красная юбка и кружевное боди', 'shop_16': 'Серебристое вечернее платье',
    'shop_17': 'Свадебное платье', 'shop_18': 'Корсет и чёрный халат-кимоно', 'shop_19': 'Золотое вечернее платье',
    'shop_20': 'Чёрное бархатное платье (VIP)',
    # «🌍 Наряды мира» — medieval
    'med_01': 'Зелёное платье со шнуровкой', 'med_02': 'Бордовое бархатное платье', 'med_03': 'Льняная ночная сорочка',
    'med_04': 'Синее шерстяное платье', 'med_05': 'Белая блуза и корсет', 'med_06': 'Зелёное бархатное платье',
    'med_07': 'Плащ с капюшоном и платье', 'med_08': 'Сливовое льняное платье', 'med_09': 'Красное платье с вырезом',
    'med_10': 'Серое льняное платье', 'med_11': 'Золотой лиф и белый шёлк', 'med_12': 'Чёрное платье с серебром',
    'med_15': 'Белое платье с кружевом', 'med_16': 'Изумрудное платье с корсетом',
    'med_18': 'Синее шёлковое платье и плащ', 'med_19': 'Медовое платье с цепочкой', 'med_20': 'Зимнее платье с мехом',
    # new world colonies
    'nw_01': 'Красно-чёрное платье', 'nw_02': 'Белая блуза с плеча', 'nw_03': 'Оливковое платье с корсажем',
    'nw_04': 'Чёрный бархат с золотом', 'nw_05': 'Белая пиратская рубашка', 'nw_06': 'Полосатая юбка и корсет',
    'nw_07': 'Синее платье с воротником', 'nw_08': 'Медовое атласное платье', 'nw_09': 'Голубой лиф и кружево',
    'nw_10': 'Светлое муслиновое платье', 'nw_11': 'Изумрудное шёлковое платье', 'nw_12': 'Сиреневое хлопковое платье',
    'nw_13': 'Тёмное шёлковое платье и веер', 'nw_14': 'Бордовый корсет и рубаха', 'nw_15': 'Светлое льняное платье',
    'nw_16': 'Замшевое платье с бахромой', 'nw_17': 'Замшевая туника с перьями', 'nw_18': 'Терракотовая юбка и топ',
    'nw_19': 'Мятный льняной сарафан', 'nw_20': 'Бело-золотое бальное платье',
    # cyberpunk
    'cyber_01': 'Чёрный облегающий комбинезон', 'cyber_02': 'Серое атласное ципао', 'cyber_03': 'Жакет и юбка карго',
    'cyber_04': 'Неоновый плащ и платье', 'cyber_05': 'Корсет и сетчатый лонгслив',
    'cyber_06': 'Платье с красным корсетом', 'cyber_07': 'Белый жакет и брюки',
    'cyber_08': 'Чёрное платье на одно плечо', 'cyber_09': 'Зелёная атласная туника',
    'cyber_10': 'Водолазка и кожаный жилет', 'cyber_11': 'Синий комбинезон и накидка',
    'cyber_12': 'Серое трикотажное платье', 'cyber_13': 'Блестящий топ-халтер', 'cyber_14': 'Чёрный плащ с поясом',
    'cyber_15': 'Серебристое платье миди', 'cyber_16': 'Замшевый корсет-топ', 'cyber_17': 'Серебристое платье-футляр',
    'cyber_19': 'Сливовый топ и брюки', 'cyber_20': 'Чёрное вечернее платье',
    # sci-fi space
    'sci_01': 'Белый комбинезон пилота', 'sci_02': 'Серебристое шёлковое платье', 'sci_03': 'Чёрное облегающее боди',
    'sci_04': 'Песочное платье с капюшоном', 'sci_05': 'Синее бархатное платье', 'sci_06': 'Белый офицерский китель',
    'sci_07': 'Серебристое платье с сеткой', 'sci_08': 'Бирюзовое вечернее платье', 'sci_09': 'Боди, накидка и брюки',
    'sci_10': 'Фиолетовая туника', 'sci_11': 'Голубое платье в пол', 'sci_12': 'Белое вязаное платье',
    'sci_13': 'Красное платье с воротником', 'sci_14': 'Бронзовый корсет и юбка', 'sci_15': 'Домашний костюм с брюками',
    'sci_16': 'Серое платье с капюшоном', 'sci_17': 'Синее платье на молнии', 'sci_18': 'Перламутровый халат',
    'sci_19': 'Чёрное платье-футляр', 'sci_20': 'Бело-золотое платье в пол',
    # vampire gothic
    'vamp_01': 'Бархатное платье с кружевом', 'vamp_02': 'Красное шёлковое платье', 'vamp_03': 'Готическое кружевное боди',
    'vamp_04': 'Белая ночная сорочка', 'vamp_05': 'Сливовый корсет и платье', 'vamp_06': 'Красное бальное платье',
    'vamp_07': 'Серое платье из тюля', 'vamp_08': 'Чёрное платье с накидкой', 'vamp_10': 'Белое шёлковое платье',
    'vamp_11': 'Бордовый шёлковый халат', 'vamp_12': 'Чёрное вечернее с разрезом', 'vamp_13': 'Зелёное бархатное платье',
    'vamp_15': 'Синее викторианское платье', 'vamp_16': 'Лиф с серебряным кружевом',
    'vamp_17': 'Гранатовое платье и перчатки', 'vamp_18': 'Топ и бархатная юбка в пол', 'vamp_19': 'Лиловое платье с вуалью',
    'vamp_20': 'Чёрно-красное бальное платье',
    # oriental asia
    'asia_02': 'Красное платье-ципао', 'asia_03': 'Белое шёлковое ханьфу', 'asia_04': 'Зелёное шёлковое ципао',
    'asia_05': 'Чёрное кимоно с журавлями', 'asia_06': 'Синее кимоно-платье', 'asia_07': 'Сиреневое ханьфу',
    'asia_08': 'Золотое платье-ципао', 'asia_09': 'Белая шёлковая юката', 'asia_10': 'Бордовое ципао с кружевом',
    'asia_11': 'Бирюзовая блуза и юбка', 'asia_12': 'Чёрно-красное ханьфу', 'asia_13': 'Розовое платье с плеча',
    'asia_14': 'Коричневое атласное ципао', 'asia_15': 'Кружевная блуза и пояс оби',
    'asia_16': 'Зелёное ханьфу с накидкой', 'asia_17': 'Синее вечернее ципао', 'asia_18': 'Персиковое кимоно-накидка',
    'asia_19': 'Белое свадебное ципао', 'asia_20': 'Красно-золотое платье',
}


def plain_label(oid: str, label: str) -> str:
    """The old label's emoji + the plain title (or the label as it was)."""
    title = _PLAIN.get(oid)
    if not title:
        return label
    emoji = label.split(' ', 1)[0] if ' ' in label else ''
    return f'{emoji} {title}'.strip()


# world-wear looks (services.my_world_wear) whose story titles say nothing about the clothes: (world, old) -> plain
WORLD_WEAR_PLAIN = {
    ('stalker', 'Майка, нагретая «Жаром»'): 'Тонкая белая майка',
    ('stalker', 'Свечение Сердца Зоны'): 'Серебристый боди с молнией',
    ('stalker', 'Наряд для бара «Сотка»'): 'Топ, кожаная мини и куртка',
    ('stalker', 'Платье для танца в «Сотке»'): 'Красное атласное мини',
    ('wrong_number', 'Халат «вода включена для вида»'): 'Банный халат',
    ('wrong_number', 'Наряд «я у Светки»'): 'Платье-свитер с плеча',
    ('wrong_number', 'Шёлк для голосового'): 'Короткий шёлковый халат',
    ('wrong_number', 'Топ для видеозвонка'): 'Белая майка на бретельках',
    ('wrong_number', 'Платье «я в красном»'): 'Красное атласное платье',
    ('closet', 'Её собственное платье'): 'Чёрное шёлковое платье',
    ('lottery', 'Платье последнего жребия'): 'Золотое шёлковое платье',
    ('lottery', 'Костюм «босс дня»'): 'Красный брючный костюм',
    ('lottery', 'Наряд «подчинённая»'): 'Блузка с бантом и юбка-плиссе',
    ('no_rules', 'Наряд для первой Ночи'): 'Чёрный корсет и кожаная мини',
    ('no_rules', 'Пижама для списка'): 'Белая атласная пижама',
    ('no_rules', 'Наряд для крыши Марселя'): 'Розовый топ и белая мини',
    ('no_rules', 'Соседка с апельсинами'): 'Бежевое вязаное платье',
    ('pompeii', 'Маска мистерий'): 'Чёрная туника и золотая маска',
    ('pompeii', 'Наряд с фрески'): 'Красное шёлковое платье',
    ('heatwave', 'Платье за два кило льда'): 'Красное платье с запахом',
    ('heatwave', 'Наряд торговки'): 'Платок-топ и длинная юбка',
    ('space', 'Корпус андроида-компаньона'): 'Белый облегающий комбинезон',
    ('cyberpunk', 'Корпус киборга-компаньонки'): 'Белый боди киборга',
}
RENAMES: dict = {}   # kept for callers of the V3.116.33 draft; plain_label() is the source now

"""V3.116.23: the single wardrobe catalog — 180 outfits, 20 per group.

Groups (V3.116.25: every outfit is bought with PAID peaches at a fixed price 150..500;
the scene auto-looks of «📸 Фото → Сцены» and the New World story grants stay free):
  * ``base``      — everyday clothes;
  * ``lingerie``  — underwear sets (18+);
  * ``shop``      — the clothes shop;
  * ``world``     — 6 worlds x 20 modest-sensual period/setting looks, sold
                    inside their world (some also unlock through the story).

Every ``prompt_en`` describes the clothes and fabric only — never walls,
ceilings or furniture — so the scene/location layer owns the background.
"""
from __future__ import annotations

import zlib

WORLD_IDS = (
    'medieval',
    'new_world_colonies',
    'cyberpunk',
    'scifi_space',
    'vampire_gothic',
    'oriental_asia',
)

WORLD_TITLES_RU = {
    'medieval': 'Средневековье',
    'new_world_colonies': 'Новый Свет',
    'cyberpunk': 'Киберпанк',
    'scifi_space': 'Космос',
    'vampire_gothic': 'Вампирская готика',
    'oriental_asia': 'Древний Восток',
}

# Historical settings: modern things are banned from the frame.
HISTORICAL_WORLDS = frozenset({'medieval', 'new_world_colonies', 'vampire_gothic', 'oriental_asia'})

_BASE = (
    ('base_01', '🤍 Кроп-топ и джинсы', 'fitted white ribbed knit crop top showing slim waist strip, high-waisted light blue denim jeans hugging hips, soft natural sheen on skin'),
    ('base_02', '🖤 Платье-комбинация', 'sleek black silk midi slip dress, thin spaghetti straps, draped cowl neckline, graceful thigh slit revealing leg line, subtle fabric cling on curves'),
    ('base_03', '🩶 Свитер с плеча', 'cozy oversized soft grey cashmere knit sweater slipping off one bare smooth shoulder, fitted dark charcoal leggings sculpting hips and legs'),
    ('base_04', '🤎 Кожаная мини и водолазка', 'fitted warm cream ribbed turtleneck accentuating bust contours, high-waisted dark brown faux-leather mini skirt, sheer sleek silhouette'),
    ('base_05', '💙 Рубашка бойфренда', 'crisp oversized light blue cotton button-down shirt worn half-unbuttoned with rolled sleeves, bare legs peeking below curved hem, effortless allure'),
    ('base_06', '🌸 Летний сарафан', 'blush-pink floral wrap sundress, tied narrow waist, gentle sweetheart neckline framing collarbones, breezy side slit'),
    ('base_07', '🤍 Белый костюм-двойка', 'tailored ivory fitted sleeveless waistcoat vest over bare arms and high-waisted slim trousers accentuating waist and hips'),
    ('base_08', '🖤 Боди и палаццо', 'sleek matte-black square-neck bodysuit hugging torso tightly, high-waisted flowing wide charcoal palazzo pants'),
    ('base_09', '❤️ Красное платье-футляр', 'figure-hugging deep crimson midi sheath dress, sculpted neckline revealing collarbones, clean tailored hourglass curves'),
    ('base_10', '💚 Атласная юбка и топ', 'emerald-green bias-cut satin midi skirt draping smoothly over hips, tucked fitted cream ribbed tank top'),
    ('base_11', '🤎 Трикотажный сет', 'warm beige fitted ribbed cardigan lightly buttoned over torso, matching high-waisted contour knit midi skirt'),
    ('base_12', '🖤 Деним-комбинезон', 'form-fitting dark indigo denim jumpsuit, front brass zipper slightly undone at upper chest, cinched waist belt'),
    ('base_13', '🤍 Блузка и карандаш', 'pearl-white silk blouse with soft open V-neck and cuffed sleeves, sleek black fitted pencil skirt below the knee'),
    ('base_14', '💜 Сет для фитнеса', 'sculpted dusty-lavender seamless zip crop top and high-waisted contour leggings highlighting natural athletic curves'),
    ('base_15', '🩷 Платье на запах', 'rose-pink soft viscose wrap dress, ruffled curved hem, V-neckline showing smooth collarbone and neck, cinched waist tie'),
    ('base_16', '🩶 Шорты и корсет', 'fitted black structured denim bustier corset showing bare shoulders, vintage mid-rise frayed blue denim shorts'),
    ('base_17', '💛 Льняное платье', 'warm sand-beige textured linen midi dress, high modest front neckline, deep open back tied cleanly with thin ribbon'),
    ('base_18', '🖤 Косуха и лонгслив', 'cropped black leather biker jacket open over fitted dark-grey henley top with top buttons undone, slim black jeans'),
    ('base_19', '🩵 Топ-халтер и брюки', 'sky-blue satin halter neck top showing smooth bare shoulders and back, crisp high-waisted white linen trousers'),
    ('base_20', '🤎 Платье-свитер', 'fitted chocolate-brown ribbed knit sweater dress reaching mid-thigh, soft draped collar, natural hourglass shaping'),
)

_LINGERIE = (
    ('lingerie_01', '🖤 Чёрное кружево', 'classic black floral Chantilly lace balconette bra and matching scalloped lace briefs, delicate satin bow accents, soft glowing skin'),
    ('lingerie_02', '❤️ Алый атлас', 'deep crimson satin push-up bra trimmed with delicate black eyelash lace, matching high-cut thong, subtle sheen on skin'),
    ('lingerie_03', '🤍 Белый гипюр', 'delicate ivory sheer floral lace bralette with scalloped trim and matching soft cheeky panties, clean natural beauty'),
    ('lingerie_04', '🩷 Пудровая сетка', 'blush-pink sheer micro-mesh underwire bra with dainty rose embroidery and satin straps, matching delicate briefs'),
    ('lingerie_05', '🖤 Стреппи-сет', 'sculptural black strappy elastic harness bra framing cleavage over sheer mesh cups, matching strapped high-cut briefs'),
    ('lingerie_06', '💚 Изумрудный шёлк', 'rich emerald-green silk triangle bralette with tiny gold ring accents and matching low-rise silk tanga'),
    ('lingerie_07', '💙 Сапфировое кружево', 'deep royal-blue translucent lace demi-cup bra paired with matching high-waisted vintage floral lace panties'),
    ('lingerie_08', '🖤 Кружевное боди', 'sheer black floral lace lingerie bodysuit with boned corset waist, sweetheart neckline, sleek high-cut hip line'),
    ('lingerie_09', '🤍 Жемчуг и тюль', 'bridal-white sheer illusion tulle lingerie set accented with delicate tiny pearl beads and thin silk tie ribbons'),
    ('lingerie_10', '🍷 Бордовый бархат', 'wine-burgundy soft velvet-trimmed demi bra with delicate dark lace cups and matching cheeky briefs'),
    ('lingerie_11', '✨ Золотая паутинка', 'champagne-gold embroidered sheer tulle lingerie set, delicate criss-cross straps, soft shimmer highlights on skin'),
    ('lingerie_12', '🖤 Пояс и чулки', 'black satin balconette bra, matching lace garter belt with clips and sheer black thigh-high stockings with lace tops'),
    ('lingerie_13', '💜 Лавандовый шёлк', 'soft lilac satin bralette trimmed with scalloped white lace along edges, matching delicate French silk knickers'),
    ('lingerie_14', '🤎 Шоколадная сетка', 'warm espresso-brown translucent micro-mesh minimalist bra and matching briefs with velvety matte elastic trim'),
    ('lingerie_15', '🔥 Красные чулки', 'fitted black lace bustier corset paired with sheer scarlet lace-top thigh-high stockings and sleek garter straps'),
    ('lingerie_16', '🩵 Небесный сет', 'airy sky-blue sheer floral wireless bralette tied with a thin satin bow at center front, matching tie-side panties'),
    ('lingerie_17', '🤍 Белые чулки', 'delicate ivory lace demi-bra, lacy garter belt and sheer white thigh-high stockings with scalloped lace bands'),
    ('lingerie_18', '🖤 Открытая спина', 'delicate matte-black sheer tulle bodysuit with subtle keyhole bust cutout, open back and thin halter neck straps'),
    ('lingerie_19', '🍑 Персиковый атлас', 'soft peach glossy silk triangle bra and matching cheeky satin shorts with tiny side slit ribbon bows'),
    ('lingerie_20', '🖤 Влажный глянец', 'sleek black glossy wet-look minimalist faux-latex bra and high-cut bottoms highlighting natural body curves and light reflections'),
)

_SHOP = (
    ('shop_01', '🖤 Маленькое чёрное платье', 150, 'sleek off-shoulder black velvet mini dress, sculpted sweetheart neckline, fitted waist and hips, timeless allure'),
    ('shop_02', '🤍 Рубашка и широкий пояс', 160, 'crisp oversized white poplin shirt dress cinched tightly at waist with wide black leather belt, slightly unbuttoned collar'),
    ('shop_03', '💙 Секси тотал-деним', 170, 'fitted dark indigo denim strapless bustier top highlighting bare shoulders, slim high-waisted tailored denim jeans'),
    ('shop_04', '💚 Изумрудная сорочка', 190, 'flowing emerald-green bias-cut silk nightgown with delicate lace trim at bust and softly draped open back'),
    ('shop_05', '🌸 Пляжное парео и бикини', 200, 'terracotta minimalist triangle bikini under a breezy sheer white chiffon wrap pareo knotted low on hip, warm skin sheen'),
    ('shop_06', '❤️ Пиджак на голое тело', 220, 'sharply tailored crimson double-breasted blazer worn solo over bare skin, deep clean V-lapel neckline, sculpted waist'),
    ('shop_07', '🖤 Кожаный тренч', 240, 'fitted matte-black faux-leather belted trench dress, slightly parted lapel collar, cinched hourglass waist'),
    ('shop_08', '✨ Платье с пайетками', 260, 'shimmering champagne-gold draped sequined cowl-neck mini dress catching warm specular highlights along curves'),
    ('shop_09', '🤍 Кружевной кафтан', 280, 'delicate semi-sheer white crochet resort tunic draped loosely off shoulders over minimal ivory swimsuit'),
    ('shop_10', '🖤 Бархатный комбинезон', 300, 'sculptural black velvet fitted jumpsuit with sweetheart neckline, sheer floral lace long sleeves and sleek tapered fit'),
    ('shop_11', '🍷 Вечернее с разрезом', 320, 'deep wine-burgundy silk evening gown, draped off-shoulder neckline, snug waist, dramatic high side slit along thigh'),
    ('shop_12', '💜 Атласный пеньюар', 340, 'dusty-plum flowing satin robe worn loosely open over lace-trimmed camisole top and matching cheeky satin shorts'),
    ('shop_13', '🤍 Платье богини', 360, 'pleated ivory Grecian silk maxi gown, softly draped one-shoulder neckline, slender braided gold rope belt at waist'),
    ('shop_14', '🖤 Корсет и сетка', 380, 'structured black satin boned corset bodice transitioning into sheer dotted-tulle fitted midi skirt, dramatic hourglass shape'),
    ('shop_15', '🔥 Рубиновая юбка и кружево', 400, 'bold glossy ruby midi pencil skirt with rear vent paired with delicate sheer black floral lace long-sleeve bodysuit'),
    ('shop_16', '💎 Жидкий шёлк', 420, 'silver liquid-satin draped evening dress clinging smoothly to every curve, thin crossed back straps, open back'),
    ('shop_17', '🤍 Свадебный шёлк', 450, 'romantic off-shoulder ivory silk and French lace fitted mermaid gown, delicate translucent lace sleeves framing arms'),
    ('shop_18', '🖤 Корсет и кимоно-шёлк', 470, 'luxury black satin structured lace-up corset paired with airy floor-length translucent black silk kimono robe slipping off shoulders'),
    ('shop_19', '✨ Золотой кутюр', 490, 'intricate champagne-gold embroidered sheer-overlay couture gown with fitted boned bodice highlighting curves with refined elegance'),
    ('shop_20', '👑 Королева ночи (VIP)', 500, 'regal midnight-black velvet and gold-filigree off-shoulder couture gown, sculpted corset waist, high side slit, velvet choker, warm jewelry glow'),
)

_MEDIEVAL = (
    ('med_01', '🌿 Платье травницы', '14th century moss-green wool kirtle tightly laced along torso, soft linen underdress neckline resting gently on collarbones, modest full skirt sculpting slim waist'),
    ('med_02', '🍷 Бордовое платье леди', '14th century floor-length deep burgundy velvet medieval gown, tightly fitted bodice accentuating bust and hourglass waist, delicate chemise trim, gold waist chain'),
    ('med_03', '🕯️ Рубаха у очага', 'calf-length soft cream medieval linen chemise with loose ribbon lacing slightly parted at collarbone, natural fabric drape over hips, warm glowing skin'),
    ('med_04', '💙 Синий сюрко', 'royal sapphire medieval wool surcote with snug side lacing sculpting waist and ribs, embroidered ivory linen underdress peeking at chest and sleeves, dignified length'),
    ('med_05', '🍺 Хозяйка таверны', 'crisp white off-shoulder peasant blouse tucked snugly into laced brown leather bodice, deep russet ankle-length skirt and linen apron tied tightly at slim waist'),
    ('med_06', '💚 Бархат в покоях', 'rich forest-green velvet noblewoman gown with sculpted princess seams, modest long flowing sleeves, wide sweetheart neckline showing smooth collarbones and neck'),
    ('med_07', '🧥 Плащ путницы', 'dark charcoal hooded wool travel cloak parted open over closely fitted olive-brown laced tunic and leather belt hugging narrow waist, modest riding skirt'),
    ('med_08', '💜 Боковая шнуровка', 'muted plum medieval linen bliaut dress laced snugly up both sides of waist and ribs, soft fabric contouring hips gracefully, dignified floor-length skirt'),
    ('med_09', '❤️ Платье фрейлины', 'deep crimson damask medieval gown, sculpted square neckline framing collarbones and upper bust curve cleanly, fitted long sleeves, long pleated skirt'),
    ('med_10', '🌧️ Лён под дождём', 'soft pewter-grey lightweight medieval linen dress lightly dampened by mist, natural cloth clinging gently to waist and hip contours while remaining modest in cut'),
    ('med_11', '✨ Парча и вуаль', 'champagne-gold woven medieval brocade fitted bodice, long modest ivory silk sleeves, sheer silk wimple veil softly framing face and grazing bare collarbone'),
    ('med_12', '🖤 Платье графини', 'sculpted obsidian-black wool medieval gown with delicate silver lacing down front chest, modest standing lace edge, dignified sweeping skirt, hourglass silhouette'),
    ('med_13', '🫧 Льняная купальная сорочка', 'ankle-length thin unbleached white linen medieval bath shift lightly damp across shoulders and hem, softly gathered neckline revealing smooth neck and collarbone'),
    ('med_14', '🏹 Кожаный жилет лучницы', 'modest cream long-sleeve medieval tunic under a tightly fitted embossed chestnut leather jerkin sculpting waist and bust, narrow dark wool skirt with subtle walking slit'),
    ('med_15', '🤍 Лён и ручное кружево', 'warm ivory fine medieval linen gown with delicate hand-knitted lace trim around wide curved neckline, soft ribbons tied beneath bust for graceful contour'),
    ('med_16', '💚 Изумрудный двор', 'dark emerald brocade noble dress, snug corset-like medieval waist tapering into sweeping skirt, soft ivory chemise peeking through neatly slashed long sleeves'),
    ('med_17', '🤎 Рубашка с широким поясом', 'flowing medieval white linen shift cinched tightly around waist with wide carved brown leather belt creating soft sculpted folds across bust and hips'),
    ('med_18', '💙 Сапфировая мантия', 'deep navy silk medieval underdress outlining smooth torso contours, draped velvet shoulder mantle fastened with gleaming silver brooch at collarbone'),
    ('med_19', '🍯 Песочное с цепью', 'warm honey-ochre soft woven wool medieval dress, fitted bodice with subtle chest tie, slender antique brass chain belt resting gracefully over curved hips'),
    ('med_20', '❄️ Снежный бархат', 'midnight-ivory heavy velvet medieval winter gown with soft faux-fur trim around wide off-shoulder neckline, snug fitted waist, dignified radiant length'),
)

_NEW_WORLD = (
    ('nw_01', '🇪🇸 Испанская мантилья', '16th century Havana crimson and black silk colonial gown, tightly fitted brocade bodice sculpting slim waist, sheer black lace mantilla draped gracefully over bare shoulders'),
    ('nw_02', '🤍 Гаванский батист', 'thin breathable ivory Spanish batiste blouse resting lightly off one shoulder, tucked snugly into flowing ankle-length terracotta cotton skirt with wide sash'),
    ('nw_03', '🌿 Корсаж доньи', 'modest deep olive-green silk colonial dress, tightly laced velvet stay bodice creating sculptural hourglass curve, crisp ruffled white chemise peeking gently at neckline'),
    ('nw_04', '🖤 Бархат асьенды', 'noble Spanish midnight-black velvet bodice with gold embroidery, snug fitted waist, wide square neckline revealing smooth collarbones, long flowing crimson satin skirt'),
    ('nw_05', '🏴\u200d☠️ Рубаха Тортуги', 'crisp loosely tied white linen sailing shirt with rolled sleeves and subtle open neckline, wide brown leather waist corset over charcoal ankle-length skirt with discreet side slit'),
    ('nw_06', '⛵ Юбка и корсет', 'deep navy-blue striped cotton colonial skirt hugging hips smoothly, paired with tightly laced rust-brown brocade corset over soft white linen puff sleeves'),
    ('nw_07', '🇳🇱 Голландский Кюрасао', '17th century Dutch colonial navy-blue silk merchant gown, crisp white Flemish lace collar framing bare upper chest, neatly laced waist, modest luminous poise'),
    ('nw_08', '🍯 Янтарный шёлк', 'warm honey-amber Dutch colonial satin dress with snug fitted bodice, gentle elbow puff sleeves, delicate pearl pendant resting along collarbone'),
    ('nw_09', '💙 Кружево Виллемстада', 'slate-blue fitted colonial linen bodice paired with delicate white lace stomacher and wide pleated modest skirt catching sea breeze along waist and hip lines'),
    ('nw_10', '🇫🇷 Креольский муслин', '17th century Saint-Domingue blush-ivory muslin gown, delicate cinched ribbon beneath bust, wide off-shoulder flounce neckline accentuating warm shoulders and skin'),
    ('nw_11', '💚 Изумруд Мартиники', 'shimmering emerald-green French colonial silk gown with softly draped sweetheart neckline, corseted waist sculpting smooth hips, dignified flowing hem'),
    ('nw_12', '💜 Лавандовый муслин', 'breezy lilac lined cotton plantation dress gently clinging to waist and bust in warm tropical air, soft ribbon ties on delicate sleeves, modest length'),
    ('nw_13', '🖤 Кружево и веер', 'refined French colonial midnight silk gown, modest calf-length skirt, delicate sheer black lace neckline and sleeves hinting gracefully at shoulders and chest'),
    ('nw_14', '🍷 Корсет капитана', 'rich wine-burgundy damask corset bodice over flowing ivory pirate chemise, snug dark leather sash belt highlighting slim waist and full draped skirt'),
    ('nw_15', '🌊 Морской причал', 'sun-bleached cream linen coastal colonial dress slightly dampened by sea mist so light fabric softly outlines waist, shoulders and leg contour while remaining covered'),
    ('nw_16', '🪶 Замша Флориды', '16th century Florida indigenous-inspired soft honey-tan deerskin dress reaching below knees, modestly draped one-shoulder cut, beaded turquoise waist tie sculpting figure'),
    ('nw_17', '✨ Туника с перьями', 'warm sandstone soft suede calf-length indigenous tunic with delicate fringed hem and subtle laced neckline, river-pearl and feather necklace resting on collarbones'),
    ('nw_18', '🔥 Платье у костра', 'graceful terracotta woven cotton wrapped modest skirt paired with fitted dark-brown soft leather halter bodice, tanned glowing shoulders and delicate brass armlet'),
    ('nw_19', '🩵 Льняной сарафан', 'light seafoam-green colonial linen sundress, tightly fitted smocked waist accentuating curves, graceful square neckline, airy ankle-length skirt swaying in breeze'),
    ('nw_20', '👑 Золото Нового Света', 'regal ivory-and-gold brocade colonial gown with modest long scalloped sleeves, tightly sculpted hourglass corset waist, antique gold doubloon pendant between collarbones'),
)

_CYBERPUNK = (
    ('cyber_01', '🖤 Матовый кетсьют', 'sleek matte-black ribbed cyber bodysuit with high collar and subtle collarbone keyhole, tailored seams hugging hourglass waist and hips, slim utility leg harness'),
    ('cyber_02', '💜 Цифровой ципао', 'modern charcoal satin cyberpunk cheongsam midi dress with mandarin collar, snug contoured waist, delicate violet piping and graceful thigh slit'),
    ('cyber_03', '🩶 Тех-жакет и юбка', 'structured slate-grey cropped techwear jacket with buckled cuffs worn over fitted white turtleneck and contoured high-waisted cargo midi skirt'),
    ('cyber_04', '🩵 Неоновая органза', 'sheer iridescent cyan-tinted organza trench layered over opaque matte-black fitted midi slip dress, sleek cinched belt accentuating narrow waist'),
    ('cyber_05', '🖤 Корсет поверх сетки', 'matte-obsidian structured tactical corset over long-sleeve sheer black mesh top, slim pleated charcoal midi skirt with subtle metallic zip'),
    ('cyber_06', '❤️ Алый латекс-акцент', 'modest black long-sleeve ribbed mock-neck dress with narrow sculpted glossy crimson waist corset and crisp diagonal shoulder strap'),
    ('cyber_07', '🤍 Форма оперативницы', 'pearl-white tailored cropped futuristic blazer with clean geometric collar, high-waisted sleek ivory trousers contouring waist and hips'),
    ('cyber_08', '🖤 Асимметрия и чокер', 'sleek jet-black one-shoulder draped cyber gown with slender metallic neck collar, contoured bodice and flowing split skirt revealing leg line'),
    ('cyber_09', '💚 Изумрудный тех-шёлк', 'deep emerald liquid-satin asymmetrical draped tunic cinched with minimalist matte-black tech belt over sleek fitted leggings'),
    ('cyber_10', '🩶 Жилет и водолазка', 'snug dark-graphite knit mock-neck top under a cropped faux-leather cyber harness vest framing bust contours, tailored dark midi skirt'),
    ('cyber_11', '💙 Кобальтовый кейп', 'deep cobalt structured asymmetrical mini-cape over fitted sleek navy jumpsuit highlighting waist, curved hips and clean collarbones'),
    ('cyber_12', '🖤 Рельефный трикотаж', 'form-fitting dark charcoal knit dress with sculpted ribbed torso lines, matte faux-leather shoulder pads and thin subtle waist ring cutouts'),
    ('cyber_13', '🩷 Голографик-халтер', 'muted rose-iridescent structured halter top showing smooth bare shoulders, sleek high-waisted black tech-twill midi skirt with side slit'),
    ('cyber_14', '🖤 Плащ с разрезом', 'tailored matte-black futuristic vinyl-trimmed belted trench coat worn closed over slim sculpted bodice, narrow waist and clean walking slit'),
    ('cyber_15', '✨ Жидкий металл', 'liquid-silver metallic jersey draped midi dress with high modest neckline, softly contoured torso and graceful open tie-back'),
    ('cyber_16', '🤎 Нео-панк замша', 'espresso-brown structured suede-and-techwear corset top layered over fitted cream ribbed long-sleeve shirt, narrow high-waisted trousers'),
    ('cyber_17', '🤍 Ледяная сетка', 'crisp silver-white fitted sheath dress with opaque sculpted front panel and sheer micro-mesh long sleeves catching cool light'),
    ('cyber_18', '🖤 Кожаное боди', 'tailored matte faux-leather bodysuit with clean square neckline tucked into flowing charcoal pleated ankle skirt with subtle waist chain'),
    ('cyber_19', '💜 Сливовый сет', 'muted plum fitted seamless cyber top paired with high-waisted contoured trousers and delicate asymmetrical matte leather thigh-waist straps'),
    ('cyber_20', '👑 Королева Нео-города', 'regal obsidian futuristic evening gown with sculpted metallic collarbone collar, tight velvet corset torso, sheer side panel and sweeping dramatic slit'),
)

_SCIFI = (
    ('sci_01', '🤍 Комбинезон пилотессы', 'crisp pearl-white tailored sleek sci-fi flight jumpsuit with front seam zip slightly eased at collarbone, contoured waist belt sculpting hourglass figure'),
    ('sci_02', '🩶 Ртутный шёлк', 'draped liquid-pewter silk space-opera maxi gown, modest asymmetric high neckline, delicate draped folds outlining waist and hip curves naturally'),
    ('sci_03', '🖤 Чёрный скаф-крой', 'form-fitting obsidian ribbed base-layer bodysuit with sleek sculpted panel seams, refined matte shoulder contours and subtle chest keyhole'),
    ('sci_04', '🤎 Песок Дюны', 'warm desert-sand draped linen-silk sci-fi gown with graceful twisted hood slipping softly around bare collarbones, narrow belted waist'),
    ('sci_05', '💙 Звёздный сапфир', 'midnight-navy fitted velvet tunic dress with fine silver geometric collar trim, sculpted long sleeves and graceful knee-to-ankle side slit'),
    ('sci_06', '🤍 Мундир офицера', 'tailored ivory futuristic naval jacket with clean standing collar and subtle gold fastening over contoured high-waisted dark trousers'),
    ('sci_07', '✨ Звёздная сетка', 'champagne-silver opaque fitted slip dress beneath a gossamer translucent star-sheer long cape draping smoothly over bare shoulders'),
    ('sci_08', '💚 Нефритовый посол', 'sleek deep teal bias-cut sci-fi gown, wide modest boat neckline showing smooth shoulders, cinched sculptural waist clasp'),
    ('sci_09', '🖤 Кейп и боди', 'matte-charcoal tailored turtleneck bodysuit with dramatic flowing half-cape attached at one shoulder, high-waisted sleek contoured trousers'),
    ('sci_10', '💜 Аметистовая туника', 'muted violet structured sleeveless tunic wrapping gracefully at narrow waist, airy pleated maxi skirt with subtle metallic trim'),
    ('sci_11', '🩵 Ледяной кристалл', 'pale glacier-blue matte jersey column gown clinging smoothly to body contours, modest pleated front and daring sculpted open back'),
    ('sci_12', '🤍 Био-кружево', 'alabaster sculpted knit futuristic dress featuring intricate subtle lattice cutouts along arms and waist over opaque fitted silhouette'),
    ('sci_13', '❤️ Рубиновая дипломатка', 'deep ruby draped matte-satin ceremonial gown with crisp high folded collar, tiny sculpted golden belt and poised side slit'),
    ('sci_14', '🤎 Бронзовый корсет', 'warm burnished-bronze structured flexible corset layered lightly over flowing cream ribbed sci-fi shift dress with wide draped sleeves'),
    ('sci_15', '🖤 Сет для каюты', 'sleek soft graphite ribbed lounge set with wrapped off-shoulder knit top and high-waisted fluid wide-leg pants curving neatly over hips'),
    ('sci_16', '🩶 Серебряный капюшон', 'soft dove-grey flowing minimalist gown with draped cowl neckline framing collarbone and delicate cowl hood resting softly on hair'),
    ('sci_17', '💙 Индиго с поясом', 'deep indigo form-fitting ribbed zip tunic dress fastened neatly at chest, sculpted waist harness belt highlighting slender silhouette'),
    ('sci_18', '🩷 Перламутр-мантия', 'blush-pearl translucent silk robe worn lightly wrapped and tied over modest fitted satin slip dress accentuating natural movement'),
    ('sci_19', '🖤 Футуристичный футляр', 'sleek matte-black futuristic calf-length sheath dress with structured sculpted waist ribs and polished gunmetal zipper detailing'),
    ('sci_20', '👑 Императрица орбиты', 'regal ivory-and-champagne structured couture space gown with sleek gold collar plate, sculpted bodice and sweeping silky layered skirt'),
)

_VAMPIRE = (
    ('vamp_01', '🖤 Бархат и ворот', 'deep obsidian velvet Victorian gown, high delicate sheer lace collar over sculpted sweetheart bust line, tight boned waist and sweeping skirt'),
    ('vamp_02', '🍷 Кровавый шёлк', 'dark wine-crimson bias-cut silk maxi dress with thin off-shoulder lace straps, tight contoured waist and delicate thigh slit'),
    ('vamp_03', '🖤 Кружевное боди', 'opaque velvet-panelled gothic corset bodysuit with sheer floral Chantilly lace long sleeves, paired with flowing pleated black tulle midi skirt'),
    ('vamp_04', '🤍 Викторианская рубаха', 'modest ivory vintage cotton nightgown with ruffled lace collar and delicate pearl buttons slightly undone at collarbone, ribbon tied softly beneath bust'),
    ('vamp_05', '💜 Сливовый корсет', 'deep plum brocade boned underbust corset layered cleanly over sleek off-shoulder black jersey midi dress shaping dramatic hourglass curve'),
    ('vamp_06', '❤️ Рубиновая баронесса', 'rich oxblood satin ball gown with fitted square neckline framing pale smooth collarbones, delicate black lace trim and fitted long sleeves'),
    ('vamp_07', '🩶 Дымчатый тюль', 'charcoal-grey layered sheer tulle gothic dress over opaque fitted slate silk bodice, delicate velvet choker and slender waist tie'),
    ('vamp_08', '🖤 Кружевной кейп', 'regal jet-black floor-length sheath gown with delicate sheer lace capelet draped across bare shoulders and fastened with antique silver cameo'),
    ('vamp_09', '🖤 Кожаный корсет', 'structured matte-black embossed leather gothic corset over delicate sheer dotted-lace puff-sleeve blouse and sweeping tailored wool skirt'),
    ('vamp_10', '🤍 Призрачный шёлк', 'alabaster-ivory flowing vintage silk gown with wide draped lace bell sleeves, tightly cinched antique silver waist belt and soft neckline drape'),
    ('vamp_11', '🍷 Бордовый пеньюар', 'floor-length translucent burgundy velvet-trimmed silk dressing robe tied delicately at waist over opaque dark satin camisole slip'),
    ('vamp_12', '🖤 Разрез графини', 'sleek midnight-black crepe evening gown featuring modest long sleeves, sculpted waist seams and poised high thigh slit revealing stocking hint'),
    ('vamp_13', '💚 Лесной нуар', 'deep raven-emerald velvet medieval-gothic gown laced neatly down center torso with fine dark silk cord, sweeping fitted silhouette'),
    ('vamp_14', '🖤 Платье с чокером', 'dark matte-jersey form-fitting gothic midi dress with integrated thin velvet neckband, subtle chest keyhole and contoured sleeves'),
    ('vamp_15', '💙 Полночный сапфир', 'very dark indigo brocade fitted Victorian gown with delicate lace stomacher panel and sculpted off-shoulder puff sleeves'),
    ('vamp_16', '🩶 Серебряный гипюр', 'black sculpted satin bodice draped delicately with antique silver floral lace overlay, modest neck, crisp fitted hourglass shape'),
    ('vamp_17', '❤️ Шёлк и перчатки', 'deep garnet sleek halter evening dress showing smooth bare shoulders, paired with graceful sheer black lace opera gloves'),
    ('vamp_18', '🖤 Бархатная макси', 'fitted charcoal ribbed sweetheart-neck knit top tucked neatly into sweeping high-waisted black velvet maxi skirt with rear lacing'),
    ('vamp_19', '💜 Паутинная вуаль', 'dusky-mauve velvet slip dress veiled softly with translucent black embroidered lace shawl slipping casually off one shoulder'),
    ('vamp_20', '👑 Королева замка', 'majestic midnight-black velvet and crimson-lined gothic couture gown, high sculpted collar framing bare collarbone, boned waist, sweeping regal hem'),
)

_ASIA = (
    ('asia_01', '🌸 Розовое кимоно', 'soft blush-pink floral silk kimono draped modestly with gently lowered back collar revealing nape-line, tightly cinched crimson obi sash sculpting waist'),
    ('asia_02', '❤️ Алый ципао', 'classic deep crimson brocade cheongsam qipao midi dress with modest mandarin collar, subtle keyhole chest cutout, tight waist tailoring and poised thigh slit'),
    ('asia_03', '🤍 Белое ханьфу', 'airy ivory layered silk hanfu gown with crisp crossed collar revealing smooth collarbone edge, delicate cinched high waist ribbon and flowing translucent sleeves'),
    ('asia_04', '💚 Нефритовый чонсам', 'sleek emerald-jade silk qipao dress contouring hourglass waist and hips naturally, delicate frog-button closures, graceful mid-thigh side slit'),
    ('asia_05', '🖤 Кимоно с журавлями', 'glossy midnight-black silk kimono featuring delicate gold crane embroidery, wide gold-threaded obi belt hugging narrow waist, effortless drape'),
    ('asia_06', '💙 Индиго шибори', 'deep indigo patterned silk kimono dress with crisp tucked lapel, snug sculpted waist obi and graceful slightly parted hem while moving'),
    ('asia_07', '💜 Лавандовое ханьфу', 'muted lavender sheer chiffon outer robe draped over opaque violet satin bust-tied traditional dress, airy sleeves revealing graceful wrists'),
    ('asia_08', '✨ Золотой ципао', 'warm champagne-gold embroidered satin cheongsam hugging slender silhouette tightly, pearl-edged modest high collar and neat curved slit'),
    ('asia_09', '🤍 Шёлковое хаори', 'soft pearl-white lightweight silk yukata robe wrapped loosely at waist with wide ivory sash, subtly relaxed collar showing smooth neck and collarbone'),
    ('asia_10', '🍷 Бордовое кружево', 'deep burgundy velvet qipao dress accented with delicate sheer black lace shoulders and sleeves, tailored hourglass contour and slender slit'),
    ('asia_11', '🩵 Бирюзовый сет', 'airy pale turquoise silk wrap blouse showing bare collarbone paired with high-waisted flowing pleated silk skirt cinched snugly at waist'),
    ('asia_12', '🖤 Полуночное ханьфу', 'charcoal-black translucent outer silk jacket layered gently over fitted crimson chest-wrap ruqun dress with flowing embroidered waist ribbons'),
    ('asia_13', '🌸 Сакура с плеча', 'modern soft-pink satin floral yukata-inspired dress styled modestly off one smooth shoulder with wide sculpted sash belt at narrow waist'),
    ('asia_14', '🤎 Бронзовый атлас', 'warm tea-brown bias-cut satin cheongsam with delicate gold piping along neckline and thigh slit, smooth curve-hugging minimalist elegance'),
    ('asia_15', '❤️ Оби и кружево', 'ivory delicate floral lace modern inner blouse paired gracefully under wide structured scarlet satin obi corset and flowing sleek black silk skirt'),
    ('asia_16', '💚 Бамбуковая вуаль', 'sage-green layered silk hanfu with crisp flowing outer cape, modest V-cross bodice accentuating narrow waist and soft silk movement'),
    ('asia_17', '💙 Ночная волна', 'deep Prussian-blue satin evening qipao with delicately structured sleeveless cut framing shoulders and back, classic mandarin collar, subtle slit'),
    ('asia_18', '🩷 Персиковая органза', 'delicate peach translucent organza kimono jacket worn lightly tied over fitted champagne silk slip dress highlighting smooth feminine lines'),
    ('asia_19', '🤍 Невеста династии', 'luminous ivory silk cheongsam enriched with subtle silver floral lace along sculpted waist, sheer long sleeves and delicate keyhole neckline'),
    ('asia_20', '👑 Императорский шёлк', 'regal crimson-and-gold brocade imperial silk gown combining fitted contoured qipao torso, sculpted gold obi belt and sweeping layered outer sleeves'),
)

_WORLD_ROWS = {
    'medieval': _MEDIEVAL,
    'new_world_colonies': _NEW_WORLD,
    'cyberpunk': _CYBERPUNK,
    'scifi_space': _SCIFI,
    'vampire_gothic': _VAMPIRE,
    'oriental_asia': _ASIA,
}


def _price(oid: str) -> int:
    """V3.116.25 (owner: «все 180 платные, от 150 до 500»): a FIXED price per outfit, varied but stable across
    deploys (crc32, not hash()) — 150, 160 … 500."""
    return 150 + (zlib.crc32(oid.encode()) % 36) * 10


def _item(oid, category, label, prompt, *, price=0, world_id=None):
    return {
        'id': oid,
        'category': category,
        'world_id': world_id,
        'button_label': label,
        'price_peaches': int(price or _price(oid)),
        'paid_only': True,   # V3.116.25: every outfit is bought with paid peaches (scene auto-looks stay free)
        'modest_sensual': category == 'world',
        'prompt_en': prompt,
    }


def _build() -> dict[str, dict]:
    # V3.116.33: +25 per group with plain names (data.wardrobe_more), and plain names for the vague old titles
    from data import wardrobe_more as _more
    from data import nationalities as _nat
    out: dict[str, dict] = {}
    for oid, label, prompt in _BASE + _more.BASE_MORE:
        out[oid] = _item(oid, 'base', _more.plain_label(oid, label), prompt)
    for oid, label, prompt in _LINGERIE + _more.LINGERIE_MORE:
        out[oid] = _item(oid, 'lingerie', _more.plain_label(oid, label), prompt)
    for oid, label, price, prompt in _SHOP + _more.SHOP_MORE:
        out[oid] = _item(oid, 'shop', _more.plain_label(oid, label), prompt, price=price)
    for wid, rows in _WORLD_ROWS.items():
        for oid, label, prompt in rows:
            out[oid] = _item(oid, "world", _more.plain_label(oid, label), prompt, world_id=wid)
    # V3.116.75: «национальные костюмы» — four looks of her nation (item 'nation' = whose they are)
    for oid, label, prompt, code in _nat.costume_rows():
        out[oid] = dict(_item(oid, 'nat', label, prompt), nation=code)
    return out


# id -> item. Insertion order = display order.
WARDROBE_CATALOG: dict[str, dict] = _build()

CATEGORIES = ('base', 'lingerie', 'shop', 'world', 'nat')

# V3.116.75 (owner: «инвентарь 2 вариант»): a bought look is hers alone at its price, or everyone's at ×2.5
ALL_PRICE_FACTOR = 2.5


def price_all(price: int) -> int:
    """«Всем» for a «Ей» price, rounded to 10 (200 → 500)."""
    return int(int(price) * ALL_PRICE_FACTOR / 10 + 0.5) * 10

# Story unlocks for the New World (place slug -> outfits opened there).
NEW_WORLD_PLACE_UNLOCKS = {
    'havana_tavern': ('nw_01', 'nw_02'),
    'governor_hacienda': ('nw_01', 'nw_02'),
    'tortuga_port': ('nw_05', 'nw_14'),
    'curacao_harbor': ('nw_07', 'nw_09'),
    'french_mansion': ('nw_10', 'nw_11'),
    'florida_tribe': ('nw_16', 'nw_17'),
}
NEW_WORLD_FINAL_CHAPTER = 6
NEW_WORLD_FINAL_UNLOCK = ('nw_20',)


def get(outfit_id: str | None) -> dict | None:
    if not outfit_id:
        return None
    return WARDROBE_CATALOG.get(str(outfit_id))


def items(category: str, world_id: str | None = None) -> list[dict]:
    return [
        it for it in WARDROBE_CATALOG.values()
        if it['category'] == category and (category != 'world' or it['world_id'] == world_id)
    ]


def is_free(outfit_id: str) -> bool:
    it = get(outfit_id)
    return bool(it) and int(it['price_peaches']) == 0 and not it['paid_only']


def label_ru(outfit_id: str | None) -> str:
    """Button label without the leading emoji (for captions and the chat prompt)."""
    it = get(outfit_id)
    if not it:
        return ''
    lab = it['button_label']
    head, _, tail = lab.partition(' ')
    return tail if tail and not head[:1].isalnum() else lab

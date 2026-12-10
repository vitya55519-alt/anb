"""My World: hairstyles, wardrobe buttons, photo scenes, gifts and the prompt scrubber (adult characters only)."""
from __future__ import annotations

import random
import re

HAIRSTYLES: dict[str, list[str]] = {
    'ottoman': ['long dark glossy hair under a gold diadem with emeralds, loose waves', 'long braided hair woven with gold coins and pearls'],
    'medieval': ['long loose wavy hair with medieval braids', 'half-up braided hair with ribbons'],
    'dark_fantasy': ['long flowing ethereal waves with thin braids and silver hair ornaments'],
    'space': ['sleek high ponytail', 'futuristic styled hair'],
    'cyberpunk': ['edgy cyberpunk styled hair with subtle neon highlights'],
    'pirates': ['wild windswept wavy hair with messy braids and bandana'],
    'zombie': ['messy sexy high ponytail with loose strands', 'two loose low braids with face-framing strands',
               'tousled wavy hair under a backwards cap', 'half-up messy bun with a bandana headband',
               'long loose windswept hair tucked behind one ear', 'sleek low ponytail with a few loose strands'],
    'japan': ['traditional Japanese updo pinned with ornate kanzashi hairpins and loose strands'],
}

# (emoji, ru, en, price in peaches, outfit prompt)
WARDROBE: dict[str, list[tuple]] = {
    'ottoman': [
        ('🧥', 'Бархатный кафтан и шаровары', 'Velvet kaftan', 350, 'open velvet Ottoman kaftan with gold embroidery over a fitted corset and sheer silk harem trousers, gold jewelry, no coat, no bag'),
        ('💃', 'Платье наложницы с поясом из монет', 'Concubine gown', 400, 'sheer chiffon Ottoman concubine gown with a plunging neckline and a belt of gold coins, gold bracelets, no coat, no bag'),
        ('💎', 'Лиф с изумрудами и вуаль', 'Emerald bodice', 450, 'gold-embroidered bodice with emeralds, a sheer veil on the hips, gold body chains, bare midriff, no coat, no bag'),
        ('♨️', 'Шёлковое полотно хаммама', 'Hammam silk', 500, 'a thin wet silk hammam cloth wrapped around the damp body, many gold bracelets, steam, no coat, no bag'),
    ],
    'medieval': [
        ('👗', 'Бархатное платье с корсетом', 'Velvet corset dress', 300, 'revealing medieval burgundy velvet dress with tight laced corset, deep plunging cleavage, off-shoulder sleeves, high slit, medieval leather boots, no coat, no bag'),
        ('🤍', 'Тонкая льняная сорочка', 'Thin linen chemise', 400, 'thin semi-sheer off-shoulder medieval linen chemise, low neckline showing cleavage, barefoot, candlelit stone room, no coat, no bag'),
        ('👑', 'Наряд королевы с декольте', "Queen's gown", 500, 'luxurious revealing medieval queen gown, gold embroidered tight corset bodice, deep cleavage, open shoulders, royal jewelry, no coat, no bag'),
        ('🍺', 'Корсет трактирщицы', "Tavern maid's corset", 350, 'tight laced medieval tavern wench corset over low-cut white blouse pushed off shoulders, deep cleavage, short layered skirt, no coat, no bag'),
        ('🌙', 'Шёлковая накидка на голое тело', 'Silk cloak over bare skin', 450, 'a loose silk royal cloak worn open over bare skin, deep neckline, bare legs, gold clasp at the neck, candlelit bedchamber, no coat, no bag'),
        ('🛁', 'Тонкое платье после купальни', 'Thin dress after the bath', 400, 'thin damp linen dress clinging to the body after a bath, deep neckline, bare shoulders, loose wet hair, barefoot, no coat, no bag'),
        ('🐎', 'Дорожная туника с поясом', 'Travelling tunic and belt', 300, 'short fitted medieval travelling tunic with a deep laced neckline and a wide belt, tight leggings, tall leather boots, no coat, no bag'),
        ('🍷', 'Расшнурованный корсет и бокал', 'Unlaced corset', 450, 'half-unlaced burgundy medieval corset with deep cleavage over a loose silk shirt falling off the shoulders, short skirt with a high slit, no coat, no bag'),
        ('🌿', 'Летнее платье со спущенными плечами', 'Summer off-shoulder dress', 300, 'light summer medieval linen dress sliding off both shoulders with a low laced neckline, bare ankles, sandals, no coat, no bag'),
    ],
    'dark_fantasy': [
        ('🧝‍♀️', 'Шёлковое платье эльфийки', "Elf's silk dress", 350, 'revealing flowing silk elven dress with plunging neckline, deep cleavage, open back and a high leg slit, bare shoulders, no coat, no bag'),
        ('⚔️', 'Откровенная кожаная броня', 'Revealing leather armor', 450, 'revealing fitted fantasy leather armor with deep plunging neckline, cleavage, bare midriff and exposed thighs, no coat, no bag'),
        ('🔮', 'Полупрозрачная мантия мага', "Sheer mage's robe", 400, 'sheer enchanted mage robe with glowing runes, open at the front down to the waist, deep cleavage, bare shoulders and a high slit, no coat, no bag'),
        ('🌑', 'Платье ведьмы с разрезом', 'Witch dress with a slit', 400, 'fitted black velvet witch dress with a deep plunging neckline and a thigh-high slit, silver moon pendant, no coat, no bag'),
        ('🐺', 'Шкуры и кожаный лиф', 'Furs and leather bodice', 400, 'tight leather bodice with deep cleavage and soft fur wraps on the shoulders and hips, bare midriff, laced boots, no coat, no bag'),
        ('🧙\u200d♀️', 'Эльфийская накидка', 'Elven mantle', 350, 'sheer silver elven mantle open at the front over a fitted pale-green dress with a plunging neckline, bare shoulders, no coat, no bag'),
        ('🕯', 'Ритуальное облачение', 'Ritual vestments', 450, 'revealing ritual vestments of black silk with gold runes, open sides, deep cleavage, bare legs, no coat, no bag'),
        ('🏹', 'Наряд лучницы', 'Archer outfit', 300, 'tight green archer corset with a deep neckline, short leather skirt, bracers and thigh-high boots, quiver on the back, no coat, no bag'),
    ],
    'space': [
        ('👩‍🚀', 'Обтягивающий скафандр', 'Skin-tight spacesuit', 350, 'tight glossy white sci-fi spacesuit unzipped low at the chest showing cleavage, off the shoulders, high-cut hips, no coat, no bag'),
        ('✨', 'Серебристый кибер-комбинезон', 'Silver cyber jumpsuit', 450, 'silver metallic futuristic jumpsuit with deep plunging neckline, side and waist cut-outs, bare shoulders, high-cut hips, no coat, no bag'),
        ('🛸', 'Лёгкий костюм для каюты', 'Light cabin outfit', 300, 'light soft futuristic lounge set with a very low neckline showing cleavage, bare midriff and short shorts, no coat, no bag'),
        ('🚀', 'Форма капитана нараспашку', 'Captain uniform, open', 350, 'fitted futuristic captain uniform jacket worn open with a deep neckline and a very short skirt, thigh-high boots, no coat, no bag'),
        ('🌌', 'Лёгкий халат из голографической ткани', 'Holographic robe', 450, 'sheer holographic fabric robe loosely tied at the waist, deep cleavage, bare legs, no coat, no bag'),
        ('🪐', 'Облегающий комбинезон механика', 'Mechanic jumpsuit', 300, 'tight grey mechanic jumpsuit unzipped to the navel with rolled sleeves, tool belt, boots, no coat, no bag'),
        ('💫', 'Платье для приёма на станции', 'Station reception dress', 400, 'futuristic silver gown with an open back, plunging neckline and a high thigh slit, glowing accents, no coat, no bag'),
        ('🛰', 'Невесомый шёлковый топ и шорты', 'Zero-g silk set', 300, 'light flowing silk crop top with a low neckline and short shorts, bare midriff, bare legs, no coat, no bag'),
    ],
    'cyberpunk': [
        ('⚡', 'Неоновый латексный кэтсьют', 'Neon latex catsuit', 450, 'neon-trimmed glossy catsuit unzipped deep at the chest showing cleavage, tight and revealing, high-cut hips, no coat, no bag'),
        ('🕶', 'Кожаная куртка и мини-топ', 'Leather jacket and mini top', 350, 'short cropped leather jacket falling off the shoulders over a tight low-cut mini top, deep cleavage, bare midriff, micro skirt, no bag'),
        ('💎', 'Прозрачный сетчатый боди', 'Sheer mesh bodysuit', 400, 'sheer mesh bodysuit with neon lines, plunging neckline, cleavage, high-cut hips, revealing, no coat, no bag'),
        ('🌃', 'Неоновое мини-платье', 'Neon mini dress', 400, 'tight neon-lit mini dress with a deep neckline and side cut-outs, thigh-high platform boots, no coat, no bag'),
        ('🚗', 'Кожаный комбинезон на молнии', 'Leather zip jumpsuit', 350, 'tight black leather jumpsuit unzipped deep at the chest, silver zipper details, platform boots, no coat, no bag'),
        ('💻', 'Худи-кроп и мини-юбка хакера', 'Hacker crop hoodie', 300, 'cropped neon hoodie slipping off one shoulder over a tight top, tiny pleated skirt, thigh-high socks, no coat, no bag'),
        ('🍸', 'Блестящее платье из бара', 'Bar sequin dress', 400, 'glittering sequin mini dress with a plunging neckline and open back, high heels, no coat, no bag'),
        ('🔮', 'Голографический топ и шорты', 'Holo top and shorts', 350, 'holographic bralette-style top with deep cleavage under an open translucent jacket, tiny shorts, platform boots, no bag'),
    ],
    'pirates': [
        ('🏴‍☠️', 'Корсет и рваная рубашка', 'Corset and torn shirt', 350, 'tight leather corset over a torn open white pirate shirt pushed off the shoulders, deep cleavage, short skirt, boots, no coat, no bag'),
        ('🏝', 'Тропическая накидка', 'Tropical wrap', 300, 'light tropical silk wrap loosely tied at the hip with a low bikini top, deep cleavage, bare midriff, high slit, barefoot, no coat, no bag'),
        ('⚓', 'Мундир капитана на голое тело', "Captain's coat, nothing under", 450, "a captain's naval coat worn open over bare skin with a sash, deep cleavage, bare midriff, thigh-high boots, no bag"),
        ('🌊', 'Мокрая белая рубашка', 'Wet white shirt', 400, 'wet white pirate shirt clinging to the body and unlaced to the navel, short skirt, bare legs, barefoot, no coat, no bag'),
        ('🗺', 'Наряд штурмана', 'Navigator outfit', 300, 'fitted navigator vest with a deep neckline over a white shirt tied under the chest, tight breeches, tall boots, no coat, no bag'),
        ('💎', 'Платье знатной пленницы', 'Noble captive gown', 450, 'torn silk noblewoman gown with a deep neckline and off-shoulder sleeves, high slit, gold jewelry, no coat, no bag'),
        ('🍺', 'Костюм таверны', 'Tavern costume', 300, 'low-cut laced tavern bodice with puffed sleeves pushed off the shoulders, short ruffled skirt, boots, no coat, no bag'),
        ('🦜', 'Красная шёлковая блуза и пояс', 'Red silk blouse and sash', 350, 'red silk pirate blouse unbuttoned low with a wide sash, tight breeches, thigh-high boots, no coat, no bag'),
    ],
    'zombie': [
        ('🔫', 'Рваный кроп-топ и шорты', 'Ripped crop top and shorts', 300, 'a tiny tight ripped crop top barely covering her bust with deep cleavage, micro denim shorts high on the hips, thigh holster, combat boots, no coat, no bag'),
        ('🥾', 'Тактический костюм в обтяжку', 'Tight tactical suit', 400, 'a skin-tight black tactical catsuit unzipped to the navel showing deep cleavage, utility belt low on the hips, combat boots, no coat, no bag'),
        ('🔥', 'Кожаная портупея и майка', 'Leather harness and tank', 450, 'a tight cropped white tank with a plunging neckline under a leather chest harness, bare midriff, tiny shorts, thigh holster, no coat, no bag'),
        ('🚗', 'Кожанка на голое тело', 'Biker jacket over bare skin', 350, 'a fitted leather biker jacket zipped only at the waist over bare skin with deep cleavage, micro shorts, boots, no bag'),
        ('🛒', 'Рубашка на голое тело', 'Shirt over bare skin', 400, "an oversized men's flannel shirt worn alone, unbuttoned low and slipping off one shoulder, bare thighs, survival boots, no coat, no bag"),
        ('🏚', 'Бодик выживальщицы', 'Survival bodysuit', 400, 'a skin-tight high-cut dark bodysuit with the zipper open to the sternum, bare legs, utility belt, boots, no coat, no bag'),
        ('🎒', 'Рваные шорты и топ-бандо', 'Ripped shorts and bandeau', 300, 'a tight strapless bandeau top, bare shoulders and midriff, ripped denim micro shorts riding high, belt with holster, boots, no coat, no bag'),
        ('🩹', 'Только плед', 'Only a blanket', 350, 'only a soft tartan blanket wrapped low around her body like a short dress, bare shoulders and long bare legs, candlelit shelter, no coat, no bag'),
    ],
    'japan': [
        ('👘', 'Шёлковое кимоно (приспущенное)', 'Silk kimono (slipping)', 350, 'silk kimono slipping off the shoulders with a deep open neckline showing cleavage, tied loosely with an obi, high slit, no coat, no bag'),
        ('🌸', 'Короткая юката', 'Short yukata', 300, 'short floral yukata loosely tied, open neckline showing cleavage, bare shoulders and thighs, no coat, no bag'),
        ('🌙', 'Прозрачный шёлковый халат', 'Sheer silk robe', 450, 'sheer silk robe loosely belted and open at the chest, deep cleavage, bare shoulders, no coat, no bag'),
        ('🏮', 'Юката с глубоким вырезом', 'Deep-neck yukata', 350, 'short silk yukata with a deep neckline, loosely tied obi, bare legs, geta sandals, no coat, no bag'),
        ('🌸', 'Кимоно с цветами сакуры', 'Sakura kimono', 400, 'pale pink silk kimono with sakura blossoms slipping off both shoulders, loose obi, tabi socks, no coat, no bag'),
        ('🍵', 'Наряд чайной церемонии', 'Tea ceremony outfit', 300, 'fitted silk kimono with a loosened collar showing the collarbone and cleavage, slit at the thigh, no coat, no bag'),
        ('🎋', 'Мико: белый верх и красные хакама', 'Miko outfit', 350, 'miko shrine maiden outfit: white kimono top open at the chest and short red hakama skirt, bare legs, tabi socks, no coat, no bag'),
        ('🌙', 'Лунная накидка', 'Moonlit haori', 450, 'sheer silk haori worn open over bare skin, loose obi, deep neckline, bare legs, moonlit terrace, no coat, no bag'),
    ],
}
# V3.96.0: outfits that open with a story chapter (my_world.CHAPTERS): (chapter 1-based, emoji, ru, en, price, prompt)
CHAPTER_WARDROBE: dict[str, list[tuple]] = {
    'zombie': [
        (2, '👗', 'Платье из мёртвого ТЦ', 'Dress from the dead mall', 400, 'a skin-tight little black mini dress from the dead mall with a plunging neckline and a high hem, bare shoulders, survival boots, thigh holster, no coat, no bag'),
        (2, '💊', 'Белый халат из аптеки', 'Pharmacy white coat', 350, "a very short white pharmacist coat worn open over a tiny tight low-cut crop top, micro shorts, bare legs, boots, no bag"),
        (3, '📻', 'Военная куртка радистки', "Radio operator's jacket", 400, 'an oversized military jacket falling off her shoulders over a tiny olive crop top with deep cleavage, micro cargo shorts, dog tags, boots, no bag'),
        (3, '🧥', 'Огромный свитер на голое тело', 'Huge sweater over bare skin', 350, 'a huge soft knit sweater worn alone as a very short dress, slipping off one bare shoulder, bare thighs, thick wool socks, no coat, no bag'),
        (4, '🏨', 'Рубашка из мотеля', 'Motel shirt', 400, "his white men's shirt worn alone, unbuttoned to the navel, sleeves rolled, bare thighs, neon light on her skin, no coat, no bag"),
        (4, '🛻', 'Комбинезон механика', "Mechanic's overalls", 400, 'short denim overall shorts with one strap down over a tight wet white tank top with deep cleavage, bare legs, work boots, no coat, no bag'),
        (5, '🎖', 'Камуфляж с блокпоста', 'Checkpoint camo', 450, 'a tiny camouflage top tied under her bust, deep cleavage, camo micro skirt, tactical belt low on the hips, boots, dog tags, no coat, no bag'),
        (5, '🪖', 'Майка и жетоны', 'Tank top and dog tags', 450, 'a tight cropped khaki army tank with deep cleavage, dog tags between her breasts, cargo pants slung very low on the hips, boots, no coat, no bag'),
        (6, '🌾', 'Сарафан с фермы', 'Farm sundress', 500, 'a short light floral sundress with thin straps and a low neckline, hem high on the thigh, cowboy boots, warm sunset light, no coat, no bag'),
        (6, '🤠', 'Клетчатая рубашка и шорты', 'Plaid shirt and shorts', 500, 'a red plaid shirt open and knotted under her bust showing deep cleavage, tiny denim cut-offs, cowboy boots and hat, no coat, no bag'),
    ],
}
CUSTOM_PRICES = (300, 350, 400, 450, 300, 350, 400, 450, 500, 500)

# Dressed-scene outfits by relationship level, 3 tiers x 3 looks per world (levels 1-3 / 4-6 / 7-10).
# Every look stays in the clothes of the world and never names underwear: bra and lingerie belong to the
# private scenes, the lingerie menu, Undress and the user's own request.
OUTFIT_TIERS: dict[str, list[list[str]]] = {
    'ottoman': [
        ['a velvet Ottoman kaftan with gold embroidery over a corset and silk harem trousers, gold diadem',
         'a crimson brocade kaftan with pearl buttons over a silk shirt and wide trousers, a gold headpiece',
         'an emerald silk entari robe with a jeweled belt over silk trousers, a sheer veil on the hair',
         'a sapphire velvet gown with long open sleeves and gold embroidery, a ruby necklace'],
        ['a sheer chiffon concubine gown with a deep neckline and a belt of gold coins, gold bracelets',
         'a rose silk gown with a low neckline and a corset of gold thread, pearl earrings',
         'a lilac chiffon dress with slit sleeves and a coin belt, a gold diadem with emeralds',
         'a white silk gown embroidered with gold tulips, a sheer veil and gold bangles'],
        ['a gold-embroidered emerald bodice, a sheer hip veil and gold belly chains, bare midriff',
         'a ruby beaded dance bodice with a low-slung chiffon skirt and gold coin chains',
         'a turquoise silk bodice with pearl fringe, sheer harem trousers and anklets',
         'a black and gold embroidered bodice, a sheer hip scarf with coins and many bracelets'],
    ],
    'medieval': [
        ['fitted dark green velvet bodice dress with long sleeves and a modest laced neckline, leather belt, soft leather boots',
         'fitted burgundy riding jacket over a cream linen blouse with open collar, tight brown breeches, tall leather boots',
         'long fitted blue wool gown with a laced front and a leather belt with a small dagger, fur-trimmed cloak'],
        ['tight laced corset bodice over a low-cut white linen blouse showing cleavage, layered skirt, leather boots',
         'off-shoulder burgundy velvet dress with a fitted waist and a deep neckline, gold belt, leather boots',
         'tavern-style tight leather vest over an unlaced linen blouse tied under the chest, short layered skirt, boots'],
        ['revealing tight corset with deep cleavage and off-shoulder sleeves, high-slit velvet skirt, thigh-high leather boots',
         'sheer-sleeved low-cut gown with a plunging neckline and an open back, gold chain belt, high slit',
         'unlaced bodice slipping off the shoulders over a loose linen shirt, short skirt with a high slit, bare legs and boots'],
    ],
    'dark_fantasy': [
        ['fitted black leather ranger jacket over a dark tunic, tight dark trousers, tall boots, silver clasps',
         'fitted dark hooded cloak over a long-sleeve embroidered tunic, belted at the waist, leather leggings and boots',
         'long fitted deep-purple velvet dress with high collar and long sleeves, silver brooch, leather gloves'],
        ['tight black corset top with silver filigree showing cleavage, fitted leather skirt, boots',
         'off-shoulder dark green elven dress with a plunging neckline and a leg slit, thin braided belt',
         'fitted leather armor top with a deep neckline and bare shoulders, tight leggings, bracers, boots'],
        ['revealing sorceress dress with plunging neckline to the waist, high thigh slit, silver chains, bare shoulders',
         'sheer enchanted robe open at the front over a fitted dark leather bodice and short skirt, thigh-high boots',
         'tight low-cut ethereal gown with an open back and deep cleavage, glowing rune jewelry, high slit'],
    ],
    'space': [
        ['fitted white-and-blue flight jacket over a black bodysuit top, tight dark flight trousers, magnetic boots',
         'fitted grey utility jumpsuit zipped to the collarbone with a crew badge, belt with tools, boots',
         'fitted long-sleeve navy ship-officer uniform with top buttons open, tight trousers, polished boots'],
        ['tight silver sleeveless flight top showing cleavage, fitted shorts-skirt, knee-high boots',
         'glossy white jumpsuit unzipped to the sternum, fitted waist, boots',
         'tight crop jacket over a low-cut futuristic top, high-waist fitted pants with glowing seams'],
        ['skin-tight white flight suit unzipped deep at the chest with bare midriff cut-outs, thigh-high boots',
         'revealing silver metallic jumpsuit with a plunging neckline and side cut-outs, high-cut hips',
         'open captain jacket worn over a tight low-cut bodysuit top, micro shorts, thigh-high boots'],
    ],
    'cyberpunk': [
        ['fitted black bomber jacket with neon piping over a dark tank top, tight dark trousers, platform boots',
         'fitted holographic windbreaker zipped up over a black top, cargo pants, sneakers',
         'fitted long dark coat with glowing collar over a turtleneck top, tight pants, boots'],
        ['tight neon-trimmed crop top showing cleavage, high-waist fitted pants, leather jacket off one shoulder',
         'short cropped jacket over a low-cut mesh-panel top, mini skirt with a chain belt, platform boots',
         'tight sleeveless zip top with neon lines, fitted shorts, thigh-high boots'],
        ['glossy bodysuit unzipped deep at the chest with neon lines, micro shorts, thigh-high platform boots',
         'revealing mesh-panel top with a plunging neckline and cut-outs, tiny leather skirt, harness straps',
         'open leather jacket over a tight low-cut crop top with deep cleavage, micro skirt with chains, boots'],
    ],
    'pirates': [
        ['fitted white pirate shirt with a laced collar and a leather vest, tight breeches, tall boots, sash',
         'fitted navy captain coat buttoned over a cream shirt, belt with a cutlass, breeches and boots',
         'long-sleeve striped sailor shirt with top laces open, tight dark trousers, bandana, boots'],
        ['tight leather corset over a loose white shirt with an open neckline showing cleavage, short skirt, boots',
         'knotted white shirt tied under the chest with a deep neckline, fitted breeches, wide leather belt, boots',
         'off-shoulder red pirate blouse with a laced low neckline, tight breeches and tall boots'],
        ['torn open pirate shirt slipping off the shoulders over a tight leather corset with deep cleavage, thigh-high boots',
         "captain's coat worn open with a deep plunging neckline and a gold sash, very short skirt, thigh-high boots",
         'tight laced leather bodice with a plunging neckline and an open back, micro skirt, boots and bandana'],
    ],
    'zombie': [
        ['fitted dark tactical jacket worn over a black tank top, tight cargo pants, combat boots',
         'fitted olive zip-up hoodie partially unzipped, dark denim jeans, tactical belt',
         'fitted long-sleeve survival henley shirt with the top buttons open, tight dark pants'],
        ['tight distressed tank top showing cleavage, short denim shorts, leather thigh holster, boots',
         'unbuttoned plaid flannel shirt tied at the waist over a tight crop top, fitted jeans',
         'tight sleeveless ribbed top, leather utility belt, mini cargo skirt, tactical boots'],
        ['tight slightly ripped crop top with deep cleavage, very short distressed denim shorts, leather harness',
         "oversized men's unbuttoned shirt slipping off one shoulder, bare legs, survival boots",
         'tight low-cut survival tank with an open zipper at the chest, micro denim shorts, boots'],
    ],
    'japan': [
        ['fitted dark kimono jacket haori over a plain yukata, tied obi, geta sandals',
         'long fitted silk kimono with a tidy obi and floral pattern, hair ornaments, tabi socks and sandals',
         'fitted hakama-style skirt with a white kimono top and a red sash, tabi socks and sandals'],
        ['silk kimono worn with a loosened collar showing the collarbone and a bit of cleavage, tied obi',
         'short floral yukata tied loosely with a deeper neckline, bare legs, geta sandals',
         'fitted kimono-style dress with a low neckline and a thigh slit, obi belt'],
        ['silk kimono slipping off both shoulders with a deep open neckline and a high slit, loosely tied obi',
         'sheer silk haori open over a tight low-cut kimono top and a very short wrapped skirt, bare legs',
         'short loosely tied yukata falling open at the chest, bare shoulders and thighs, loose obi'],
    ],
}
# the 4th look of every tier: 12 dressed looks per world (4 per tier)
_TIER_EXTRA = {
    'medieval': ['fitted emerald green velvet dress with a square neckline and long sleeves, gold belt, soft boots',
                 'light summer linen dress sliding off both shoulders with a low ribbon-laced neckline, bare ankles, sandals',
                 'thin semi-sheer off-shoulder linen chemise with a low neckline, barefoot, candlelit stone room'],
    'dark_fantasy': ['fitted midnight-blue velvet cloak dress with a high slit and long sleeves, silver clasp, tall boots',
                     'tight leather corset over a sheer black blouse with a plunging neckline, short dark skirt, boots',
                     'barely-there sheer silver-thread gown with deep cleavage and an open back, moonstone jewelry'],
    'space': ['fitted red engineer jumpsuit with rolled sleeves zipped to the collar, tool belt, magnetic boots',
              'tight metallic halter top with a deep neckline, short flight skirt, thigh-high boots',
              'unzipped chrome bodysuit with bare shoulders and side cut-outs, thin glowing belt, high boots'],
    'cyberpunk': ['fitted white techwear jacket with neon seams over a black top, tight pants, platform boots',
                  'cropped neon-pink jacket over a deep-neckline mesh top, tiny pleated skirt, platform boots',
                  'tight holographic bodysuit with plunging neckline and cut-outs, thigh-high boots, glowing choker'],
    'pirates': ['fitted pirate captain waistcoat over a white shirt with the collar open, tight breeches, tall boots, tricorn hat',
                'knotted striped shirt tied under the chest with a low neckline, short skirt, sash, boots',
                'wet white pirate shirt clinging and unlaced to the navel, short skirt, bare legs, sea-spray, barefoot'],
    'zombie': ['fitted leather biker jacket over a tight black tee, dark jeans, boots',
               'tight white tank top tied above the navel, short cargo shorts, tactical belt and boots',
               'oversized unbuttoned denim shirt over a tight low-cut tank, micro shorts, bare legs, boots'],
    'japan': ['fitted school-festival yukata with a neat obi and flower hairpin, geta sandals',
              'short silk kimono-dress with a loosened collar and a bare shoulder, obi belt, tabi socks',
              'sheer white under-kimono nagajuban loosely tied at the waist, open collar, bare legs'],
}
for _wid, _ex in _TIER_EXTRA.items():
    for _i, _t in enumerate(OUTFIT_TIERS.get(_wid, [])):
        if _i < len(_ex) and _ex[_i] not in _t:
            _t.append(_ex[_i])

TIER_BOUNDS = (3, 6)   # relationship level <=3 -> tier 0, <=6 -> tier 1, else tier 2


def tier_for_level(level: int) -> int:
    lv = int(level or 1)
    return 0 if lv <= TIER_BOUNDS[0] else (1 if lv <= TIER_BOUNDS[1] else 2)


_LAST_OUTFIT: dict = {}   # key -> the last 4 looks handed out
MEMO = 4


def pick_tier_outfit(world_id: str, level: int, key=None) -> str:
    """One dressed look for this level's tier; the last 4 looks handed out for ``key`` are skipped
    (when the tier has fewer fresh looks than that, only as many recent ones as still leave a choice)."""
    pool = (OUTFIT_TIERS.get(world_id) or [])
    if not pool:
        return ''
    opts = pool[tier_for_level(level)]
    recent = list(_LAST_OUTFIT.get(key) or [])
    fresh = opts
    for n in range(len(recent), 0, -1):
        cand = [o for o in opts if o not in recent[-n:]]
        if cand:
            fresh = cand
            break
    choice = random.choice(fresh)
    if key is not None:
        _LAST_OUTFIT[key] = (recent + [choice])[-MEMO:]
        if len(_LAST_OUTFIT) > 5000:
            _LAST_OUTFIT.clear()
    return choice


# (id, emoji, ru, en, private18, place prompt)
SCENES: dict[str, list[tuple]] = {
    'ottoman': [
        ('w_ot0', '🕌', 'Покои султана / Гарем', 'Sultan chambers / Harem', False, 'an Ottoman sultan harem chamber with marble arches, silk canopies, Persian carpets, embroidered cushions, candles and oil lamps'),
        ('w_ot1', '♨️', 'Мраморный хаммам', 'Marble hammam', True, 'a white carved marble Ottoman hammam with clouds of steam, copper bowls, water, light falling from the dome'),
        ('w_ot2', '🌊', 'Терраса у Босфора', 'Bosphorus terrace', False, 'an Ottoman palace terrace by the Bosphorus with marble columns, cypress trees, an oriental fountain, a view of the strait and minarets'),
        ('w_ot3', '🌙', 'Покои фаворитки ночью', 'Favourite chambers at night', True, "the Ottoman favourite's chambers at night with velvet divans, gold trays of pomegranates, sheer curtains, oil lamps"),
        ('w_ot4', '🌹', 'Дворцовый сад с розами', 'Palace rose garden', False, 'an Ottoman palace rose garden with a carved gazebo, blooming roses and oriental lanterns'),
    ],
    'medieval': [
        ('w_throne', '🏰', 'В тронном зале', 'In the throne room', False, 'a grand medieval throne room with torches and banners'),
        ('w_tavern', '🍺', 'В таверне', 'At the tavern', False, 'a warm medieval tavern with a stone fireplace and wooden tables'),
        ('w_balcony', '🌙', 'На балконе замка ночью', 'On the castle balcony at night', False, 'a stone castle balcony at night under the moon with torchlight below'),
        ('w_library', '📚', 'В тайной библиотеке', 'In the secret library', False, 'a secret candlelit medieval library with old books and scrolls'),
        ('w_stable', '🐎', 'В конюшне / на сеновале', 'In the stable / hayloft', False, 'a rustic medieval hayloft with golden hay and warm lantern light'),
        ('w_fireplace', '🔥', 'У камина в покоях (18+)', 'By the chamber fireplace (18+)', True, 'a castle bedchamber with a roaring fireplace and a canopy bed'),
        ('w_candles', '🤍', 'В одной сорочке при свечах (18+)', 'In a chemise by candlelight (18+)', True, 'a candlelit castle chamber, wearing only a thin linen chemise'),
        ('w_bath', '🛁', 'В деревянной купальне с паром (18+)', 'In the wooden steam bath (18+)', True, 'a medieval wooden bathing tub with rising steam and candles'),
        ('w_royalbed', '👑', 'На королевском ложе (18+)', 'On the royal bed (18+)', True, 'a royal canopy bed with velvet drapes and fur blankets'),
        ('w_wine', '🍷', 'С бокалом вина, корсет расшнурован (18+)', 'With wine, corset unlaced (18+)', True, 'a candlelit chamber, holding a goblet of wine, a laced corset loosened and slipping open'),
    ],
    'dark_fantasy': [
        ('w_forest', '🌲', 'В заколдованном лесу', 'In the enchanted forest', False, 'an enchanted glowing forest clearing'),
        ('w_tower', '🏰', 'В башне мага', "In the mage's tower", False, 'a mage tower library with glowing crystals'),
        ('w_altar', '🌙', 'У алтаря под луной', 'At the altar under the moon', False, 'an ancient stone altar under a huge moon with floating runes'),
        ('w_camp', '⚔️', 'В лагере у костра', 'At the campfire camp', False, 'a fantasy adventurers camp around a crackling campfire at night'),
        ('w_lake', '✨', 'В магическом озере (18+)', 'In the magic lake (18+)', True, 'a moonlit magical spring in a cave'),
        ('w_chamber', '🛏', 'В покоях эльфийки (18+)', "In the elf's chamber (18+)", True, 'an elven bedchamber with silk drapes and floating lights'),
        ('w_dungeon', '🕯', 'В подземелье при факелах (18+)', 'In the torchlit dungeon (18+)', True, 'a torchlit stone dungeon chamber with a fur-covered bed'),
        ('w_hearth', '🔥', 'На шкурах у очага (18+)', 'On furs by the hearth (18+)', True, 'thick fur rugs in front of a glowing stone hearth in a tower room'),
    ],
    'space': [
        ('w_bridge', '🚀', 'На капитанском мостике', 'On the captain bridge', False, 'a starship bridge with holographic screens'),
        ('w_window', '🌌', 'У иллюминатора в космос', 'By the porthole to space', False, 'a large starship porthole showing deep space and a glowing nebula'),
        ('w_planet', '🪐', 'На чужой планете', 'On an alien planet', False, 'an alien planet surface under two moons'),
        ('w_airlock', '🛸', 'В шлюзовой камере', 'In the airlock', False, 'a futuristic starship airlock with blue status lights'),
        ('w_cabin', '🛏', 'В каюте капитана (18+)', "In the captain's cabin (18+)", True, 'a cosy starship captain cabin with a window onto the stars'),
        ('w_shower', '🚿', 'В футуристичном душе (18+)', 'In the futuristic shower (18+)', True, 'a sleek futuristic starship shower with soft blue light and steam'),
        ('w_zerog', '✨', 'В невесомости (18+)', 'In zero gravity (18+)', True, 'floating weightless in a dim starship cabin, hair drifting, stars outside'),
        ('w_suit', '🔥', 'Расстёгнутый скафандр в отсеке (18+)', 'Unzipped spacesuit in the bay (18+)', True, 'a starship equipment bay, a white spacesuit unzipped down the front and slipping off'),
    ],
    'cyberpunk': [
        ('w_street', '🌃', 'На неоновой крыше', 'On a neon rooftop', False, 'a rainy neon-lit cyberpunk rooftop above the city'),
        ('w_bar', '🍸', 'В подпольном баре', 'In an underground bar', False, 'a neon cyberpunk underground bar'),
        ('w_flycar', '🚗', 'В летающем авто', 'In a flying car', False, 'inside a futuristic flying car above a neon megacity'),
        ('w_hacker', '💻', 'В логове хакера', "In the hacker's den", False, 'a cluttered neon hacker den with glowing screens and cables'),
        ('w_penthouse', '🏙', 'В пентхаусе с видом на неон (18+)', 'In the neon-view penthouse (18+)', True, 'a luxury cyberpunk penthouse above the neon city'),
        ('w_jacuzzi', '🛁', 'В джакузи с подсветкой (18+)', 'In the lit jacuzzi (18+)', True, 'a glowing neon-lit jacuzzi on a futuristic terrace at night'),
        ('w_neonlingerie', '⚡', 'В неоновом белье (18+)', 'In neon lingerie (18+)', True, 'a dark futuristic bedroom lit by neon strips, wearing glowing neon-trimmed mesh lingerie'),
        ('w_sofa', '🔥', 'На кожаном диване (18+)', 'On the leather sofa (18+)', True, 'a black leather sofa in a dim neon-lit loft'),
    ],
    'pirates': [
        ('w_deck', '⚓', 'На палубе корабля', 'On the ship deck', False, 'the deck of a wooden pirate ship at sunset'),
        ('w_island', '🏝', 'На диком пляже', 'On the wild beach', False, 'a tropical island beach with a campfire'),
        ('w_porttavern', '🍺', 'В портовой таверне', 'In the port tavern', False, 'a rowdy wooden pirate port tavern with barrels and lanterns'),
        ('w_maps', '🗺', 'В каюте с картами', 'In the chart cabin', False, 'a ship cabin covered in old maps with a brass compass and lantern'),
        ('w_captain', '🛏', 'В каюте капитана (18+)', "In the captain's cabin (18+)", True, "a pirate captain's cabin with maps and lanterns"),
        ('w_lagoon', '🌊', 'Купание в лагуне ночью (18+)', 'Night swim in the lagoon (18+)', True, 'a hidden tropical lagoon at night'),
        ('w_hammock', '🔥', 'В гамаке при фонаре (18+)', 'In the hammock by lantern (18+)', True, 'a rope hammock under a swaying ship lantern in a warm dim cabin'),
        ('w_chest', '💎', 'На сундуке с золотом (18+)', 'On the treasure chest (18+)', True, 'sitting on an open treasure chest full of gold coins in a lantern-lit cave'),
    ],
    'zombie': [
        ('w_barricade', '🏚', 'В забаррикадированном убежище', 'In the barricaded shelter', False, 'a barricaded window in an abandoned building'),
        ('w_mall', '🛒', 'В заброшенном ТЦ', 'In the abandoned mall', False, 'an abandoned shopping mall with fallen light'),
        ('w_roof', '🌇', 'На крыше на закате', 'On the roof at sunset', False, 'a rooftop at sunset over a quiet ruined city'),
        ('w_oldcar', '🚗', 'В старой машине', 'In an old car', False, 'inside a dusty old abandoned car on an empty road'),
        ('w_shelter', '🕯', 'На матрасе при свечах (18+)', 'On a mattress by candlelight (18+)', True, 'a safe candlelit shelter with a mattress and blankets'),
        ('w_showerz', '🚿', 'Импровизированный душ (18+)', 'Improvised shower (18+)', True, 'an improvised bucket shower in a ruined bathroom with soft light'),
        ('w_barrel', '🔥', 'У бочки с огнём, рваный топ (18+)', 'By the fire barrel, torn top (18+)', True, 'beside a burning oil barrel in a dark ruin, wearing a torn tight top'),
        ('w_bunker', '🛏', 'В скрытой комнате бункера (18+)', 'In the hidden bunker room (18+)', True, 'a hidden bunker room with a bed and a dim lamp'),
        ('w_gas', '⛽', 'На заправке у пикапа', 'At the gas station by the pickup', False, 'an empty roadside gas station at golden hour, leaning on an old pickup truck'),
        ('w_metro', '🚇', 'В метро-убежище', 'In the metro shelter', False, 'an abandoned metro platform turned into a shelter with string lights'),
        ('w_motel', '🏨', 'В номере мотеля (18+)', 'In the motel room (18+)', True, 'a quiet motel room with one bed and a neon sign flickering outside'),
        ('w_farm', '🌾', 'На сеновале фермы (18+)', 'In the farm hayloft (18+)', True, 'a warm farmhouse hayloft in sunset light'),
    ],
    'japan': [
        ('w_garden', '🌸', 'В саду сакуры', 'In the sakura garden', False, 'a lantern-lit sakura garden'),
        ('w_castle', '🏯', 'На веранде замка', 'On the castle veranda', False, 'a wooden veranda of a feudal Japanese castle with paper screens'),
        ('w_street', '🏮', 'На ночной улице с фонарями', 'On a lantern-lit night street', False, 'a narrow old Japanese street at night lit by paper lanterns'),
        ('w_tea', '🍵', 'В чайной комнате', 'In the tea room', False, 'a quiet traditional Japanese tea room with tatami'),
        ('w_onsen', '♨️', 'В горячем источнике ночью (18+)', 'In the hot spring at night (18+)', True, 'a night hot spring onsen with steam and lanterns'),
        ('w_tatami', '🛏', 'На футоне при свечах (18+)', 'On the futon by candlelight (18+)', True, 'a tatami room with futon and paper lanterns'),
        ('w_screen', '👘', 'Приспущенное кимоно за ширмой (18+)', 'Slipping kimono behind the screen (18+)', True, 'behind a paper shoji screen, a silk kimono slipping off the shoulders'),
        ('w_moon', '🌙', 'В лунном свете на террасе (18+)', 'In moonlight on the terrace (18+)', True, 'a wooden Japanese terrace in bright moonlight'),
    ],
}

# gifts in a world: (id, emoji, ru, en, price)
WORLD_GIFTS = [
    ('w_wine', '🍷', 'Кубок вина', 'Goblet of wine', 50),
    ('w_flowers', '💐', 'Полевые цветы', 'Wildflowers', 30),
    ('w_jewel', '💍', 'Золотое украшение', 'Golden jewel', 150),
    ('w_scarf', '🧣', 'Шёлковый платок', 'Silk scarf', 75),
]

# modern words scrubbed from the prompt in a non-default world
_MODERN_SUBS: list[tuple[re.Pattern, str]] = [
    (re.compile(r'\b(?:fashion|clothing|clothes|latex)\s+designer\b', re.I), 'noblewoman'),
    (re.compile(r'\b(?:glossy\s+)?(?:black\s+)?(?:latex|vinyl|pvc)\b', re.I), 'fitted'),
    (re.compile(r'\b(?:skinny\s+|blue\s+)?(?:jeans|denim)\b', re.I), 'garment'),
    (re.compile(r'\b(?:hoodies?|jumpsuits?|sneakers|leggings|sweatpants|tracksuit|t-shirt|yoga pants|bikini|thong|lace bra|bralette|bra|lingerie|panties|pantyhose|nylon tights)\b', re.I), 'garment'),
    (re.compile(r'\b(?:wrist\s?watch|smartphone)\b', re.I), ''),
]
_DROP_LINES = ('WARDROBE:', 'HAIRSTYLE:', 'UNDER-CLOTHING REALISM:', 'STYLING DETAILS:',
               'PRIVATE PLACE OVERRIDE:', 'PLACE LOCK:', 'Location:')
_OUTFIT_LABEL = re.compile(r'^(?:lingerie|outfit|clothing|clothes|bra|set|top|bottom)\s*:', re.I)
_MODERN_WORD = re.compile(r'\b(?:lingerie|bralette|bra|thong|panties|g-string|garter|stockings|pantyhose|tights|latex|vinyl|pvc|'
                          r'jeans|denim|hoodie|sneakers|leggings|bikini|t-shirt|sweater|crop top|tank top|yoga pants)\b', re.I)
_HAIR_SHAPE = re.compile(r'\b(?:(?:long|short|sleek|straight|wavy|curly|glossy|silky|shoulder-length|layered)\s+)+'
                         r'(?=(?:[\w-]+\s+){0,3}hair\b)', re.I)


def hairstyle(world: dict | None) -> str:
    if not world:
        return ''
    if world.get('hairstyle'):
        return str(world['hairstyle'])
    pool = HAIRSTYLES.get(world.get('world_id') or '')
    return random.choice(pool) if pool else ''


def scrub_modern(text: str, *, keep_outfit: bool = False) -> str:
    """Drop modern wardrobe/hair-style lines and strip modern words, keeping face, eyes, figure and hair COLOUR."""
    out = []
    for line in (text or '').split('\n'):
        if line.startswith(_DROP_LINES):
            continue
        if _OUTFIT_LABEL.match(line) and _MODERN_WORD.search(line):
            continue   # a modern outfit line of the real-world template; the world outfit is added by photo_tags
        if not keep_outfit:
            for rx, rep in _MODERN_SUBS:
                line = rx.sub(rep, line)
        line = _HAIR_SHAPE.sub('', line)
        out.append(line)
    return '\n'.join(out)


def wardrobe_items(world: dict | None, lang: str = 'ru') -> list[dict]:
    if not world:
        return []
    wid = world.get('world_id')
    rows = []
    if wid == 'custom':
        for i, o in enumerate((world.get('outfits') or [])[:10]):
            rows.append({'id': f'w{i}', 'emoji': '👗', 'name': str(o)[:40].capitalize(), 'price': CUSTOM_PRICES[i], 'prompt': str(o)})
        return rows
    for i, (em, ru, en, price, pr) in enumerate(WARDROBE.get(wid, [])):
        rows.append({'id': f'w{i}', 'emoji': em, 'name': en if lang == 'en' else ru, 'price': price, 'prompt': pr})
    extra = CHAPTER_WARDROBE.get(wid) or []
    if extra:
        from services import my_world as _mw
        cur = _mw.chapter_of(world) + 1
        titles = _mw.CHAPTERS.get(wid) or []
        for i, (ch, em, ru, en, price, pr) in enumerate(extra):
            row = {'id': f'c{i}', 'emoji': em, 'name': en if lang == 'en' else ru, 'price': price, 'prompt': pr,
                   'chapter': ch, 'locked': ch > cur}
            if row['locked'] and ch <= len(titles):
                t = titles[ch - 1][2 if lang == 'en' else 1]
                row['unlock'] = f'Opens in chapter {ch} «{t}»' if lang == 'en' else f'Откроется в главе {ch} «{t}»'
            rows.append(row)
    return rows


def scene_items(world: dict | None, lang: str = 'ru') -> list[dict]:
    if not world:
        return []
    if world.get('world_id') == 'custom':
        # custom world: MiniMax scenes (ordinary first, then private); fall back to its plain locations
        sc = sorted(world.get('custom_scenes') or [], key=lambda x: bool(x.get('private')))
        if sc:
            return [{'id': f'w_c{i}', 'emoji': '', 'name': x['label'], 'private': bool(x.get('private')), 'prompt': x['prompt']}
                    for i, x in enumerate(sc)]
        return [{'id': f'w_c{i}', 'emoji': '📍', 'name': f'Place {i + 1}' if lang == 'en' else f'Место {i + 1}',
                 'private': False, 'prompt': p} for i, p in enumerate((world.get('locations') or [])[:8])]
    return [{'id': sid, 'emoji': em, 'name': en if lang == 'en' else ru, 'private': priv, 'prompt': pr}
            for sid, em, ru, en, priv, pr in SCENES.get(world.get('world_id'), [])]


def gift_items(world: dict | None, lang: str = 'ru') -> list[dict]:
    if not world:
        return []
    return [{'id': gid, 'emoji': em, 'name': en if lang == 'en' else ru, 'price': price}
            for gid, em, ru, en, price in WORLD_GIFTS]

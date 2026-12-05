"""My World: hairstyles, wardrobe buttons, photo scenes, gifts and the prompt scrubber (adult characters only)."""
from __future__ import annotations

import random
import re

HAIRSTYLES: dict[str, list[str]] = {
    'medieval': ['long loose wavy hair with medieval braids', 'half-up braided hair with ribbons'],
    'dark_fantasy': ['long flowing ethereal waves with thin braids and silver hair ornaments'],
    'space': ['sleek high ponytail', 'futuristic styled hair'],
    'cyberpunk': ['edgy cyberpunk styled hair with subtle neon highlights'],
    'pirates': ['wild windswept wavy hair with messy braids and bandana'],
    'zombie': ['messy sexy high ponytail with loose strands'],
    'japan': ['traditional Japanese updo pinned with ornate kanzashi hairpins and loose strands'],
}

# (emoji, ru, en, price in peaches, outfit prompt)
WARDROBE: dict[str, list[tuple]] = {
    'medieval': [
        ('👗', 'Бархатное платье с корсетом', 'Velvet corset dress', 300, 'revealing medieval burgundy velvet dress with tight laced corset, deep plunging cleavage, off-shoulder sleeves, high slit, medieval leather boots, no coat, no bag'),
        ('🤍', 'Тонкая льняная сорочка', 'Thin linen chemise', 400, 'thin semi-sheer off-shoulder medieval linen chemise, low neckline showing cleavage, barefoot, candlelit stone room, no coat, no bag'),
        ('👑', 'Наряд королевы с декольте', "Queen's gown", 500, 'luxurious revealing medieval queen gown, gold embroidered tight corset bodice, deep cleavage, open shoulders, royal jewelry, no coat, no bag'),
        ('🍺', 'Корсет трактирщицы', "Tavern maid's corset", 350, 'tight laced medieval tavern wench corset over low-cut white blouse pushed off shoulders, deep cleavage, short layered skirt, no coat, no bag'),
    ],
    'dark_fantasy': [
        ('🧝‍♀️', 'Шёлковое платье эльфийки', "Elf's silk dress", 350, 'revealing flowing silk elven dress with plunging neckline, deep cleavage, open back and a high leg slit, bare shoulders, no coat, no bag'),
        ('⚔️', 'Откровенная кожаная броня', 'Revealing leather armor', 450, 'revealing fitted fantasy leather armor with deep plunging neckline, cleavage, bare midriff and exposed thighs, no coat, no bag'),
        ('🔮', 'Полупрозрачная мантия мага', "Sheer mage's robe", 400, 'sheer enchanted mage robe with glowing runes, open at the front down to the waist, deep cleavage, bare shoulders and a high slit, no coat, no bag'),
    ],
    'space': [
        ('👩‍🚀', 'Обтягивающий скафандр', 'Skin-tight spacesuit', 350, 'tight glossy white sci-fi spacesuit unzipped low at the chest showing cleavage, off the shoulders, high-cut hips, no coat, no bag'),
        ('✨', 'Серебристый кибер-комбинезон', 'Silver cyber jumpsuit', 450, 'silver metallic futuristic jumpsuit with deep plunging neckline, side and waist cut-outs, bare shoulders, high-cut hips, no coat, no bag'),
        ('🛸', 'Лёгкий костюм для каюты', 'Light cabin outfit', 300, 'light soft futuristic lounge set with a very low neckline showing cleavage, bare midriff and short shorts, no coat, no bag'),
    ],
    'cyberpunk': [
        ('⚡', 'Неоновый латексный кэтсьют', 'Neon latex catsuit', 450, 'neon-trimmed glossy catsuit unzipped deep at the chest showing cleavage, tight and revealing, high-cut hips, no coat, no bag'),
        ('🕶', 'Кожаная куртка и мини-топ', 'Leather jacket and mini top', 350, 'short cropped leather jacket falling off the shoulders over a tight low-cut mini top, deep cleavage, bare midriff, micro skirt, no bag'),
        ('💎', 'Прозрачный сетчатый боди', 'Sheer mesh bodysuit', 400, 'sheer mesh bodysuit with neon lines, plunging neckline, cleavage, high-cut hips, revealing, no coat, no bag'),
    ],
    'pirates': [
        ('🏴‍☠️', 'Корсет и рваная рубашка', 'Corset and torn shirt', 350, 'tight leather corset over a torn open white pirate shirt pushed off the shoulders, deep cleavage, short skirt, boots, no coat, no bag'),
        ('🏝', 'Тропическая накидка', 'Tropical wrap', 300, 'light tropical silk wrap loosely tied at the hip with a low bikini top, deep cleavage, bare midriff, high slit, barefoot, no coat, no bag'),
        ('⚓', 'Мундир капитана на голое тело', "Captain's coat, nothing under", 450, "a captain's naval coat worn open over bare skin with a sash, deep cleavage, bare midriff, thigh-high boots, no bag"),
    ],
    'zombie': [
        ('🔫', 'Рваный кроп-топ и шорты', 'Ripped crop top and shorts', 300, 'slightly ripped tight crop top with cleavage and short shorts, bare midriff, combat boots, no coat, no bag'),
        ('🥾', 'Тактический костюм в обтяжку', 'Tight tactical suit', 400, 'tight black tactical suit unzipped deep to the waist showing cleavage, utility belt, revealing, no coat, no bag'),
        ('🔥', 'Кожаная портупея и майка', 'Leather harness and tank', 450, 'tight low-cut tank top with a leather chest harness and thigh holster, deep cleavage, bare midriff, short shorts, no coat, no bag'),
    ],
    'japan': [
        ('👘', 'Шёлковое кимоно (приспущенное)', 'Silk kimono (slipping)', 350, 'silk kimono slipping off the shoulders with a deep open neckline showing cleavage, tied loosely with an obi, high slit, no coat, no bag'),
        ('🌸', 'Короткая юката', 'Short yukata', 300, 'short floral yukata loosely tied, open neckline showing cleavage, bare shoulders and thighs, no coat, no bag'),
        ('🌙', 'Прозрачный шёлковый халат', 'Sheer silk robe', 450, 'sheer silk robe loosely belted and open at the chest, deep cleavage, bare shoulders, no coat, no bag'),
    ],
}
CUSTOM_PRICES = (300, 350, 400, 450)

# (id, emoji, ru, en, private18, place prompt)
SCENES: dict[str, list[tuple]] = {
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
        for i, o in enumerate((world.get('outfits') or [])[:4]):
            rows.append({'id': f'w{i}', 'emoji': '👗', 'name': str(o)[:40].capitalize(), 'price': CUSTOM_PRICES[i], 'prompt': str(o)})
        return rows
    for i, (em, ru, en, price, pr) in enumerate(WARDROBE.get(wid, [])):
        rows.append({'id': f'w{i}', 'emoji': em, 'name': en if lang == 'en' else ru, 'price': price, 'prompt': pr})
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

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
        ('👗', 'Бархатное платье с корсетом', 'Velvet corset dress', 300, 'a tight laced velvet corset dress with a deep neckline'),
        ('🤍', 'Тонкая льняная сорочка', 'Thin linen chemise', 400, 'a thin sheer linen chemise, loosely laced'),
        ('👑', 'Наряд королевы с декольте', "Queen's gown", 500, 'a regal low-cut queen gown of dark velvet with gold embroidery'),
        ('🍺', 'Корсет трактирщицы', "Tavern maid's corset", 350, 'a tavern maid laced leather corset over a loose open-necked blouse'),
    ],
    'dark_fantasy': [
        ('🧝‍♀️', 'Шёлковое платье эльфийки', "Elf's silk dress", 350, 'a flowing silk elven dress with a plunging neckline and a high leg slit'),
        ('⚔️', 'Откровенная кожаная броня', 'Revealing leather armor', 450, 'revealing fitted leather armor with a deep neckline and bare midriff'),
        ('🔮', 'Полупрозрачная мантия мага', "Sheer mage's robe", 400, 'a sheer enchanted mage robe with glowing runes, open at the front'),
    ],
    'space': [
        ('👩‍🚀', 'Обтягивающий скафандр', 'Skin-tight spacesuit', 350, 'a tight glossy white sci-fi spacesuit unzipped at the chest'),
        ('✨', 'Серебристый кибер-комбинезон', 'Silver cyber jumpsuit', 450, 'a silver metallic futuristic jumpsuit with deep cut-outs'),
        ('🛸', 'Лёгкий костюм для каюты', 'Light cabin outfit', 300, 'a light soft futuristic lounge set with a low neckline'),
    ],
    'cyberpunk': [
        ('⚡', 'Неоновый латексный кэтсьют', 'Neon latex catsuit', 450, 'a neon-trimmed glossy latex catsuit unzipped at the chest'),
        ('🕶', 'Кожаная куртка и мини-топ', 'Leather jacket and mini top', 350, 'a short cropped leather jacket over a tight mini top'),
        ('💎', 'Прозрачный сетчатый боди', 'Sheer mesh bodysuit', 400, 'a sheer mesh bodysuit with neon lines'),
    ],
    'pirates': [
        ('🏴‍☠️', 'Корсет и рваная рубашка', 'Corset and torn shirt', 350, 'a leather corset over a torn open white pirate shirt'),
        ('🏝', 'Тропическая накидка', 'Tropical wrap', 300, 'a light tropical silk wrap loosely tied at the hip'),
        ('⚓', 'Мундир капитана на голое тело', "Captain's coat, nothing under", 450, "a captain's naval coat worn open over bare skin with a sash"),
    ],
    'zombie': [
        ('🔫', 'Рваный кроп-топ и шорты', 'Ripped crop top and shorts', 300, 'a slightly ripped tight crop top and short shorts'),
        ('🥾', 'Тактический костюм в обтяжку', 'Tight tactical suit', 400, 'a tight black tactical suit, partly unzipped, with a utility belt'),
        ('🔥', 'Кожаная портупея и майка', 'Leather harness and tank', 450, 'a tight tank top with a leather chest harness and thigh holster'),
    ],
    'japan': [
        ('👘', 'Шёлковое кимоно (приспущенное)', 'Silk kimono (slipping)', 350, 'a silk kimono slipping off the shoulders, tied loosely with an obi'),
        ('🌸', 'Короткая юката', 'Short yukata', 300, 'a short floral yukata loosely tied'),
        ('🌙', 'Прозрачный шёлковый халат', 'Sheer silk robe', 450, 'a sheer silk robe, loosely belted'),
    ],
}
CUSTOM_PRICES = (300, 350, 400, 450)

# (id, emoji, ru, en, private18, place prompt)
SCENES: dict[str, list[tuple]] = {
    'medieval': [
        ('w_throne', '🏰', 'В тронном зале', 'In the throne room', False, 'a grand medieval throne room with torches and banners'),
        ('w_tavern', '🍺', 'В таверне', 'At the tavern', False, 'a warm medieval tavern with a stone fireplace and wooden tables'),
        ('w_fireplace', '🔥', 'У камина в покоях (18+)', 'By the chamber fireplace (18+)', True, 'a castle bedchamber with a roaring fireplace and a canopy bed'),
        ('w_candles', '🤍', 'В одной сорочке при свечах (18+)', 'In a chemise by candlelight (18+)', True, 'a candlelit castle chamber, wearing only a thin linen chemise'),
    ],
    'dark_fantasy': [
        ('w_tower', '🔮', 'В башне мага', "In the mage's tower", False, 'a mage tower library with glowing crystals'),
        ('w_forest', '🌲', 'В заколдованном лесу', 'In the enchanted forest', False, 'an enchanted glowing forest clearing'),
        ('w_chamber', '🕯', 'В покоях эльфийки (18+)', "In the elf's chamber (18+)", True, 'an elven bedchamber with silk drapes and floating lights'),
        ('w_spring', '💧', 'У лунного источника (18+)', 'At the moon spring (18+)', True, 'a moonlit magical spring in a cave'),
    ],
    'space': [
        ('w_bridge', '🚀', 'На мостике звездолёта', 'On the starship bridge', False, 'a starship bridge with holographic screens'),
        ('w_planet', '🪐', 'На чужой планете', 'On an alien planet', False, 'an alien planet surface under two moons'),
        ('w_cabin', '🛏', 'В каюте (18+)', 'In the cabin (18+)', True, 'a cosy starship cabin with a window onto the stars'),
        ('w_observ', '✨', 'В обзорном куполе (18+)', 'In the observation dome (18+)', True, 'a starship observation dome full of stars'),
    ],
    'cyberpunk': [
        ('w_street', '🌃', 'На неоновой улице', 'On a neon street', False, 'a rainy neon-lit cyberpunk street'),
        ('w_bar', '🍸', 'В кибер-баре', 'In a cyber bar', False, 'a neon cyberpunk bar'),
        ('w_penthouse', '🏙', 'В пентхаусе (18+)', 'In the penthouse (18+)', True, 'a luxury cyberpunk penthouse above the neon city'),
        ('w_hotel', '💜', 'В капсульном отеле (18+)', 'In the capsule hotel (18+)', True, 'a neon-lit futuristic hotel room'),
    ],
    'pirates': [
        ('w_deck', '🏴‍☠️', 'На палубе', 'On the deck', False, 'the deck of a wooden pirate ship at sunset'),
        ('w_island', '🏝', 'На острове', 'On the island', False, 'a tropical island beach with a campfire'),
        ('w_captain', '⚓', 'В каюте капитана (18+)', "In the captain's cabin (18+)", True, "a pirate captain's cabin with maps and lanterns"),
        ('w_lagoon', '🌊', 'В тайной лагуне (18+)', 'In the secret lagoon (18+)', True, 'a hidden tropical lagoon at night'),
    ],
    'zombie': [
        ('w_barricade', '🧱', 'За баррикадой', 'Behind the barricade', False, 'a barricaded window in an abandoned building'),
        ('w_mall', '🏬', 'В заброшенном ТЦ', 'In the abandoned mall', False, 'an abandoned shopping mall with fallen light'),
        ('w_shelter', '🕯', 'В убежище (18+)', 'In the shelter (18+)', True, 'a safe candlelit shelter with a mattress and blankets'),
        ('w_roof', '🌙', 'На крыше ночью (18+)', 'On the roof at night (18+)', True, 'a rooftop under the moon in a quiet ruined city'),
    ],
    'japan': [
        ('w_castle', '🏯', 'В замке', 'In the castle', False, 'a feudal Japanese castle hall with paper screens'),
        ('w_garden', '🌸', 'В саду сакуры', 'In the sakura garden', False, 'a lantern-lit sakura garden'),
        ('w_onsen', '♨️', 'В онсэне (18+)', 'In the onsen (18+)', True, 'a night hot spring onsen with steam and lanterns'),
        ('w_tatami', '🏮', 'В комнате с татами (18+)', 'In the tatami room (18+)', True, 'a tatami room with futon and paper lanterns'),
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
    return [{'id': sid, 'emoji': em, 'name': en if lang == 'en' else ru, 'private': priv, 'prompt': pr}
            for sid, em, ru, en, priv, pr in SCENES.get(world.get('world_id'), [])]


def gift_items(world: dict | None, lang: str = 'ru') -> list[dict]:
    if not world:
        return []
    return [{'id': gid, 'emoji': em, 'name': en if lang == 'en' else ru, 'price': price}
            for gid, em, ru, en, price in WORLD_GIFTS]

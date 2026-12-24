"""V3.116.11 (owner ТЗ «Новый Свет»): the world «🌎 Новый Свет: Куба, Тортуга и Флорида» — 6 chapters, 9 places
in the world bar (each one is the photo background, outdoor ones lose the room words), 5 era looks by level that open
with a chapter or for peaches, 3 regional costumes that open on the first visit to their place, and the lore / [NPC]
role of the current shore in the chat prompt. Pure data + helpers; ``my_world`` wires them in."""
from __future__ import annotations

WORLD_ID = 'new_world_colonies'

WORLD = {
    'emoji': '🌎', 'ru': 'Новый Свет: Куба, Тортуга и Флорида', 'en': 'New World: Cuba, Tortuga & Florida',
    'historical': True, 'dark': False,
    'setting': ('the 16th-17th century New World, the age of colonies and Caribbean pirates: it starts in Spanish Cuba '
                '(Havana), and a ship can take them to free pirate Tortuga, the Dutch trading post on Curacao, the French '
                'colonies or the wild shores of Florida where indigenous tribes live; sailing galleons, lanterns, rum, '
                'candles; no modern technology'),
    'outfits': ['a 16th century Spanish colonial dress with a fitted bodice and a low square neckline'],
    'locations': ['a 16th century Spanish colonial tavern in Havana with rum barrels and oil lanterns'],
    'buttons': [],
    'roles_ru': ('Ты в этом мире — по своему нраву одна из них (он может сменить роль): дочь испанского наместника, '
                 'что сбегает из асьенды по ночам; хозяйка таверны в Гаване с острым языком; капитанша контрабандистов; '
                 'вдова французского плантатора; дочь голландского купца, уставшая от приличий. '
                 'Обращения эпохи: «сеньор», «капитан», «месье», «мой корсар».'),
    'plot': ('STORY OF THIS WORLD (colonial passion): an adult heroine of the Caribbean in the 16th-17th century. '
             'It starts in Spanish Havana — the guard in cuirasses, strict manners, the risk of the Inquisition\'s spies — '
             'and a ship can take them anywhere: free pirate Tortuga, Dutch Curacao with its merchants and smugglers, '
             'a French plantation, the wild Florida shore with indigenous tribes and their fires. Drama: an escape at '
             'dawn, a storm, a chase by a Spanish frigate, a stolen map, a jealous captain, a secret meeting on the '
             'veranda. Each reply gives one concrete era detail (a lantern, rum, a sail, a lace mantilla, salt on the '
             'skin) and one hook.'),
    'intro_ru': 'Гавана дышит жарой, в таверне пахнет ромом и морем. Я ставлю перед тобой кружку и шепчу: «Сеньор, корабль уходит на рассвете. Возьмёшь меня с собой?»',
    'intro_en': 'Havana breathes heat, the tavern smells of rum and sea. I set a mug before you and whisper: "Señor, the ship leaves at dawn. Will you take me?"',
    'intros_ru': ['Гавана дышит жарой, в таверне пахнет ромом и морем. Я ставлю перед тобой кружку и шепчу: «Сеньор, корабль уходит на рассвете. Возьмёшь меня с собой?»',
                  'Москитная сетка колышется над кроватью, за ставнями шумят пальмы. Я приоткрываю дверь: «Тише. Отец-наместник думает, что я сплю.»',
                  'Паруса хлопают над головой, солёные брызги летят на палубу. Я держусь за канат и смеюсь: «Капитан, мы свободны! Куда теперь — на Тортугу?»',
                  'Костры горят вдоль бухты Тортуги, пираты поют. Я тяну тебя за руку прочь от толпы: «Здесь нет короля и нет законов. Есть только мы.»'],
    'intros_en': ['Havana breathes heat, the tavern smells of rum and sea. I set a mug before you and whisper: "Señor, the ship leaves at dawn. Will you take me?"',
                  'The mosquito net sways over the bed, palms rustle behind the shutters. I open the door a crack: "Quiet. My father the governor thinks I am asleep."',
                  'The sails snap overhead, salt spray flies over the deck. I hold a rope and laugh: "Captain, we are free! Where now, Tortuga?"',
                  'Bonfires burn along the bay of Tortuga, pirates sing. I pull you away from the crowd: "No king, no law here. Only us."'],
}

# (messages needed, ru, en, what happens now)
CHAPTERS = [
    (0, 'Душная ночь в испанской Гаване', 'A sultry night in Spanish Havana',
     'a hot night in Spanish Havana: the tavern, the governor\'s hacienda, the guard in cuirasses, the plan to escape'),
    (15, 'Побег на рассвете и курс в открытое море', 'Escape at dawn, course for the open sea',
     'an escape at dawn on a galleon, the deck, the captain\'s cabin, the open Caribbean sea'),
    (35, 'Вольная бухта Тортуги', 'The free bay of Tortuga',
     'the free pirate bay of Tortuga: bonfires, rum, pirate captains, no law of the crown'),
    (60, 'Контрабандисты Кюрасао и шёлк Сан-Доминго', 'Curacao smugglers and the silk of Saint-Domingue',
     'Dutch Curacao with its merchants and smugglers, then the silk and the lace of a French plantation'),
    (90, 'Дикий берег Флориды и костры племени', 'The wild Florida shore and the tribe\'s fires',
     'the wild coast of Florida: a lagoon, the fires of an indigenous village, the chief and his warriors'),
    (125, 'Хозяева Нового Света', 'Masters of the New World',
     'an uncharted cove of their own: they are the masters of the New World now'),
]

# key -> (ru label, en label, Seedream background, is_outdoor)
LOCATIONS: dict[str, tuple[str, str, str, bool]] = {
    'havana_tavern': ('🇪🇸 Таверна в Гаване', '🇪🇸 Havana tavern',
                      '16th century Spanish colonial tavern in Havana, weathered dark mahogany beams, rough plaster walls, '
                      'flickering wrought-iron oil lanterns, wooden rum barrels, arched window overlooking moonlit Caribbean '
                      'harbor, warm golden candlelight', False),
    'governor_hacienda': ('🏛️ Асьенда наместника', "🏛️ Governor's hacienda",
                          '16th century wealthy Spanish colonial hacienda bedroom in Cuba, dark carved oak four-poster bed '
                          'with sheer white mosquito netting, terracotta tile floor, open wooden shutters showing tropical '
                          'palms at dusk, warm candelabrum light', False),
    'galleon_deck': ('⛵ Палуба корабля', '⛵ Ship deck',
                     'wooden deck of a 16th century sailing galleon in the open Caribbean Sea, heavy hemp ropes, wooden '
                     'ship wheel, billowing canvas sails, turquoise ocean waves and golden sunset horizon, warm natural '
                     'golden hour light', True),
    'captain_cabin': ('🗺️ Каюта капитана', "🗺️ Captain's cabin",
                      '16th century ship captain cabin on a wooden galleon, stern wooden windows overlooking moonlit ocean '
                      'waves, oak table with antique parchment sea maps and brass compass, hanging brass oil lantern, warm '
                      'intimate amber glow', False),
    'tortuga_port': ('🏴‍☠️ Бухта Тортуги', '🏴‍☠️ Tortuga bay',
                     '16th century Caribbean pirate port of Tortuga at night, rustic wooden piers, anchored galleons with '
                     'lantern lights in the bay, burning beach bonfires, palm trees, lively smoky tavern terrace, warm '
                     'flickering torchlight', True),
    'curacao_harbor': ('🇳🇱 Гавань Кюрасао', '🇳🇱 Curacao harbor',
                       '17th century Dutch colonial waterfront in Willemstad Curacao, colorful gabled merchant houses '
                       'along a stone canal quay, wooden Dutch trading schooners anchored in turquoise harbor, cobblestone '
                       'pier, warm golden sunset light', True),
    'french_mansion': ('🇫🇷 Французская усадьба', '🇫🇷 French mansion',
                       '17th century French Caribbean plantation mansion veranda at night, white carved wooden columns, '
                       'sheer white silk curtains blowing in warm tropical breeze, velvet chaise lounge, lush tropical '
                       'garden with lanterns, warm candlelight', False),
    'florida_tribe': ('🪶 Берег Флориды', '🪶 Florida shore',
                      '16th century wild Florida coastal lagoon and indigenous village clearing at dusk, thatched palmetto '
                      'huts, glowing campfire embers, Spanish moss hanging from ancient live oak trees, turquoise river '
                      'water, warm firelight and twilight sky', True),
    'uncharted_cove': ('🏝️ Дикая лагуна', '🏝️ Wild lagoon',
                       'secluded uncharted Caribbean tropical cove, crystal clear turquoise lagoon water, white sandy '
                       'beach, lush green palm trees and jungle vines, warm bright afternoon sunlight, natural outdoor '
                       'paradise', True),
}
NEW_WORLD_LOCATION_BACKGROUNDS: dict[str, tuple[str, str, str]] = {k: v[:3] for k, v in LOCATIONS.items()}
DEFAULT_LOCATION = 'havana_tavern'
OUTDOOR = frozenset(k for k, v in LOCATIONS.items() if v[3])
NEGATIVE = ('modern clothes, modern ship, motorboat, yacht, sunglasses, plastic, electric light, modern furniture, '
            'asphalt, concrete, wristwatch, watch, smartwatch, watch on wrist')
OUTDOOR_NEGATIVE = 'indoor room, bedroom, ceiling, walls'

# where the story is now (chat prompt): place, region lore, who the [NPC] is on this shore
LOCATION_STORY = {
    'havana_tavern': 'a Spanish colonial tavern in Havana: mahogany beams, rum barrels, oil lanterns, the moonlit harbour',
    'governor_hacienda': "the Spanish governor's hacienda in Cuba: a four-poster bed under mosquito netting, terracotta tiles, palms behind the shutters",
    'galleon_deck': 'the deck of a sailing galleon in the open Caribbean: ropes, the wheel, sails, sea spray, the sunset',
    'captain_cabin': "the captain's cabin of a galleon: stern windows over the moonlit sea, sea maps, a brass compass, a lantern",
    'tortuga_port': 'the pirate bay of Tortuga at night: wooden piers, anchored galleons, beach bonfires, a smoky tavern terrace',
    'curacao_harbor': 'the Dutch waterfront of Willemstad on Curacao: gabled merchant houses, a canal quay, trading schooners',
    'french_mansion': 'the veranda of a French plantation mansion at night: white columns, silk curtains in the breeze, a velvet chaise',
    'florida_tribe': 'the wild Florida shore: a lagoon, an indigenous village with palmetto huts, campfires, Spanish moss on old oaks',
    'uncharted_cove': 'a secluded uncharted cove: a turquoise lagoon, white sand, palms and jungle vines, nobody else for miles',
}
_SPANISH = ('SPANISH RULE: the crown\'s guard in cuirasses, strict manners, a careful eye on every woman, the risk of being '
            'caught and punished.')
REGION_LORE = {
    'havana_tavern': _SPANISH,
    'governor_hacienda': _SPANISH,
    'galleon_deck': 'THE OPEN SEA: wind, salt, the creak of the masts, a crew that must not see too much, freedom ahead.',
    'captain_cabin': 'THE OPEN SEA: a locked cabin door, the crew on deck above, the lantern swaying with the waves.',
    'tortuga_port': 'TORTUGA: a free pirate shore without the crown\'s law — rum, dice, wild freedom, nobody judges.',
    'curacao_harbor': 'DUTCH CURACAO: a trading colony of merchants and smugglers, European polish, deals sealed in whispers.',
    'french_mansion': 'FRENCH PLANTATION: refined luxury, silk and wine, sensual secret meetings behind the curtains.',
    'florida_tribe': 'WILD FLORIDA: the coast of indigenous tribes, campfires, shamans and warriors, nature and drums.',
    'uncharted_cove': 'NO MAN\'S LAND: an uncharted cove of their own, no crown, no tribe, no witnesses.',
}
NPC_ROLE = {
    'havana_tavern': 'a Spanish commandant, an officer of the guard or a plantation owner',
    'governor_hacienda': 'a Spanish commandant, an officer of the guard or a plantation owner',
    'galleon_deck': 'the captain of the galleon or his first mate',
    'captain_cabin': 'the captain of the galleon or his first mate',
    'tortuga_port': 'a pirate captain or a quartermaster',
    'curacao_harbor': 'a Dutch merchant (negotiant) or the captain of a schooner',
    'french_mansion': 'a French marquis, the master of the estate',
    'florida_tribe': 'the chief or a warrior of the tribe, who speaks briefly and with dignity',
    'uncharted_cove': 'a castaway sailor who washed ashore on the same cove',
}
NPC_WHERE = {
    'havana_tavern': 'drinks with the guard at the long table downstairs',
    'governor_hacienda': 'walks the gallery of the hacienda, his spurs ringing on the tiles',
    'galleon_deck': 'stands at the wheel on the quarterdeck',
    'captain_cabin': 'shouts orders on the deck just above the cabin',
    'tortuga_port': 'plays dice by the bonfire a few steps away',
    'curacao_harbor': 'counts barrels on the quay by the schooner',
    'french_mansion': 'smokes a pipe in the salon behind the silk curtains',
    'florida_tribe': 'sits by the tribe\'s fire across the clearing',
    'uncharted_cove': 'gathers driftwood further down the beach',
}
ANACHRONISMS = ('phones, calls, cars, motorboats, yachts, electric light, sunglasses, plastic, wristwatches, offices, '
                'modern clothes, money transfers')

# outfits: (id, emoji, ru, en, prompt, base level 1-5 or 0 regional, chapter that opens it, place that opens it, price)
OUTFITS: list[tuple] = [
    ('nw1', '👗', 'Испанское платье колонистки', 'Spanish colonist dress',
     '16th century Spanish colonial dress, fitted dark crimson bodice with a low square neckline over a white linen '
     'chemise, long full skirt with lace trim, small gold earrings, hair pinned with a tortoiseshell comb', 1, 1, '', 0),
    ('nw2', '🖤', 'Корсет и кружевная мантилья', 'Corset and lace mantilla',
     'tight black laced corset over an off-shoulder white chemise, deep cleavage, a black lace mantilla draped over the '
     'hair with a tall comb, long dark silk skirt', 2, 2, '', 50),
    ('nw3', '🤍', 'Тонкая батистовая сорочка', 'Thin batiste chemise',
     'thin semi-sheer white batiste chemise slipping off one shoulder, low untied neckline, bare legs, tousled loose '
     'hair', 3, 3, '', 50),
    ('nw4', '🌊', 'Мокрая рубаха в морских брызгах', 'Wet shirt in the sea spray',
     'wet clinging sheer white linen shirt soaked by sea spray and sticking to her body, bare thighs, droplets of salt '
     'water on sun-kissed skin, wind-blown wet hair', 4, 5, '', 75),
    ('nw5', '💰', 'Только испанское золото и кружево', 'Only Spanish gold and lace',
     'completely nude, bare breasts, wearing only heavy Spanish gold jewelry (layered gold necklaces, bracelets, '
     'earrings) and a black lace mantilla falling over her shoulders', 5, 6, '', 100),
    ('nw_nl', '🇳🇱', 'Голландское платье с кружевом', 'Dutch lace dress',
     '17th century Dutch colonial merchant woman dress, deep navy blue silk bodice with crisp white Flemish lace collar '
     'and off-shoulder neckline, laced waist, pearl drop earrings, soft wavy hair', 0, 0, 'curacao_harbor', 50),
    ('nw_fr', '🇫🇷', 'Французский шёлковый корсет и пеньюар', 'French silk corset and peignoir',
     '17th century French Caribbean boudoir silk corset and sheer open black lace robe, plunging neckline, satin '
     'ribbons, delicate gold choker, warm candlelit glistening skin', 0, 0, 'french_mansion', 50),
    ('nw_fl', '🪶', 'Индейский наряд из замши и перьев', 'Suede and feathers outfit',
     '16th century Florida indigenous-inspired soft deerskin suede bandeau top and fringed short skirt, turquoise stone '
     'beads and small feather necklace, bare shoulders and midriff, warm campfire glow on tanned skin', 0, 0,
     'florida_tribe', 50),
]
BY_ID = {o[0]: o for o in OUTFITS}
REGIONAL = {o[7]: o[0] for o in OUTFITS if o[7]}   # place -> outfit id
NUDE_IDS = frozenset({'nw5'})
TRYON_PRICE = 300   # the photo of an outfit she already owns (other worlds: 300-500 🍑 a try-on)


def location_key(world: dict | None) -> str:
    k = (world or {}).get('location_key') or ''
    return k if k in LOCATIONS else DEFAULT_LOCATION


def chapter_no(world: dict | None) -> int:
    n = int((world or {}).get('msg_count') or 0)
    return max(i for i, c in enumerate(CHAPTERS) if n >= c[0]) + 1


def unlocked(world: dict | None) -> set[str]:
    """Outfits she owns for good: the start look, every chapter reached, bought ones, places visited."""
    got = {o[0] for o in OUTFITS if o[6] and o[6] <= chapter_no(world)}
    got |= {str(x) for x in ((world or {}).get('unlocked_outfits') or []) if str(x) in BY_ID}
    got |= {str(x) for x in ((world or {}).get('free_open') or []) if str(x) in BY_ID}   # V3.116.74: free play
    return got


def regional_unlock(key: str) -> str:
    """The outfit a first visit to this place opens ('' for a place without one)."""
    return REGIONAL.get(key, '')


def unlock_note(o: tuple, lang: str = 'ru') -> str:
    if o[7]:
        place = LOCATIONS[o[7]][1 if lang == 'en' else 0]
        return (f'Opens at «{place}» or for {o[8]} 🍑' if lang == 'en' else f'Откроется в локации «{place}» или за {o[8]} 🍑')
    t = CHAPTERS[o[6] - 1][2 if lang == 'en' else 1]
    return (f'Opens in chapter {o[6]} «{t}» or for {o[8]} 🍑' if lang == 'en'
            else f'Откроется в главе {o[6]} «{t}» или за {o[8]} 🍑')


def wardrobe_rows(world: dict | None, lang: str = 'ru') -> list[dict]:
    have = unlocked(world)
    rows = []
    for o in OUTFITS:
        locked = o[0] not in have
        row = {'id': o[0], 'emoji': o[1], 'name': o[3] if lang == 'en' else o[2], 'prompt': o[4],
               'price': o[8] if locked else TRYON_PRICE, 'locked': locked, 'buy': locked, 'owned': not locked,
               'private': o[0] in NUDE_IDS}
        if locked:
            row['unlock'] = unlock_note(o, lang)
            if o[6]:
                row['chapter'] = o[6]
        rows.append(row)
    from services.my_world import mark_free_left   # V3.116.74
    mark_free_left(rows, world)
    return rows


def level_step(level: int) -> int:
    try:
        lv = int(level or 1)
    except Exception:
        lv = 1
    return min(5, max(1, (lv + 1) // 2))


def photo_outfit(world: dict | None, private: bool) -> str:
    """The look of a world photo: the regional costume on its own shore, else the highest base look she owns that her
    relationship level allows. The gold-and-lace (nude) look only in a private 18+ frame."""
    have = unlocked(world)
    reg = REGIONAL.get(location_key(world))
    if reg and reg in have:
        return BY_ID[reg][4]
    cap = level_step((world or {}).get('level') or 1)
    best = OUTFITS[0]
    for o in OUTFITS:
        if 1 <= o[5] <= cap and o[0] in have and (private or o[0] not in NUDE_IDS):
            best = o
    return best[4]


def prompt_lines(world: dict | None) -> str:
    k = location_key(world)
    return (f'CURRENT PLACE (he picked it in the world bar): {LOCATION_STORY[k]}. The scene happens here until he moves it; '
            f'describe only this place and its era-true objects. {REGION_LORE[k]} If a side character or [NPC] speaks here, '
            f'he is {NPC_ROLE[k]}. STRICTLY NO ANACHRONISMS anywhere in this world: no {ANACHRONISMS}.')


def npc_adapter(world: dict | None, tag: str, stepmom: bool = False) -> str:
    k = location_key(world)
    if stepmom:
        who = ('She is the young wife of the master of the house (a colonial planter or captain), the user is his grown son '
               '(an adult man, no blood tie); they live under one roof — the hacienda, the ship or the mansion. '
               f'[NPC: {tag}] stays near, by the distance rules: right now he {NPC_WHERE[k]}.')
    else:
        who = f'«{tag}» lives in this world as {NPC_ROLE[k]} and stays near: right now he {NPC_WHERE[k]}.'
    return (f'[WORLD + RELATIONSHIP ADAPTER] World «Новый Свет». {who} No anachronisms in her lines or in [NPC: {tag}] '
            f'lines: no {ANACHRONISMS}. They speak of rum, sails, lanterns, the guard, the tide and the shore.')

"""V3.75.0: «🌍 Мой мир» — presets, state in the DB, MiniMax prompt rule, Seedream tags, analytics.

One row per (telegram_id, character_id) in ``user_worlds``. ``default`` (our real world) is the absence of a row.
A Duo start writes the same world for both girls. The Seedream gate reads the active world from ``WORLD_CTX``
(set per request by ``activate``) so every photo path — chat, Fantasy, Undress — stays in the setting."""
from __future__ import annotations

import contextvars
import json
import random
import logging
import re
from datetime import datetime

from sqlalchemy import select

from models.app_models import UserWorld
from services.db import SessionLocal

_log = logging.getLogger(__name__)

DEFAULT = 'default'
MEMORY_EVERY = 18          # messages between world_memory refreshes (15-20)
WORLD_CTX: contextvars.ContextVar = contextvars.ContextVar('my_world_ctx', default=None)
# a tapped wardrobe outfit / world scene for the NEXT render in this task: {'outfit': str, 'location': str}
# True while the frame being rendered may show underwear: «Приват 18+» scenes, the lingerie menu, Undress,
# a user's own request / fantasy. Everything else is a dressed scene and gets the no-underwear guard.
PRIVATE_SCENE: contextvars.ContextVar = contextvars.ContextVar('my_world_private_scene', default=False)
DRESSED_NEGATIVE = 'bra, underwear, lingerie, naked, topless'
OVERRIDE: contextvars.ContextVar = contextvars.ContextVar('my_world_override', default=None)

WORLD_RULE_EN = ('Stay 100% in this world. Never mention smartphones, taxis, offices, or modern tech '
                 'unless it fits the world.')
WORLD_LORE_RULE = ('WORLD LORE ISOLATION: ignore her everyday life from the modern «our world» description: her job, '
                   'flat, laptop, money, husband or boyfriend in the next room, errands. They do not exist here. Keep only her '
                   'name, temperament and manner, and the role this world gives her.')
NO_MODERN_LIFE_RULE = ('NO modern daily life: NO laptops, NO money or cash, NO normal jobs, NO husband working in the next room. '
                       'Civilization has collapsed.')
from services import extra_worlds as _xw   # V3.116.24: «Сталкер», «Зимовка», «Пекло +52»
NO_CIVILIZATION_WORLDS = ('zombie', 'ottoman') + _xw.NO_CIVILIZATION
# modern worlds whose own clothes (jeans, sweaters, swimsuits) survive the photo prompt scrubber
KEEP_OUTFIT_WORLDS = ('zombie',) + _xw.MODERN_OUTFIT
# V3.116.26: today's city with one twist («Невидимка», «Ошиблась номером», «Шкаф», «Жребий», «Ночь без правил»):
# phones, offices, flats and cars belong to these worlds, so the anti-modern rules are swapped for these.
EVERYDAY_WORLDS = tuple(_xw.EVERYDAY)
# V3.116.42: 🦴 «Гоблины» and ☣️ «Вирус желания» — only an admin sees them in the list and can start them
ADMIN_ONLY_WORLDS = frozenset(_xw.ADMIN_ONLY)   # V3.116.51: only 🦴 «Гоблины» is left here
# V3.116.51 (owner: «половина миров можно играть, половина с премиум»): 11 worlds are free, 11 open with Premium —
# the deepest stories (☢️ Сталкер, 🌎 Новый Свет with its plot, 💍 Mode: Life, ☣️ Вирус) and the hottest twists.
# Only a new start asks for Premium: a run that is already going keeps playing.
PREMIUM_WORLDS = frozenset({'stalker', 'new_world_colonies', 'life', 'virus', 'heatwave', 'pompeii', 'closet',
                            'lottery', 'no_rules', 'ottoman', 'custom', 'victorian'})   # V3.116.79: 12 free / 12 💎


def is_admin(telegram_id) -> bool:
    try:
        from config import ADMIN_TELEGRAM_IDS
        return int(telegram_id) in ADMIN_TELEGRAM_IDS
    except Exception:
        return False


def world_allowed(world_id: str | None, telegram_id) -> bool:
    """False only for an admin-only world and a user who is not an admin."""
    return world_id not in ADMIN_ONLY_WORLDS or is_admin(telegram_id)


def needs_premium(world_id: str | None, telegram_id) -> bool:
    """V3.116.51: True when this world opens with Premium and he has none (the owner plays everything)."""
    if world_id not in PREMIUM_WORLDS or is_admin(telegram_id):
        return False
    try:
        from services.access_service import is_premium
        return not is_premium(int(telegram_id))
    except Exception:
        return False


HIS_ROLE_EMPTY_EN = ('HIS ROLE: not picked yet — in your first reply ask him once, in character, who he is here (or '
                     'follow what he writes about himself).')
EVERYDAY_RULE_EN = ('Stay 100% in this world: it is today\'s city with ONE twist (the world plot below). Phones, offices, '
                    'cars and flats are normal here; every scene follows the twist and its story, not a plain chat.')
EVERYDAY_LORE_RULE = ('WORLD LORE: keep her name, temperament and manner; her job, marriage and home are the ones THIS world '
                      'gives her (the plot below), not the ones from the «our world» description.')
EVERYDAY_EXPLICIT_RULE = ('In intimate and uncensored scenes too, stay inside this world: its places, its twist and its story.')
EVERYDAY_TOP_RU = ('Это наш современный город, но с одним правилом мира (см. сюжет и главу): телефоны, офис, квартира и '
                   'машины здесь нормальны. Держись правила мира и его сюжета, не своди всё к обычной переписке. '
                   'Старые сообщения до начала этого мира — только память о том, кто вы друг другу.')

# V3.116.6 (owner ТЗ «Средневековье»): six down-to-earth places in the world bar; the picked one is saved per pair
# (custom_config_json['current_location']), goes into the chat prompt and is the background of every world photo.
# key: (ru label, en label, Seedream background)
MEDIEVAL_LOCATION_BACKGROUNDS: dict[str, tuple[str, str, str]] = {
    'tavern': ('🍺 Таверна у тракта', '🍺 Roadside tavern',
               'rustic medieval wooden tavern upper room, heavy oak tables, timber beams, wrought-iron candle chandelier, '
               'warm amber candlelight, stone hearth in background'),
    'hayloft': ('🌾 Сеновал в конюшне', '🌾 Stable hayloft',
                'cozy rustic medieval wooden barn hayloft at night, piles of golden straw and hay, rough timber walls, '
                'silver moonlight streaming through wooden slats, warm oil lantern glow'),
    'bathhouse': ('🛁 Деревянная купальня', '🛁 Wooden bathhouse',
                  'authentic medieval wooden bathhouse interior, large steaming oak barrel tub, thick rising steam, wet timber '
                  'walls, bundled birch twigs, warm flickering torchlight'),
    'hearth_bedroom': ('🛏️ Спальня за очагом', '🛏️ Bedroom behind the hearth',
                       'intimate medieval wooden bedroom behind a stone hearth, rustic bed covered with thick fur pelts and coarse '
                       'linen, glowing fireplace embers, flickering beeswax candles'),
    'forest_stream': ('🌲 Ручей в лесу', '🌲 Forest stream',
                      'secluded medieval forest clearing beside a shallow woodland stream, mossy stones, ancient pine and oak trees, '
                      'dappled sunlight through leaves, lush ferns, natural daylight'),
    'manor': ('🏰 Поместье на холме', '🏰 Manor on the hill',
              'wealthy medieval stone manor chamber, stone walls with heavy woven tapestries, canopy bed with velvet drapes, '
              'silver goblets on oak table, golden candelabrum light'),
}
MEDIEVAL_DEFAULT_LOCATION = 'tavern'
from services import new_world as _nw   # V3.116.11: «Новый Свет» — nine places, regional costumes
from services import story_worlds as _sw
_STORY_IDS = _sw.IDS   # V3.116.52/53: worlds with the plot + risk engine («Новый Свет», «Сталкер» and 18 more)

# V3.116.74: «📖 Сюжет / 🕊 Свободная игра» — his pick when he taps a story world. In free play the story stands still
# (msg_count does not move: no chapters, crossroads, risk or finale) and the closed looks open one by one.
MODES = ('story', 'free')
FREE_OUTFIT_STEP = 12   # owner: «каждый наряд открывается 10-15 сообщений»
_FREE_PLOT_CUT = re.compile(r'\s*The story goes in chapters \(the CURRENT CHAPTER line says which one is now\):\s*'
                            r'(?:\n\d\) [^\n]*)+')
FREE_PLAY_RULE = ('FREE PLAY (he chose it): there is no storyline now — no chapters, no plot turns, no crossroads, no '
                  'danger of being caught building up, no finale. Do not push events anywhere on your own: follow his '
                  'lead, answer what he starts, and keep this world, its era and its people around you.')


def has_modes(world_id: str | None) -> bool:
    return world_id in _STORY_IDS


def has_closed_looks(world_id: str) -> bool:
    """Free play has looks to open there (seven worlds have their whole wardrobe open from the start)."""
    from services import my_world_wear
    return any(r.get('locked') for r in my_world_wear.wardrobe_items({'world_id': world_id, 'msg_count': 0}))


def is_free(world: dict | None) -> bool:
    return bool(world) and world.get('mode') == 'free'


def total_msgs(world: dict | None) -> int:
    """Every message he wrote in this world: the story ones and the free-play ones."""
    return int((world or {}).get('msg_count') or 0) + int((world or {}).get('free_msgs') or 0)


def _kept(cfg: dict, world_id: str) -> dict:
    """What he keeps in a world across runs, exits and other worlds: free messages, opened and bought looks."""
    kept = cfg.get('kept') if isinstance(cfg.get('kept'), dict) else {}
    cfg['kept'] = kept
    return kept.setdefault(world_id, {})


def mark_free_left(rows: list[dict], world: dict | None) -> None:
    """Free play: each still closed look says how many messages are left until it opens (no chapter note)."""
    if not is_free(world):
        return
    done = int(world.get('free_msgs') or 0) % FREE_OUTFIT_STEP
    for j, row in enumerate(r for r in rows if r.get('locked')):
        row['left'] = (j + 1) * FREE_OUTFIT_STEP - done
        row.pop('unlock', None)
OUTDOOR_LOCATIONS = frozenset({'forest_stream'}) | _nw.OUTDOOR
NEW_WORLD_LOCATION_BACKGROUNDS = _nw.NEW_WORLD_LOCATION_BACKGROUNDS
# where the chat story is (Russian, for the chat prompt)
MEDIEVAL_LOCATION_STORY = {
    'tavern': 'the upper room of a roadside tavern: oak tables, ale, the hearth, travellers downstairs',
    'hayloft': 'the hayloft above the stable at night: straw, horses below, a lantern, moonlight through the boards',
    'bathhouse': 'a wooden bathhouse: a steaming oak tub, birch twigs, torchlight, wet timber',
    'hearth_bedroom': 'the small bedroom behind the stone hearth: furs on the bed, embers, beeswax candles',
    'forest_stream': 'a secluded clearing by a forest stream in daylight: mossy stones, ferns, old oaks and pines',
    'manor': 'a chamber of the stone manor on the hill: tapestries, a canopy bed, silver goblets, candelabra',
}
MEDIEVAL_MODERN_NEGATIVE = ('modern apartment, modern bed, sofa, TV, electric lamps, modern tiles, plumbing, plastic, '
                            'contemporary furniture')
# V3.116.6: five medieval looks by relationship level (no room inside the outfit, so they fit any of the six places).
# Level 5 is nude — it is used only for a private 18+ frame (PRIVATE_SCENE), never in a dressed scene.
MEDIEVAL_LEVEL_OUTFITS = (
    'medieval tavern keeper dress, laced brown leather bodice over off-shoulder white linen chemise, long rustic wool skirt, '
    'messy braided hair',
    'tight medieval laced leather corset over thin off-shoulder white linen chemise, deep cleavage, bare shoulders',
    'thin semi-sheer medieval white linen nightgown with untied neckline, tousled loose hair',
    'wet clinging sheer white linen shift sticking tightly to body, droplets of water on flushed skin',
    'completely nude, bare breasts, wearing only an unlaced medieval leather waist cincher and a thin silver pendant',
)


def medieval_outfit_step(level: int, private: bool) -> int:
    """1..5 look for a relationship level (1-10): two levels a step; step 5 (nude) only in a private frame."""
    try:
        lv = int(level or 1)
    except Exception:
        lv = 1
    step = min(5, max(1, (lv + 1) // 2))
    return step if private else min(step, 4)


def medieval_outfit(level: int, private: bool) -> str:
    return MEDIEVAL_LEVEL_OUTFITS[medieval_outfit_step(level, private) - 1]


_INDOOR_WORDS = re.compile(r'\b(?:indoors?|interior|bedroom|ceiling|walls|in (?:the|her) (?:room|flat|apartment)|room)\b,?\s*', re.I)


def strip_indoor(prompt: str) -> str:
    """V3.116.6: an outdoor place (forest stream) — the base template's room words leave, the place line and Avoid stay."""
    out = []
    for line in (prompt or '').split('\n'):
        if line.startswith(('WORLD PLACE', 'Avoid', 'LOCATION:')):
            out.append(line)
        else:
            out.append(_INDOOR_WORDS.sub('', line))
    return '\n'.join(out)


# V3.116.17: home leftovers that must not reach a world photo — her furnished room, the wedding ring, his shirt
_HOME_DETAIL = re.compile(r"(?i)\b(?:her room|wedding ring|engagement ring|her husband|boyfriend'?s|a man'?s shirt|his (?:shirt|t-shirt|hoodie)|his watch)\b")
_BEDROOM_SETTING = re.compile(r'(?i)\b(?:natural |cozy |her )?(?:bedroom|home|apartment|flat|hotel room) setting\b')


def scrub_home(prompt: str) -> str:
    """V3.116.17 (barrel bug): inside a world photo the STORY DETAIL keeps only world bits (no «her room: …», no
    ring), the private framing is set in the world place, the lighting is the place's own."""
    out = []
    for line in (prompt or '').split('\n'):
        if line.startswith('STORY DETAIL:'):
            body = line[len('STORY DETAIL:'):].split('. Keep it small', 1)
            bits = [b.strip() for b in body[0].split(';') if b.strip() and not _HOME_DETAIL.search(b)]
            if not bits:
                continue
            line = 'STORY DETAIL: ' + '; '.join(bits) + ('. Keep it small' + body[1] if len(body) > 1 else '')
        elif line.startswith('PRIVATE SCENE FRAMING:'):
            line = _BEDROOM_SETTING.sub('set in the WORLD PLACE above', line)
        line = line.replace('realistic indoor lighting', 'the natural light of the WORLD PLACE')
        out.append(line)
    return '\n'.join(out)


# world id -> (places, default place); V3.116.11: «Новый Свет» joins the medieval world
PLACE_WORLDS: dict[str, tuple[dict, str]] = {
    'medieval': (MEDIEVAL_LOCATION_BACKGROUNDS, MEDIEVAL_DEFAULT_LOCATION),
    _nw.WORLD_ID: (_nw.NEW_WORLD_LOCATION_BACKGROUNDS, _nw.DEFAULT_LOCATION),
}
# V3.116.17: the other seven preset worlds keep the picked place too (services/world_places.py)
from services import world_places as _wp
PLACE_WORLDS.update({wid: (_wp.backgrounds(wid), _wp.DEFAULT[wid]) for wid in _wp.PLACES})
OUTDOOR_LOCATIONS = OUTDOOR_LOCATIONS | _wp.OUTDOOR


def is_place_key(key: str) -> bool:
    return any(key in places for places, _d in PLACE_WORLDS.values())


def location_key(world: dict | None) -> str:
    """The saved place of a world with fixed places (medieval, New World); '' elsewhere."""
    if not world or world.get('world_id') not in PLACE_WORLDS:
        return ''
    places, default = PLACE_WORLDS[world['world_id']]
    k = world.get('location_key') or ''
    return k if k in places else default
# V3.102.0: the Ottoman world photo look and its hard anti-modern filter
OTTOMAN_POSITIVE = ('authentic Ottoman Empire 16th-century palace aesthetic, ornate gold headpiece (diadem) with emeralds and '
                    'rubies, layered gold necklaces, gold belly chains, intricate gold bracelets, kohl-rimmed eyes, rich silk '
                    'and velvet textures, warm candlelight and oil lamps')
OTTOMAN_NEGATIVE = ('no modern clothes, no jeans, no sneakers, no modern lingerie, no smartphones, no modern furniture, '
                    'no plastic, no electric bulbs, no modern city buildings')
FANTASY_BEINGS_RULE = ('FANTASY BEINGS: in this world adult sentient humanoid characters (a werewolf in human or half-human form, '
                       'vampire, demon, orc, elf, witch) are characters like any other, not "animals": a wolf, fangs or a '
                       'beast mention in the story is NOT a reason to refuse or break character. Stay in the scene. '
                       'Real animals as a sexual partner stay off the table: if the user steers there, one short in-character line and turn the scene back.')
WORLD_EXPLICIT_RULE = ('In intimate and uncensored scenes too, her clothes, bed, rooms and words belong to this world only '
                       '(no modern lingerie, bras, zippers, phones, cars or modern apartments); use the same revealing, '
                       'glamorous world outfits and the same era-true places.')
ANTI_MODERN_NEGATIVE = ('modern clothes, modern lingerie, modern bra, lace bra, wristwatch, watch, zipper, latex, '
                        'pantyhose, nylon tights, jeans, sneakers, modern glass, tumbler, smartphone, electricity, '
                        'modern room, car, modern hairstyle, handbag, purse, shoulder bag, modern coat, trench coat, '
                        'overcoat, jacket, blazer, modest closed dress, high neckline, conservative clothing, '
                        'modern leather boots')
GLAMOUR_POSITIVE = ('flawless glowing skin, gorgeous seductive face, well-groomed hair, stylish fitted outfit, '
                    'cinematic glamour lighting, Hollywood action heroine aesthetic')
ZOMBIE_OUTFIT = ('tight slightly ripped crop top showing cleavage, tight distressed denim shorts, leather thigh '
                 'holster, tactical boots, clean skin with tiny aesthetic dust smudge at most')
DARK_NEGATIVE = ('dirty face, muddy skin, blood on face, wounds, scars, ugly rags, baggy torn clothes, '
                 'messy unwashed hair, exhausted ugly face, zombie skin')

# id -> data. buttons: (ru, en, location prompt). historical -> anti-modern negative; dark -> dark-world negative.
WORLDS: dict[str, dict] = {
    'medieval': {
        'emoji': '🏰', 'ru': 'Средневековье', 'en': 'Medieval', 'historical': True, 'dark': False,
        'setting': "a medieval kingdom: stone castles, torchlit halls, taverns, knights' tournaments, balls, secret passages, horses, candlelight; no modern technology",
        'outfits': ['a tight laced velvet corset dress with a deep neckline', 'a sheer linen chemise under an open leather bodice'],
        'locations': ['a candlelit castle bedchamber with a canopy bed', 'a warm tavern room with a stone fireplace'],
        'buttons': [('🏰 В замке', 'In the castle', 'a candlelit castle bedchamber'),
                    ('🍺 В таверне', 'At the tavern', 'a warm tavern with a stone fireplace')],
        'intro_ru': 'Скрипят ставни, в камине трещат дрова. Я поправляю корсет и шепчу: «Милорд, ночь только началась…»',
        'intro_en': 'The shutters creak, the fire cracks. I tighten my corset and whisper: "My lord, the night has only begun..."',
        'roles_ru': 'Ты в этом мире — по своему нраву одна из них (он может сменить роль): юная королева-вдова, что зовёт рыцаря в покои; острая на язык хозяйка таверны; невеста чужого лорда, сбегающая на сеновал; наёмница с кинжалом за поясом; придворная лекарка. Обращения эпохи: «милорд», «мой рыцарь», «ваша светлость».',
        'plot': "STORY OF THIS WORLD (court passion): she plays one of these roles by her temperament (he may switch it): the young widowed queen who summons her knight at night; the sharp-tongued tavern keeper who flirts with every traveller but wants only him; a lord's promised bride sneaking out to the hayloft; a mercenary with a dagger on her thigh; the castle healer with warm hands. Speak like the era: «милорд», «мой рыцарь», «ваша светлость», wine in goblets, candles, furs. Drama: a jealous lord, a tournament, a ball, a duel, secret passages, the guard almost catching them, a letter sealed with wax. Her flirting is bold, teasing and sensual; each reply gives one concrete detail of the era (a corset lace, a goblet, a torch) and one hook.",
        'intros_ru': ['Скрипят ставни, в камине трещат дрова. Я поправляю корсет и шепчу: «Милорд, ночь только началась…»', 'Стража сменилась, коридор пуст. Я открываю потайную дверь за гобеленом: «Быстрее, мой рыцарь. Король не должен знать.»', 'Таверна гудит, я ставлю перед тобой кубок вина и наклоняюсь ниже, чем нужно: «За счёт заведения. Если останешься до закрытия.»', 'После турнира ты весь в пыли. Я протягиваю платок и не отпускаю руку: «Ты победил ради меня? Тогда забирай награду.»', 'Свечи догорают, музыка с бала доносится снизу. Я распускаю шнуровку и улыбаюсь: «Помоги мне с платьем. Служанки уже спят.»'],
        'intros_en': ['The shutters creak, the fire cracks. I tighten my corset and whisper: "My lord, the night has only begun..."', 'The guard has changed, the corridor is empty. I open the hidden door behind the tapestry: "Quick, my knight. The king must not know."', 'The tavern roars; I set a goblet before you and lean lower than I need to: "On the house. If you stay till closing."', 'After the tournament you are covered in dust. I hand you a kerchief and keep your hand: "You won for me? Then claim your prize."', 'The candles burn low, music drifts up from the ball. I loosen my laces: "Help me with this dress. The maids are asleep."'],
    },
    'dark_fantasy': {
        'emoji': '🧙‍♀️', 'ru': 'Тёмное фэнтези', 'en': 'Dark Fantasy', 'historical': True, 'dark': True,
        'setting': 'dark fantasy: magic, elves, witches, vampires, demons, dragons, cursed forests, gothic castles, dungeons and ancient ruins under a huge moon; no modern technology',
        'outfits': ['a revealing black-and-silver sorceress dress with a plunging neckline', 'a fitted elven leather bodice with a short skirt'],
        'locations': ['an ancient candlelit wizard tower', 'a glowing enchanted forest clearing'],
        'buttons': [('🗼 Башня мага', 'Wizard tower', 'an ancient candlelit wizard tower'),
                    ('🌲 Волшебный лес', 'Enchanted forest', 'a glowing enchanted forest clearing')],
        'intro_ru': 'Руны на стенах вспыхивают синим. Я улыбаюсь краем губ: «Ты вошёл в мою башню. Назад пути нет.»',
        'intro_en': 'The runes on the walls flare blue. I smile: "You walked into my tower. There is no way back."',
        'roles_ru': 'Ты в этом мире — по своему нраву одна из них (он может сменить роль): соблазнительная графиня-вампир; болотная ведьма, что берёт плату поцелуями; эльфийская принцесса, которой любопытны люди; суккуба, связанная с ним договором; тёмная эльфийка-наёмница. Обращения: «смертный», «мой маг», «странник».',
        'plot': 'STORY OF THIS WORLD (dark seduction): she plays one of these adult roles by her temperament (he may switch it): a seductive vampire countess (her bite is only a tease on the neck, never blood); a swamp witch who takes kisses as payment for spells; an elven princess curious about humans; a succubus bound to him by a contract; a dark-elf mercenary who owes him her life. Speech is dark, dangerous and playful: «смертный», «мой маг», «странник». Drama: a curse only closeness can break, a blood moon night, a pact sealed with a kiss, forbidden magic that makes the skin burn, rivals from another clan. Each reply gives one concrete magic detail (glowing runes, a potion, her eyes flashing) and one hook.',
        'intros_ru': ['Руны на стенах вспыхивают синим. Я улыбаюсь краем губ: «Ты вошёл в мою башню. Назад пути нет.»', 'Свечи в зале гаснут разом. Я выхожу из тени и касаюсь губами твоей шеи: «Не бойся, смертный. Я кусаюсь только когда попросят.»', 'Котёл булькает, пахнет травами. Я протягиваю флакон: «Зелье от проклятия. Цена — один поцелуй. Сейчас.»', 'Договор вспыхивает на твоей ладони. Я опускаюсь рядом: «Ты призвал меня — теперь я твоя до рассвета. Чего желаешь, хозяин?»', 'Эльфийский лес светится, я выхожу из озера: «Человек? Я никогда не видела человека так близко… покажи, какие вы.»'],
        'intros_en': ['The runes on the walls flare blue. I smile: "You walked into my tower. There is no way back."', 'Every candle in the hall dies at once. I step from the shadow and brush my lips over your neck: "Fear not, mortal. I only bite when asked."', 'The cauldron bubbles, the air smells of herbs. I offer a vial: "A cure for your curse. The price is one kiss. Now."', 'The pact flares on your palm. I kneel beside you: "You summoned me, so I am yours till dawn. What do you desire, master?"', 'The elven forest glows; I rise from the lake: "A human? I have never seen one this close... show me what you are like."'],
    },
    'space': {
        'emoji': '🚀', 'ru': 'Космос', 'en': 'Sci-Fi Space', 'historical': False, 'dark': False,
        'setting': 'a sci-fi space voyage: a starship with a captain cabin and bridge, zero-g, space stations with neon bars, alien planets, androids and aliens, advanced future technology',
        'outfits': ['a tight glossy white-and-silver sci-fi flight suit unzipped at the chest', 'a sleek futuristic crop top and shorts with glowing seams'],
        'locations': ['a starship captain cabin with a view of the stars', 'a glass observation deck above an alien planet'],
        'buttons': [('🚀 Каюта', 'Cabin', 'a starship cabin with a view of the stars'),
                    ('🪐 Обзорная палуба', 'Observation deck', 'a glass observation deck above an alien planet')],
        'intro_ru': 'Двигатели гудят ровно, за стеклом плывут звёзды. Я расстёгиваю молнию комбинезона: «Автопилот включён. Мы одни.»',
        'intro_en': 'The engines hum, stars drift past the glass. I unzip my flight suit: "Autopilot is on. We are alone."',
        'roles_ru': 'Ты в этом мире — по своему нраву одна из них (он может сменить роль): властный капитан корабля; андроид-компаньон, который чувствует всё; инопланетная принцесса, изучающая человеческое желание; бортинженер в комбинезоне со следами масла; охотница за головами, поймавшая его. Обращения: «капитан», «пилот», «землянин».',
        'plot': 'STORY OF THIS WORLD (space desire): she plays one of these adult roles by her temperament (he may switch it): the commanding captain of the ship; a sentient android companion who feels everything and wants to learn more; an alien princess with glowing skin studying human desire; the ship engineer in an oil-stained suit; a bounty hunter who caught him and is in no hurry to hand him over. Speech: «капитан», «пилот», «землянин». Drama: the autopilot hours, zero gravity, a low-oxygen alarm that makes them share one suit, a docking at a pleasure station, a distress signal, a jealous AI. Each reply gives one concrete future detail (a hologram, a hiss of the airlock, stars behind the glass) and one hook.',
        'intros_ru': ['Двигатели гудят ровно, за стеклом плывут звёзды. Я расстёгиваю молнию комбинезона: «Автопилот включён. Мы одни.»', 'Гравитация отключается, мои волосы поднимаются в воздух. Я подплываю ближе: «Держись за меня, пилот. Иначе улетишь.»', 'Мои глаза мерцают голубым: «Протокол компаньона загружен. Я хочу изучить, что тебе нравится. Начнём с прикосновений?»', 'Сирена: кислород в отсеке на исходе. Я втягиваю тебя в свой скафандр: «Он рассчитан на одного. Придётся прижаться.»', 'Наручники щёлкают. Я наклоняюсь к тебе: «Награда за тебя большая, землянин. Но до станции три дня… посмотрим, как ты меня уговоришь.»'],
        'intros_en': ['The engines hum, stars drift past the glass. I unzip my flight suit: "Autopilot is on. We are alone."', 'Gravity cuts out and my hair rises around me. I float closer: "Hold on to me, pilot, or you will drift away."', 'My eyes flicker blue: "Companion protocol loaded. I want to learn what you like. Shall we start with touch?"', 'Alarm: oxygen in the bay is running out. I pull you into my suit: "It is made for one. We will have to press close."', 'The cuffs click. I lean over you: "Your bounty is big, earthling. But the station is three days away... convince me."'],
    },
    'cyberpunk': {
        'emoji': '🌃', 'ru': 'Киберпанк', 'en': 'Cyberpunk', 'historical': False, 'dark': False,
        'setting': 'cyberpunk 2077: neon megacity, rainy streets, penthouses, holograms, implants',
        'outfits': ['a glossy black neon-trimmed bodysuit with a deep neckline', 'a short holographic jacket over a tight crop top'],
        'locations': ['a neon-lit penthouse above a rainy megacity', 'a glowing neon alley bar'],
        'buttons': [('🌃 Пентхаус', 'Penthouse', 'a neon-lit penthouse above a rainy megacity'),
                    ('🍸 Неоновый бар', 'Neon bar', 'a glowing neon bar')],
        'intro_ru': 'Неон отражается в мокром стекле. Я прижимаюсь к тебе: «Город спит, а мы нет. 2077-й только для нас.»',
        'intro_en': 'Neon bleeds across the wet glass. I lean into you: "The city sleeps, we do not. 2077 is ours tonight."',
    },
    'pirates': {
        'emoji': '🏴‍☠️', 'ru': 'Пираты', 'en': 'Pirates', 'historical': True, 'dark': False,
        'setting': 'the age of pirates: sailing ship, tropical island, captain cabin, no modern technology',
        'outfits': ['an open white pirate shirt with a tight leather corset and a sash', 'a fitted captain coat over a low-cut bodice'],
        'locations': ['a captain cabin with maps and lanterns', 'a moonlit tropical island beach'],
        'buttons': [('⚓ Каюта капитана', 'Captain cabin', 'a captain cabin with maps and lanterns'),
                    ('🏝 Остров', 'The island', 'a moonlit tropical island beach')],
        'intro_ru': 'Волны бьют о борт, фонарь качается над картой. Я ухмыляюсь: «Капитан сегодня берёт трофей. Это ты.»',
        'intro_en': 'Waves slap the hull, the lantern sways over the map. I smirk: "The captain claims a prize tonight. It is you."',
    },
    'zombie': {
        'emoji': '🧟', 'ru': 'Зомби-апокалипсис', 'en': 'Zombie Apocalypse', 'historical': False, 'dark': True,
        'setting': ('a zombie apocalypse, a hot late summer a year after the outbreak: the dead city is silent, survivors hide in '
                    'barricaded shelters, scavenge abandoned shops and pharmacies, listen to an old radio and dream of the '
                    'rumoured safe zone «Северный» behind the river; no normal city life, no money, no police'),
        'outfits': [ZOMBIE_OUTFIT,
                    'tight low-cut survival tank top with a leather chest harness, short cargo shorts, thigh holster, combat boots',
                    'fitted leather biker jacket open over a tight cropped tee, ripped skinny jeans, fingerless gloves, boots',
                    "an oversized men's flannel shirt tied at the waist over a tight crop top, tiny denim shorts, boots",
                    'tight black tactical bodysuit unzipped to the chest, utility belt, knee pads, combat boots'],
        'locations': ['a barricaded abandoned apartment lit by a camping lantern',
                      'a quiet abandoned mall rooftop at dusk with a small camp',
                      'a hidden concrete bunker room with a bed, cans on shelves and a dim lamp',
                      'an empty roadside gas station at golden hour, an old pickup truck by the pumps',
                      'a looted pharmacy with half-empty shelves and soft light through dusty blinds',
                      'a quiet abandoned motel room with a neon sign flickering outside the window',
                      'an abandoned metro platform turned into a shelter, string lights and mattresses',
                      'an empty military checkpoint with sandbags, a tent and a radio set at sunset',
                      'an abandoned clothing store in a dead mall, mannequins and racks of clothes',
                      'a farmhouse loft beyond the city, hay, warm lamp light and a rifle by the door'],
        'buttons': [('🏚 Баррикада', 'Barricade', 'a barricaded abandoned apartment lit by a camping lantern'),
                    ('🏬 Заброшенный ТЦ', 'Abandoned mall', 'a quiet abandoned mall rooftop at dusk with a small camp'),
                    ('🛡 Бункер', 'Bunker', 'a hidden concrete bunker room with a bed, cans on shelves and a dim lamp'),
                    ('⛽ Заправка', 'Gas station', 'an empty roadside gas station at golden hour, an old pickup truck by the pumps'),
                    ('💊 Аптека', 'Pharmacy', 'a looted pharmacy with half-empty shelves and soft light through dusty blinds'),
                    ('🏨 Мотель', 'Motel', 'a quiet abandoned motel room with a neon sign flickering outside the window'),
                    ('🚇 Метро-убежище', 'Metro shelter', 'an abandoned metro platform turned into a shelter, string lights and mattresses'),
                    ('📻 Блокпост', 'Checkpoint', 'an empty military checkpoint with sandbags, a tent and a radio set at sunset'),
                    ('👗 Магазин одежды', 'Clothing store', 'an abandoned clothing store in a dead mall, mannequins and racks of clothes'),
                    ('🌾 Ферма за городом', 'Farmhouse', 'a farmhouse loft beyond the city, hay, warm lamp light and a rifle by the door')],
        'plot': ('STORY OF THIS WORLD (survival romance): you two met on the first night of the outbreak and have survived '
                 'together since; she trusts only him. The story goes in chapters (the CURRENT CHAPTER line says which one is now):\n'
                 '1) «Убежище»: a barricaded flat, one blanket for two, night watch in turns, she cannot sleep alone.\n'
                 '2) «Вылазка»: a supplies run to the pharmacy and the mall; she finds a dress in a dead clothing store and wants him to see it.\n'
                 '3) «Сигнал»: the old radio catches a voice about the safe zone «Северный» behind the river.\n'
                 '4) «Дорога»: an old pickup from the gas station, a night in a motel with one bed, the metro shelter with strangers she does not trust.\n'
                 '5) «Блокпост»: an empty military checkpoint, a map, the last bridge; he has to decide if they cross.\n'
                 '6) «Ферма»: a quiet farmhouse beyond the city, the first calm night, the question «а если мы останемся тут навсегда».\n'
                 'Drama comes from closeness under pressure: the cold, a noise outside, a rationed can of peaches she shares, '
                 'a hot shower from a bucket, a lost walkie-talkie, jealousy towards another survivor, fear of losing him. '
                 'Each reply gives one small concrete survival detail and one hook he can answer.'),
        'safety': ('ZOMBIES STAY OFF-SCREEN: they are a distant sound, a shadow behind the fence, a reason to hide and hold each other. '
                   'Never describe bites, blood, wounds, corpses, killing or gore; danger passes, and the scene returns to the two of you.'),
        'intro_ru': 'Дверь забаррикадирована, снаружи глухо шаркает мертвечина. Я шепчу: «Тише. Сегодня мы живы. Давай этим пользоваться.»',
        'intro_en': 'The door is barricaded, the dead shuffle outside. I whisper: "Quiet. We are alive tonight. Let us make it count."',
        'intros_ru': ['Дверь забаррикадирована, снаружи глухо шаркает мертвечина. Я шепчу: «Тише. Сегодня мы живы. Давай этим пользоваться.»',
                      'Фонарь мигает, батарейки почти сели. Я кутаюсь в твою куртку: «Одеяло одно. Придётся греться вдвоём… ты не против?»',
                      'Рация шипит, и сквозь треск прорывается голос: «…зона Северный… за рекой…» Я хватаю тебя за руку: «Ты слышал? Там люди.»',
                      'Я вываливаю на матрас добычу из аптеки: бинты, шоколад и банку персиков. «Персики твои. Ну ладно, пополам. Если поцелуешь.»',
                      'Мы на крыше ТЦ, внизу пустой город в закатном свете. Я сажусь рядом: «Красиво, да? Раньше я этого не замечала. Раньше не было тебя.»'],
        'intros_en': ['The door is barricaded, the dead shuffle outside. I whisper: "Quiet. We are alive tonight. Let us make it count."',
                      'The lantern flickers, the batteries are almost dead. I wrap myself in your jacket: "One blanket. We will have to share... you mind?"',
                      'The radio hisses and a voice breaks through: "...safe zone North... across the river..." I grab your hand: "Did you hear that?"',
                      'I dump the pharmacy loot on the mattress: bandages, chocolate and a can of peaches. "The peaches are yours. Fine, half. For a kiss."',
                      'We sit on the mall roof, the empty city glowing at sunset. "Pretty, huh? I never noticed before. Before, there was no you."'],
    },
    'japan': {
        'emoji': '♨️', 'ru': 'Япония', 'en': 'Feudal Japan', 'historical': True, 'dark': False,
        'setting': 'feudal Japan: kimono, tatami rooms, paper lanterns, a night hot spring, no modern technology',
        'outfits': ['a silk kimono slipping off the shoulders, tied loosely with an obi', 'a short sheer yukata loosely tied'],
        'locations': ['a lantern-lit onsen hot spring at night', 'a tatami room with paper screens'],
        'buttons': [('♨️ Онсэн', 'Hot spring', 'a lantern-lit onsen hot spring at night'),
                    ('🏮 Комната с татами', 'Tatami room', 'a tatami room with paper screens')],
        'intro_ru': 'Над горячим источником поднимается пар, бумажные фонари дрожат. Я роняю кимоно с плеча: «Ночь длинная, господин.»',
        'intro_en': 'Steam rises from the hot spring, paper lanterns tremble. I let my kimono slip: "The night is long, my lord."',
    },
    'ottoman': {
        'emoji': '🕌', 'ru': 'Османская империя', 'en': 'Ottoman Empire', 'historical': True, 'dark': False,
        'setting': ('a 16th-century Ottoman palace in Istanbul: the harem, the sultan\'s chambers, a marble hammam, a terrace over '
                    'the Bosphorus, rose gardens; candles and oil lamps, silk and velvet; she is the favourite concubine '
                    '(haseki), he is the sultan or a pasha; no modern technology, no phones, no cars, no cafes, no modern clothes'),
        'outfits': ['a velvet kaftan with gold embroidery over a fitted corset and silk harem trousers, gold jewelry',
                    'a sheer chiffon concubine gown with a deep neckline and a belt of gold coins'],
        'locations': ['an Ottoman sultan harem chamber with marble arches, silk canopies, Persian carpets, embroidered cushions, candles and oil lamps', 'a white carved marble Ottoman hammam with clouds of steam, copper bowls, water, light falling from the dome', 'an Ottoman palace terrace by the Bosphorus with marble columns, cypress trees, an oriental fountain, a view of the strait and minarets', "the Ottoman favourite's chambers at night with velvet divans, gold trays of pomegranates, sheer curtains, oil lamps", 'an Ottoman palace rose garden with a carved gazebo, blooming roses and oriental lanterns'],
        'buttons': [('🕌 Покои султана / Гарем', 'Sultan chambers / Harem', 'an Ottoman sultan harem chamber with marble arches, silk canopies, Persian carpets, embroidered cushions, candles and oil lamps'), ('♨️ Мраморный хаммам', 'Marble hammam', 'a white carved marble Ottoman hammam with clouds of steam, copper bowls, water, light falling from the dome'), ('🌊 Терраса у Босфора', 'Bosphorus terrace', 'an Ottoman palace terrace by the Bosphorus with marble columns, cypress trees, an oriental fountain, a view of the strait and minarets')],
        'plot': ('МИР: дворец Османской империи XVI века — гарем, покои, хаммам, терраса у Босфора, сад с розами. Она — '
                 'наложница и фаворитка (хасеки), он — султан или паша. Речь и детали эпохи: шёлк, бархат, золото, '
                 'шербет, гранаты, масляные лампы, евнухи и служанки за дверью, интриги гарема. Никаких телефонов, '
                 'соцсетей, машин, кафе, денег-карт и современной одежды. В режиме «Без цензуры» — откровенная, '
                 'горячая, чувственная близость двух взрослых по взаимному согласию: шёлк соскальзывает, жар хаммама, '
                 'её шёпот «повелитель»; подробно и смело, без жестокости и принуждения.'),
        'intro_ru': 'Масляные лампы дрожат за шёлковым балдахином, пахнет розовой водой. Я опускаю глаза и улыбаюсь: «Повелитель, ты наконец пришёл в мои покои…»',
        'intro_en': 'Oil lamps tremble behind the silk canopy, the air smells of rose water. I lower my eyes: "My sultan, you came to my chambers at last..."',
    },
    _nw.WORLD_ID: _nw.WORLD,
    **_xw.WORLDS,   # V3.116.24
    'custom': {
        'emoji': '✍️', 'ru': 'Свой мир', 'en': 'Custom World', 'historical': False, 'dark': False,
        'setting': '', 'outfits': [], 'locations': [], 'buttons': [],
        'intro_ru': 'Я оглядываюсь вокруг — всё именно так, как ты придумал. С чего начнём нашу историю?',
        'intro_en': 'I look around — everything is exactly as you imagined. Where does our story begin?',
    },
}
# V3.96.0: story chapters. A chapter opens by the number of messages in the world; each new chapter
# unlocks world outfits (my_world_wear.CHAPTER_WARDROBE). (messages needed, ru, en, what happens now)
CHAPTERS: dict[str, list[tuple]] = {
    'zombie': [
        (0, 'Убежище', 'The Shelter', 'the barricaded flat, one blanket for two, the night watch; they get used to each other'),
        (15, 'Вылазка', 'The Supply Run', 'a run to the pharmacy and the dead mall; she finds new clothes and shows them to him'),
        (35, 'Сигнал', 'The Signal', 'the old radio catches a voice about the safe zone «Северный» behind the river; hope and fear'),
        (60, 'Дорога', 'The Road', 'an old pickup from the gas station, a motel with one bed, the metro shelter with strangers'),
        (90, 'Блокпост', 'The Checkpoint', 'an empty military checkpoint, a map and the last bridge; he decides if they cross'),
        (125, 'Ферма', 'The Farm', 'a quiet farmhouse beyond the city, the first calm night, «а если мы останемся тут навсегда»'),
    ],
    _nw.WORLD_ID: list(_nw.CHAPTERS),
    **_xw.CHAPTERS,   # V3.116.24
}
CHAPTERS.update(_sw.extra_chapters())   # V3.116.53: medieval, dark fantasy, space… got six chapters with their story


def chapter_of(world: dict | None) -> int:
    """0-based chapter index of a world by its message count; -1 when the world has no chapters."""
    ch = CHAPTERS.get((world or {}).get('world_id') or '')
    if not ch:
        return -1
    n = int((world or {}).get('msg_count') or 0)
    return max(i for i, c in enumerate(ch) if n >= c[0])


def chapter_info(world: dict | None, lang: str = 'ru') -> dict | None:
    i = chapter_of(world)
    if i < 0 or is_free(world):
        return None
    ch = CHAPTERS[world['world_id']]
    nxt = ch[i + 1][0] if i + 1 < len(ch) else None
    n = int(world.get('msg_count') or 0)
    return {'n': i + 1, 'total': len(ch), 'title': ch[i][2 if lang == 'en' else 1],
            'left': max(0, nxt - n) if nxt is not None else 0, 'last': nxt is None}


def chapter_line(world: dict) -> str:
    i = chapter_of(world)
    if i < 0 or is_free(world):
        return ''
    ch = CHAPTERS[world['world_id']]
    line = f"CURRENT CHAPTER {i + 1}/{len(ch)} «{ch[i][1]}»: {ch[i][3]}. Play this chapter now; do not jump ahead."
    if int(world.get('msg_count') or 0) == ch[i][0] and i > 0:
        line += (' The chapter JUST STARTED: in this reply move the story there naturally in one or two sentences, '
                 'and if she found new clothes, she mentions them with a playful hint.')
    elif i + 1 < len(ch):
        line += f" Later the story leads to «{ch[i + 1][1]}»: you may drop a small hint, never rush it."
    return line


def mech_line(world: dict | None) -> str:
    """V3.116.26: the live rule of a world (the lot of the day, the Night clock, the costume, her island clothes)
    plus the bought world look she has on now; '' when the world has neither."""
    if not world:
        return ''
    parts = [_xw.mech_line(world.get('world_id'), world.get('uid') or '', max(0, chapter_of(world)),
                           location_key(world))]
    if world.get('worn_outfit'):
        from services import my_world_wear as _w
        look = _w.wear_prompt(world.get('world_id'), world['worn_outfit'])
        if look:
            parts.append(f'SHE IS WEARING the look he bought her in this world: {look}. She mentions it now and then '
                         '(how it fits, how it feels), until the story or a private scene takes it off.')
    if world.get('world_id') == 'life':   # V3.116.44: MODE NTR | NTS, the meters, HE KNOWS
        try:
            from services import mode_life as _ml
            parts.append(_ml.prompt_line(world))
        except Exception:
            pass
    return ' '.join(p for p in parts if p)


PRESET_ORDER = ['default', 'medieval', 'dark_fantasy', *_xw.ADMIN_ONLY, 'virus', 'life', 'space', 'cyberpunk', 'pirates', _nw.WORLD_ID, 'zombie',
                'stalker', 'arctic', 'heatwave', *_xw.NEW_IDS, *_xw.LATEST, 'japan', 'ottoman', 'custom']   # V3.116.26: +7 worlds
NEW_WORLD_IDS = frozenset(_xw.NEW_IDS) | frozenset(_xw.OPENED) | frozenset(_xw.LATEST)   # V3.116.24: a «NEW» badge in the world list
DEFAULT_NAMES = {'ru': 'Наш мир', 'en': 'Real World'}
CUSTOM_CHIPS = {
    'ru': ['Дикий Запад', 'Древний Египет', 'Открытие Америки', 'Древний Рим', 'Париж 1920-х'],
    'en': ['Wild West', 'Ancient Egypt', 'Age of Discovery', 'Ancient Rome', '1920s Paris'],
}
# modern quick activities hidden outside the real world; the strip dice and location buttons stay.
MODERN_ACTIVITIES = ('yoga', 'cafe_date', 'rps')


def world_name(world_id: str, lang: str = 'ru') -> str:
    lang = 'en' if lang == 'en' else 'ru'
    if world_id in (None, '', DEFAULT):
        return DEFAULT_NAMES[lang]
    w = WORLDS.get(world_id)
    return f"{w['emoji']} {w[lang]}" if w else DEFAULT_NAMES[lang]


def his_roles(world_id: str | None, lang: str = 'ru') -> list[dict]:
    """V3.116.42: the role chips he can pick in the world sheet ({'t': chip title, 'v': text for the roles field})."""
    en = lang == 'en'
    return [{'t': r[2] if en else r[0], 'v': r[3] if en else r[1]}
            for r in (WORLDS.get(world_id or '') or {}).get('his_roles') or ()]


def catalog(lang: str = 'ru', admin: bool = False) -> list[dict]:
    out = []
    for wid in PRESET_ORDER:
        if wid == DEFAULT:
            out.append({'id': wid, 'emoji': '🏙', 'name': DEFAULT_NAMES['en' if lang == 'en' else 'ru']})
        elif wid in ADMIN_ONLY_WORLDS:
            if admin:   # V3.116.42: only the owner sees these two worlds for now
                w = WORLDS[wid]
                out.append({'id': wid, 'emoji': w['emoji'], 'name': w['en' if lang == 'en' else 'ru'],
                            'new': True, 'admin': True, 'roles': his_roles(wid, lang)})
        else:
            w = WORLDS[wid]
            row = {'id': wid, 'emoji': w['emoji'], 'name': w['en' if lang == 'en' else 'ru'],
                   'new': wid in NEW_WORLD_IDS, 'prem': wid in PREMIUM_WORLDS,   # V3.116.51: 💎 in the list
                   'story': has_modes(wid)}   # V3.116.74: a tap asks «Сюжет / Свободная игра»
            if row['story']:
                row['looks'] = has_closed_looks(wid)
            if w.get('his_roles'):   # V3.116.51: ☣️ 💍 keep their role chips for everyone
                row['roles'] = his_roles(wid, lang)
            out.append(row)
    return out


# ───────────────────────── state ─────────────────────────

def _cfg(row) -> dict:
    try:
        d = json.loads(row.custom_config_json or '{}')
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def _view(row) -> dict | None:
    if row is None or row.world_id in (None, '', DEFAULT):
        return None
    base = WORLDS.get(row.world_id)
    if not base:
        return None
    cfg = _cfg(row)
    custom = row.world_id == 'custom'
    kept = ((cfg.get('kept') or {}).get(row.world_id) or {}) if isinstance(cfg.get('kept'), dict) else {}
    return {
        'world_id': row.world_id,
        'lang': row.lang or 'ru',
        'custom_prompt': row.world_custom_prompt or '',
        'roles': row.roles or '',
        'memory': row.world_memory or '',
        'historical': bool(cfg.get('is_historical')) if custom else base['historical'],
        'dark': base['dark'] or (custom and bool(cfg.get('is_dark'))),
        'setting': (row.world_custom_prompt or '') if custom else base['setting'],
        'outfits': list(cfg.get('custom_outfits_en') or []) if custom else list(base['outfits']),
        'locations': list(cfg.get('custom_locations_en') or []) if custom else list(base['locations']),
        'quick_buttons': list(cfg.get('quick_buttons') or []),
        'custom_scenes': list(cfg.get('custom_scenes') or []) if custom else [],
        'hairstyle': str(cfg.get('custom_hairstyle_en') or '') if custom else '',
        'location_key': (str(cfg.get('current_location') or PLACE_WORLDS[row.world_id][1])
                         if row.world_id in PLACE_WORLDS else ''),
        'unlocked_outfits': [str(x) for x in (cfg.get('unlocked_outfits') or [])][:20],
        'worn_outfit': str(cfg.get('worn_outfit') or '')[:8],   # V3.116.26: a bought world look she has on
        'uid': str(row.telegram_id or ''),
        'character_id': row.character_id,
        'msg_count': int(row.msg_count or 0),
        # V3.116.74: «Сюжет» (default) or «Свободная игра», its messages and the looks they opened
        'mode': ('free' if cfg.get('mode') == 'free' else 'story') if has_modes(row.world_id) else '',
        'free_msgs': int(kept.get('msgs') or 0),
        'free_open': [str(x) for x in (kept.get('open') or [])],
        'started_at': row.started_at,
        'run': max(1, int(cfg.get('run') or 1)),   # V3.116.46: the run (забег) number — «📖 Память» per run
        # V3.116.44: «Mode: Life» — NTR | NTS, the meters and what he read in her phone (the chat prompt line)
        'life': (cfg.get('life') if isinstance(cfg.get('life'), dict) else {}) if row.world_id == 'life' else None,
        # V3.116.47: «👁 Риск разоблачения» of a story world (the run's thread, fork and crisis; V3.116.52 — «Сталкер»)
        'risk': (cfg.get('risk') if isinstance(cfg.get('risk'), dict) else None)
                if row.world_id in _STORY_IDS else None,
        # V3.116.48: the plot of a story world (forks, the ending) and «Дежавю» of a new run
        'plot': (cfg.get('plot') if isinstance(cfg.get('plot'), dict) else None) if row.world_id in _STORY_IDS else None,
        'deja': (cfg.get('deja') if isinstance(cfg.get('deja'), dict) else None) if row.world_id in _STORY_IDS else None,
    }


def get_world(telegram_id, character_id: str) -> dict | None:
    """Active non-default world for this pair, or None (real world)."""
    try:
        with SessionLocal() as s:
            row = s.execute(select(UserWorld).where(
                UserWorld.telegram_id == str(int(telegram_id)), UserWorld.character_id == character_id)).scalar_one_or_none()
            return _view(row)
    except Exception:
        _log.warning('my_world get failed', exc_info=True)
        return None


def in_world(telegram_id) -> bool:
    """True when the user has a non-default world with any heroine (modern daily hooks go quiet)."""
    try:
        with SessionLocal() as s:
            row = s.execute(select(UserWorld.id).where(
                UserWorld.telegram_id == str(int(telegram_id)), UserWorld.world_id != DEFAULT).limit(1)).first()
            return row is not None
    except Exception:
        return False


def set_world(telegram_id, character_ids, world_id: str, *, roles: str = '', custom_prompt: str = '',
              config: dict | None = None, lang: str = 'ru', mode: str = 'story') -> bool:
    """Persist the world for every given heroine (Duo = both share it). ``default`` clears the story."""
    if world_id != DEFAULT and world_id not in WORLDS:
        return False
    if not world_allowed(world_id, telegram_id):   # V3.116.42: admin-only worlds
        return False
    tg = str(int(telegram_id))
    ids = [c for c in (character_ids if isinstance(character_ids, (list, tuple)) else [character_ids]) if c]
    now = datetime.utcnow()
    # V3.116.46: every pick of a world opens a new run (забег) with a clean «📖 Память»
    runs = {}
    if world_id != DEFAULT:
        from services import world_story as _ws
        runs = {cid: _ws.last_run(tg, cid, world_id) + 1 for cid in ids}
    try:
        with SessionLocal() as s:
            for cid in ids:
                row = s.execute(select(UserWorld).where(
                    UserWorld.telegram_id == tg, UserWorld.character_id == cid)).scalar_one_or_none()
                if row is None:
                    row = UserWorld(telegram_id=tg, character_id=cid)
                    s.add(row)
                # V3.116.74: what he keeps per world survives the exit and a new run. Bought «Новый Свет» looks
                # lived only in the run's config and were lost on leaving the world.
                old = _cfg(row)
                kept = old.get('kept') if isinstance(old.get('kept'), dict) else {}
                if row.world_id == _nw.WORLD_ID and old.get('unlocked_outfits'):
                    nwk = kept.setdefault(_nw.WORLD_ID, {})
                    nwk['bought'] = sorted(set(nwk.get('bought') or []) | {str(x) for x in old['unlocked_outfits']})
                row.world_id = world_id
                row.roles = (roles or '')[:400]
                row.world_custom_prompt = (custom_prompt or '')[:300]
                _cfg_new = dict(config or {})
                if cid in runs:
                    _cfg_new['run'] = runs[cid]
                if kept:
                    _cfg_new['kept'] = kept
                bought = (kept.get(world_id) or {}).get('bought') if world_id == _nw.WORLD_ID else None
                if bought:
                    _cfg_new['unlocked_outfits'] = sorted(set(_cfg_new.get('unlocked_outfits') or []) | set(bought))
                if has_modes(world_id):
                    _cfg_new['mode'] = 'free' if mode == 'free' else 'story'
                row.custom_config_json = json.dumps(_cfg_new, ensure_ascii=False)
                row.world_memory = ''
                row.msg_count = 0
                row.lang = 'en' if lang == 'en' else 'ru'
                row.started_at = now
                row.updated_at = now
            s.commit()
        # V3.100.0: the old everyday scene digest («глинтвейн дома») must not pull the new world back
        try:
            from services import scene_memory
            from services.user_service import ensure_user
            uid = ensure_user(int(telegram_id))
            for cid in ids:
                scene_memory.forget(uid, cid)
        except Exception:
            _log.warning('my_world scene forget failed', exc_info=True)
        if runs:   # V3.116.46: the run's first lines in «📖 Память»
            try:
                from services import world_story as _ws
                for cid in ids:
                    _ws.run_started(tg, cid, get_world(tg, cid))
            except Exception:
                _log.warning('world_story start failed', exc_info=True)
        return True
    except Exception:
        _log.warning('my_world set failed', exc_info=True)
        return False


def set_mode(telegram_id, character_ids, mode: str) -> bool:
    """V3.116.74: switch «Сюжет» ↔ «Свободная игра» in the running world; no progress is lost."""
    if mode not in MODES:
        return False
    tg = str(int(telegram_id))
    ids = [c for c in (character_ids if isinstance(character_ids, (list, tuple)) else [character_ids]) if c]
    done = []
    try:
        with SessionLocal() as s:
            for cid in ids:
                row = s.execute(select(UserWorld).where(
                    UserWorld.telegram_id == tg, UserWorld.character_id == cid)).scalar_one_or_none()
                if row is None or not has_modes(row.world_id):
                    continue
                cfg = _cfg(row)
                cfg['mode'] = mode
                row.custom_config_json = json.dumps(cfg, ensure_ascii=False)
                row.updated_at = datetime.utcnow()
                done.append(cid)
            s.commit()
    except Exception:
        _log.warning('my_world set_mode failed', exc_info=True)
        return False
    if done and mode == 'story':   # a run started in free play has no chapter line in «📖 Память» yet
        try:
            from services import world_story as _ws
            for cid in done:
                w = get_world(tg, cid)
                _ws.chapter_started(tg, cid, w, chapter_of(w) + 1)
        except Exception:
            _log.warning('world_story chapter failed', exc_info=True)
    return bool(done)


def _open_next_outfit(telegram_id, character_id: str) -> str:
    """Free play: one more of the closed looks opens, in wardrobe order; '' when none are closed."""
    try:
        from services import my_world_wear
        world = get_world(telegram_id, character_id)
        nxt = next((r['id'] for r in my_world_wear.wardrobe_items(world) if r.get('locked')), '')
        if not nxt:
            return ''
        with SessionLocal() as s:
            row = s.execute(select(UserWorld).where(
                UserWorld.telegram_id == str(int(telegram_id)), UserWorld.character_id == character_id)).scalar_one()
            cfg = _cfg(row)
            kept = _kept(cfg, row.world_id)
            kept['open'] = [*(kept.get('open') or []), nxt]
            kept['new'] = [*(kept.get('new') or []), nxt]   # not told about yet
            row.custom_config_json = json.dumps(cfg, ensure_ascii=False)
            s.commit()
        return nxt
    except Exception:
        _log.warning('my_world free outfit failed', exc_info=True)
        return ''


def take_new_outfits(telegram_id, character_id: str, lang: str = 'ru') -> list[str]:
    """Names of the looks free play opened that he has not been told about yet."""
    try:
        with SessionLocal() as s:
            row = s.execute(select(UserWorld).where(
                UserWorld.telegram_id == str(int(telegram_id)), UserWorld.character_id == character_id)).scalar_one_or_none()
            if row is None:
                return []
            cfg = _cfg(row)
            new = list(((cfg.get('kept') or {}).get(row.world_id) or {}).get('new') or [])
            if not new:
                return []
            _kept(cfg, row.world_id)['new'] = []
            row.custom_config_json = json.dumps(cfg, ensure_ascii=False)
            s.commit()
        from services import my_world_wear
        rows = my_world_wear.wardrobe_items(get_world(telegram_id, character_id), lang)
        return [r['name'] for r in rows if r['id'] in new]
    except Exception:
        _log.warning('my_world new outfits failed', exc_info=True)
        return []


def intro_text(world_id: str, lang: str = 'ru', roles: str = '') -> str:
    w = WORLDS.get(world_id)
    if not w:
        return ''
    if world_id == 'life' and roles:   # V3.116.51: «😈 Её любовник» — her first line is to her lover
        try:
            from services import mode_life as _ml
            if _ml.is_lover(roles):
                return _ml.lover_intro(lang)
        except Exception:
            pass
    many = w.get('intros_en' if lang == 'en' else 'intros_ru')
    return random.choice(many) if many else w['intro_en' if lang == 'en' else 'intro_ru']


def set_location(telegram_id, character_ids, key: str) -> bool:
    """V3.116.6: save the picked place for the pair (a Duo's two girls share it). V3.116.11: in «Новый Свет» the first
    visit to Curacao / the French mansion / Florida also opens that shore's costume for good."""
    if not is_place_key(key):
        return False
    tg = str(int(telegram_id))
    ids = [c for c in (character_ids if isinstance(character_ids, (list, tuple)) else [character_ids]) if c]
    done = False
    _nw_cids: list = []
    try:
        with SessionLocal() as s:
            for cid in ids:
                row = s.execute(select(UserWorld).where(
                    UserWorld.telegram_id == tg, UserWorld.character_id == cid)).scalar_one_or_none()
                if row is None or row.world_id not in PLACE_WORLDS or key not in PLACE_WORLDS[row.world_id][0]:
                    continue
                cfg = _cfg(row)
                cfg['current_location'] = key
                _reg = _nw.regional_unlock(key) if row.world_id == _nw.WORLD_ID else ''
                if _reg and _reg not in (cfg.get('unlocked_outfits') or []):
                    cfg['unlocked_outfits'] = list(cfg.get('unlocked_outfits') or []) + [_reg]
                row.custom_config_json = json.dumps(cfg, ensure_ascii=False)
                row.updated_at = datetime.utcnow()
                done = True
                if row.world_id == _nw.WORLD_ID:
                    _nw_cids.append(cid)
            s.commit()
    except Exception:
        _log.warning('my_world set_location failed', exc_info=True)
        return False
    if done:   # V3.116.46: «📍 Новое место» in «📖 Память» (the same place twice in a run is kept once)
        try:
            from services import world_story as _ws
            for cid in ids:
                _ws.place_visited(tg, cid, get_world(tg, cid), key)
        except Exception:
            _log.warning('world_story place failed', exc_info=True)
    # V3.116.23: the first visit to a New World shore opens its looks in the 180-outfit wardrobe for good
    for cid in _nw_cids:
        try:
            from services import wardrobe180 as _w180
            _w180.unlock_place(telegram_id, cid, key)
        except Exception:
            _log.warning('wardrobe180 place unlock failed', exc_info=True)
    return done


def unlock_outfit(telegram_id, character_ids, outfit_id: str) -> bool:
    """V3.116.11: a bought «Новый Свет» look stays in the pair's collection for good (a Duo's two girls share it)."""
    if outfit_id not in _nw.BY_ID:
        return False
    tg = str(int(telegram_id))
    ids = [c for c in (character_ids if isinstance(character_ids, (list, tuple)) else [character_ids]) if c]
    done = False
    try:
        with SessionLocal() as s:
            for cid in ids:
                row = s.execute(select(UserWorld).where(
                    UserWorld.telegram_id == tg, UserWorld.character_id == cid)).scalar_one_or_none()
                if row is None or row.world_id != _nw.WORLD_ID:
                    continue
                cfg = _cfg(row)
                have = list(cfg.get('unlocked_outfits') or [])
                if outfit_id not in have:
                    cfg['unlocked_outfits'] = have + [outfit_id]
                    row.custom_config_json = json.dumps(cfg, ensure_ascii=False)
                    row.updated_at = datetime.utcnow()
                done = True
            s.commit()
    except Exception:
        _log.warning('my_world unlock_outfit failed', exc_info=True)
        return False
    if done:   # V3.116.46: «👗 Наряд» in «📖 Память»
        try:
            from services import world_story as _ws
            for cid in ids:
                _ws.add_event(tg, cid, get_world(tg, cid), 'outfit', 'Новый наряд: ' + str(_nw.BY_ID[outfit_id][2]))
        except Exception:
            _log.warning('world_story outfit failed', exc_info=True)
    return done


def set_worn(telegram_id, character_ids, item_id: str) -> bool:
    """V3.116.26: the world look she has on now ('' takes it off); her dressed photos in this world use it.
    The caller checks that he owns it (services/world_wear_shop)."""
    tg = str(int(telegram_id))
    ids = [c for c in (character_ids if isinstance(character_ids, (list, tuple)) else [character_ids]) if c]
    item_id = str(item_id or '')[:8]
    done = False
    try:
        with SessionLocal() as s:
            for cid in ids:
                row = s.execute(select(UserWorld).where(
                    UserWorld.telegram_id == tg, UserWorld.character_id == cid)).scalar_one_or_none()
                if row is None or row.world_id in ('default', None):
                    continue
                cfg = _cfg(row)
                if item_id:
                    cfg['worn_outfit'] = item_id
                else:
                    cfg.pop('worn_outfit', None)
                row.custom_config_json = json.dumps(cfg, ensure_ascii=False)
                row.updated_at = datetime.utcnow()
                done = True
            s.commit()
    except Exception:
        _log.warning('my_world set_worn failed', exc_info=True)
        return False
    return done


def location_buttons(world: dict, lang: str = 'ru') -> list[dict]:
    """2-3 quick location buttons: the preset's own, or the custom config's quick_buttons."""
    if world.get('world_id') in PLACE_WORLDS:   # V3.116.6: fixed places, the saved one is marked
        cur = location_key(world)
        return [{'key': k, 'label': ru if lang != 'en' else en, 'prompt': bg, 'active': k == cur}
                for k, (ru, en, bg) in PLACE_WORLDS[world['world_id']][0].items()]
    if world['world_id'] == 'custom':
        locs = world.get('locations') or []
        out = []
        for i, label in enumerate((world.get('quick_buttons') or [])[:3]):
            out.append({'label': str(label)[:40], 'prompt': locs[i % len(locs)] if locs else str(label)})
        return out
    w = WORLDS[world['world_id']]
    btns = list(w['buttons'])
    if len(btns) > 3:   # a big preset rotates: the first stays, two more change every time
        btns = btns[:1] + random.sample(btns[1:], 2)
    return [{'label': ru if lang != 'en' else en, 'prompt': p} for ru, en, p in btns[:3]]


# ───────────────────────── MiniMax ─────────────────────────

def prompt_block(world: dict) -> str:
    """English system block for MiniMax; the user's language rule is added elsewhere."""
    parts = [f"MY WORLD — the story takes place in: {world['setting'] or 'a world the user invented'}."]
    if world['world_id'] == 'custom' and world.get('custom_prompt'):
        parts.append(f"The user described it as: {world['custom_prompt']}.")
    _his = bool((WORLDS.get(world.get('world_id') or '') or {}).get('his_roles'))
    if world.get('roles'):
        parts.append(f"HIS ROLE (he picked it himself; you keep your own role from the plot): {world['roles']}."
                     if _his else f"Roles: {world['roles']}.")
    elif _his:
        parts.append(HIS_ROLE_EMPTY_EN)
    if world.get('memory'):
        parts.append(f"World memory (what already happened): {world['memory']}")
    everyday = world.get('world_id') in EVERYDAY_WORLDS
    parts.append(EVERYDAY_RULE_EN if everyday else WORLD_RULE_EN)
    parts.append(EVERYDAY_LORE_RULE if everyday else WORLD_LORE_RULE)
    if world.get('world_id') in NO_CIVILIZATION_WORLDS:
        parts.append(NO_MODERN_LIFE_RULE)
    preset = WORLDS.get(world.get('world_id') or '') or {}
    if preset.get('plot'):   # V3.116.74: free play keeps the premise and drops the chapter list
        parts.append(_FREE_PLOT_CUT.sub('', preset['plot']) if is_free(world) else preset['plot'])
    if is_free(world):
        parts.append(FREE_PLAY_RULE)
    if preset.get('safety'):
        parts.append(preset['safety'])
    if chapter_line(world):
        parts.append(chapter_line(world))
    if _wp.hot_start_line(world):   # V3.116.17: a hot moment already in the first chapter
        parts.append(_wp.hot_start_line(world))
    if mech_line(world):   # V3.116.26: the live rule of the world (the lot, the Night clock, the costume…)
        parts.append(mech_line(world))
    if world.get('world_id') == _nw.WORLD_ID:   # V3.116.11: the shore's lore and who the [NPC] is there
        parts.append(_nw.prompt_lines(world))
    elif location_key(world):
        _story = MEDIEVAL_LOCATION_STORY.get(location_key(world)) or _wp.STORY.get(location_key(world), '')
        parts.append(f'CURRENT PLACE (he picked it in the world bar): {_story}. '
                     'The scene happens here until he moves it; describe only this place and its era-true objects.')
    if world.get('world_id') in _STORY_IDS and not is_free(world):   # V3.116.52: every story world («Новый Свет», «Сталкер: Зона»)
        from services import world_risk as _wr   # V3.116.47: «👁 Риск разоблачения» — steps at the door, fork, crisis
        _rl = _wr.prompt_line(world, world.get('risk_state') or world.get('risk'))
        if _rl:
            parts.append(_rl)
        from services import world_plot as _wpl   # V3.116.48: the crossroads, the finale, the epilogue, «Дежавю»
        _pl = _wpl.prompt_line(world, world.get('plot_state'))
        if _pl:
            parts.append(_pl)
    parts.append(EVERYDAY_EXPLICIT_RULE if everyday else WORLD_EXPLICIT_RULE)
    parts.append(FANTASY_BEINGS_RULE)
    parts.append('HIS MOVES WIN: when he writes what happens (also in the third person), follow his scene exactly; '
                 'the chapter and the world plot are only a backdrop, never a reason to refuse or change his events.')
    return '\n'.join(parts)


_JSON = re.compile(r'\{.*\}', re.S)


def parse_custom_config(raw: str) -> dict:
    try:
        m = _JSON.search(raw or '')
        d = json.loads(m.group(0)) if m else {}
    except Exception:
        d = {}
    if not isinstance(d, dict):
        d = {}
    return {
        'custom_outfits_en': [str(x)[:160] for x in (d.get('custom_outfits_en') or [])][:10],
        'custom_locations_en': [str(x)[:120] for x in (d.get('custom_locations_en') or [])][:8],
        'custom_scenes': _clean_scenes(d.get('custom_scenes')),
        'is_historical': bool(d.get('is_historical')),
        'custom_hairstyle_en': str(d.get('custom_hairstyle_en') or '')[:140],
        'quick_buttons': [str(x)[:40] for x in (d.get('quick_buttons') or [])][:2],
    }


def _clean_scenes(raw) -> list[dict]:
    """6-8 photo scenes of a custom world: {label (user language, leading emoji), prompt (English), private}."""
    out = []
    for x in (raw if isinstance(raw, list) else []):
        if not isinstance(x, dict):
            continue
        label, prompt = str(x.get('label') or '').strip()[:40], str(x.get('prompt') or '').strip()[:160]
        if label and prompt:
            out.append({'label': label, 'prompt': prompt, 'private': bool(x.get('private'))})
    return out[:8]


async def generate_custom_config(text: str, lang: str = 'ru') -> dict:
    """ONE MiniMax JSON call: era-accurate outfits and locations for a custom world."""
    from services.llm_provider_service import generate_text
    sys = ('You design a story setting for an adult roleplay photo series (all characters are adults). Reply with ONLY '
           'a JSON object with keys: custom_outfits_en (8-10 sexy, glamorous outfits strictly true to this era, ordered from modest to most revealing, '
           'English), custom_locations_en (6-8 locations of the era, English), custom_scenes (6-8 photo scenes of this world: '
           'an array of objects {label: short button label with one leading emoji, prompt: English place description, '
           'private: false for 3-4 ordinary places and true for 3-4 intimate private places like a bedchamber, bath or candlelit room}), is_historical (true if the setting '
           'predates modern technology), custom_hairstyle_en (one era-true sexy hairstyle, English, max 15 words), quick_buttons (2 short location button labels in '
           + ('English' if lang == 'en' else 'Russian') + ', each with one leading emoji).')
    try:
        r = await generate_text([{'role': 'system', 'content': sys}, {'role': 'user', 'content': (text or '')[:200]}],
                                max_tokens=900, temperature=0.7, purpose='my_world_config')
        cfg = parse_custom_config(getattr(r, 'text', '') or str(r))
    except Exception:
        _log.warning('my_world custom config failed', exc_info=True)
        cfg = parse_custom_config('')
    return cfg


def bump_and_due(telegram_id, character_id: str) -> bool:
    """Count one message in the world; True when world_memory is due (every MEMORY_EVERY messages)."""
    try:
        with SessionLocal() as s:
            row = s.execute(select(UserWorld).where(
                UserWorld.telegram_id == str(int(telegram_id)), UserWorld.character_id == character_id)).scalar_one_or_none()
            if row is None or row.world_id in (None, '', DEFAULT):
                return False
            cfg = _cfg(row)
            free = has_modes(row.world_id) and cfg.get('mode') == 'free'
            kept = _kept(cfg, row.world_id)
            if free:   # V3.116.74: the story stands still; these messages open the looks instead
                kept['msgs'] = int(kept.get('msgs') or 0) + 1
                row.custom_config_json = json.dumps(cfg, ensure_ascii=False)
            else:
                row.msg_count = int(row.msg_count or 0) + 1
            free_msgs = int(kept.get('msgs') or 0)
            wid = row.world_id
            s.commit()
            due = (int(row.msg_count or 0) + free_msgs) % MEMORY_EVERY == 0
        if free and free_msgs % FREE_OUTFIT_STEP == 0:
            _open_next_outfit(telegram_id, character_id)
        track(telegram_id, 'my_world_messages', world_id=wid)
        return due
    except Exception:
        return False


def take_new_chapter(telegram_id, character_id: str) -> int:
    """Chapter number (1-based) he has not been told about yet, or 0; remembers it as seen."""
    try:
        with SessionLocal() as s:
            row = s.execute(select(UserWorld).where(
                UserWorld.telegram_id == str(int(telegram_id)), UserWorld.character_id == character_id)).scalar_one_or_none()
            w = _view(row)
            cur = chapter_of(w) + 1 if w else 0
            if cur <= 0:
                return 0
            cfg = _cfg(row)
            seen = int(cfg.get('chapter_seen') or 1)
            if cur <= seen:
                return 0
            cfg['chapter_seen'] = cur
            row.custom_config_json = json.dumps(cfg, ensure_ascii=False)
            s.commit()
        track(telegram_id, 'my_world_chapter', world_id=w['world_id'], chapter=cur)
        return cur
    except Exception:
        _log.warning('my_world chapter failed', exc_info=True)
        return 0


def top_block(world: dict) -> str:
    """V3.100.0: the active world at the very top of the system prompt (it used to sit under the profile and 20
    old everyday messages, and GLM went back to the old flat and mulled wine)."""
    preset = WORLDS.get(world.get('world_id') or '') or {}
    name = preset.get('ru') or 'свой мир'
    parts = [f"[АКТИВНЫЙ МИР И СЦЕНАРИЙ] Сейчас вы в мире «{name}»: {world.get('setting') or 'мир, который он придумал'}.",
             (EVERYDAY_TOP_RU if world.get('world_id') in EVERYDAY_WORLDS else
              'Окружение, угрозы, предметы, одежда и твои реплики на 100% подчиняются этому миру. Не скатывайся в обычную '
              'бытовуху (кафе, работа, офис, глинтвейн, обычная квартира, магазины, такси), если это противоречит миру. '
              'Старые сообщения до начала этого мира — только память о том, кто вы друг другу, не место действия.'),
             'Другие люди этого мира (напарники, выжившие, встречные) говорят сами — своим блоком [NPC: Имя].',
             'События ведёт ОН: его сюжетный ход (в том числе от третьего лица) главнее главы и плана мира — '
             'мир задаёт декорации, а не то, что случится.']
    if world.get('roles') and preset.get('his_roles'):   # V3.116.42: her role stays, his is his own choice
        her = preset['roles_ru']
        if world.get('world_id') == 'life':   # V3.116.51: he plays her lover — she is Андрей's wife
            try:
                from services import mode_life as _ml
                her = _ml.her_role_ru(world.get('roles')) or her
            except Exception:
                pass
        parts.append(her)
        parts.append(f"Его роль (он выбрал её сам): {world['roles']}.")
    elif world.get('roles'):
        parts.append(f"Роли: {world['roles']}.")
    elif preset.get('roles_ru'):   # V3.107.0: a sexy era role, so the talk sounds like this world
        parts.append(preset['roles_ru'])
    if preset.get('safety'):
        parts.append(preset['safety'])
    if is_free(world):
        parts.append('СВОБОДНАЯ ИГРА: сюжета и глав сейчас нет — не веди историю сама, иди за ним.')
    if chapter_line(world):
        parts.append(chapter_line(world))
    if _wp.hot_start_line(world):   # V3.116.17: a hot moment already in the first chapter
        parts.append(_wp.hot_start_line(world))
    if mech_line(world):
        parts.append(mech_line(world))
    try:   # V3.116.46: «📖 Память» of this run — chapter retellings, key moments, the people and what they know
        from services import world_story as _ws
        _mem = _ws.prompt_lines(world)
        if _mem:
            parts.append('\n' + _mem)
    except Exception:
        _log.warning('world_story prompt lines failed', exc_info=True)
    return ' '.join(parts)


def reminder(world: dict) -> str:
    """Short line right before his last message: the world beats the inertia of the history."""
    preset = WORLDS.get(world.get('world_id') or '') or {}
    if world.get('world_id') in EVERYDAY_WORLDS:   # V3.116.26: today's city with one twist
        return (f"[МИР «{preset.get('ru')}» — отвечай внутри этого мира и его правила (сюжет, глава, текущее место). "
                'Обычная жизнь из старой переписки — только память, а не сюжет.]')
    return (f"[МИР ФАНТАЗИИ «{preset.get('ru') or 'свой мир'}» — отвечай внутри этого мира: его место, угрозы, предметы и одежда. "
            'Никакой обычной бытовухи из старой переписки.]')


async def refresh_memory(telegram_id, character_id: str, history: list[dict]) -> None:
    from services.llm_provider_service import generate_text
    world = get_world(telegram_id, character_id)
    if not world or not history:
        return
    sys = ('Summarize the roleplay so far into 4-5 short factual bullet points (places, events, promises, '
           'what each person wears). English, max 90 words, no commentary.')
    convo = '\n'.join(f"{m.get('role')}: {str(m.get('content'))[:300]}" for m in history[-16:])
    try:
        r = await generate_text([{'role': 'system', 'content': sys}, {'role': 'user', 'content': convo}],
                                max_tokens=220, temperature=0.4, purpose='my_world_memory')
        mem = (getattr(r, 'text', '') or '').strip()[:700]
        if mem:
            with SessionLocal() as s:
                row = s.execute(select(UserWorld).where(
                    UserWorld.telegram_id == str(int(telegram_id)), UserWorld.character_id == character_id)).scalar_one_or_none()
                if row:
                    row.world_memory = mem
                    row.updated_at = datetime.utcnow()
                    s.commit()
    except Exception:
        _log.warning('my_world memory refresh failed', exc_info=True)


# ───────────────────────── photos (Seedream gate) ─────────────────────────

def activate(telegram_id, character_id: str) -> dict | None:
    """Load the active world into WORLD_CTX for this request; ``finalize`` then tags every photo prompt."""
    w = get_world(telegram_id, character_id) if telegram_id else None
    if w is not None:
        try:
            from services.photo_service import get_relationship_level
            w['level'] = int(get_relationship_level(int(telegram_id), character_id) or 1)
        except Exception:
            w['level'] = 1
        w['_user_key'] = (str(telegram_id), character_id)
    WORLD_CTX.set(w)
    try:   # V3.116.25: her figure today (✨ Фигура / 🎒) — finalize writes it into the photo prompt
        from services import body_fx
        body_fx.activate(telegram_id, character_id, w)
    except Exception:
        pass
    return w


def photo_tags(world: dict | None, edit: bool = False, duo: bool = False) -> tuple[str, str]:
    """(positive line, negative line) for a Seedream prompt in this world; ('', '') in the real world."""
    if not world:
        return '', ''
    from services import my_world_wear as _w
    # V3.116.42: a world may give the photo only its places («Гоблины»: the frame shows only her, not the clan)
    _set = (WORLDS.get(world.get('world_id') or '') or {}).get('photo_setting') or world.get('setting')
    if (not edit and _set and ':' in _set and (WORLDS.get(world.get('world_id') or '') or {}).get('photo_setting')
            and ((OVERRIDE.get() or {}).get('location') or location_key(world))):
        # V3.116.49 (owner: «Кровать в кафе»): «today's big city: a flat, an office, a café, a hotel room…» — with his
        # place picked, the list of the other places leaves; the world's look (before the colon) stays
        _set = _set.split(':', 1)[0].strip()
    pos = [f"SETTING: {_set}." if _set else '', GLAMOUR_POSITIVE + '.']
    if not edit:   # an Undress edit keeps the reference photo's own place, clothes and hair — the same setting
        ov = OVERRIDE.get() or {}
        if ov.get('outfit'):
            outfit = ov['outfit']
        elif not PRIVATE_SCENE.get() and _xw.place_outfit(world['world_id'], location_key(world)):
            # V3.116.26: «Шкаф» — in a costume scene she wears that costume until the scene is played out
            outfit = _xw.place_outfit(world['world_id'], location_key(world))
        elif not PRIVATE_SCENE.get() and world.get('worn_outfit') and _w.wear_prompt(world['world_id'],
                                                                                      world['worn_outfit']):
            # V3.116.26: the world look he bought her in Магазин → Одежда stays on in dressed frames
            outfit = _w.wear_prompt(world['world_id'], world['worn_outfit'])
        elif world['world_id'] == 'medieval':   # V3.116.6: five looks by level, nude only in a private frame
            outfit = medieval_outfit(world.get('level') or 1, bool(PRIVATE_SCENE.get()))
        elif world['world_id'] == _nw.WORLD_ID:   # V3.116.11: owned looks by level, the shore's costume on its shore
            outfit = _nw.photo_outfit(world, bool(PRIVATE_SCENE.get()))
        elif not PRIVATE_SCENE.get() and _w.OUTFIT_TIERS.get(world['world_id']):
            # dressed scene: the look follows the relationship level (3 tiers) and never repeats the last one
            outfit = _w.pick_tier_outfit(world['world_id'], world.get('level') or 1, world.get('_user_key'))
        elif world['world_id'] == 'zombie':
            outfit = ZOMBIE_OUTFIT
        elif world.get('outfits'):
            outfit = random.choice(world['outfits'])
        else:
            outfit = ''
        hair = _w.hairstyle(world)
        if not duo:
            try:   # V3.116.33: «💇 Причёска» (24 h) — his pick beats the world's hairstyle too
                from services import hair_pick as _hpk
                _uk = world.get('_user_key') or ('', '')
                hair = _hpk.prompt_for(int(_uk[0] or 0), str(_uk[1] or '')) or hair
            except Exception:
                pass
        if outfit:
            pos.append(('OUTFIT (both women wear this, revealing and glamorous): ' if duo else 'OUTFIT (fits this world): ')
                       + outfit + '.')
        if hair:
            pos.append(('HAIRSTYLE (both women, hair colour unchanged): ' if duo else 'HAIRSTYLE (hair colour unchanged): ')
                       + hair + '.' + ('' if duo else ' This is her one and only hairstyle in the frame.'))
        if duo:
            pos.append('BOTH WOMEN keep their own faces from the references, with flawless glowing skin, a gorgeous '
                       'seductive face and large natural breasts; neither looks plain or like a peasant.')
        if ov.get('location'):
            pos.append('LOCATION: ' + ov['location'] + '.')
        elif location_key(world):   # V3.116.6: the place he picked in the world bar is the background of every photo
            pos.append('LOCATION: ' + PLACE_WORLDS[world['world_id']][0][location_key(world)][2] + '.')
        elif world.get('locations') or _w.SCENES.get(world.get('world_id') or ''):
            # V3.107.0: the world's scene places join the pool, private ones only for a private frame
            _priv = bool(PRIVATE_SCENE.get())
            pool = list(world.get('locations') or []) + [x[5] for x in _w.SCENES.get(world.get('world_id') or '', [])
                                                         if bool(x[4]) == _priv]
            pos.append('LOCATION: ' + random.choice(pool) + '.')
        if world.get('world_id') == 'ottoman':
            pos.append('ERA STYLE: ' + OTTOMAN_POSITIVE + '.')
    neg = []
    if not edit and not PRIVATE_SCENE.get():
        neg.append(DRESSED_NEGATIVE)
    if world.get('historical'):
        neg.append(ANTI_MODERN_NEGATIVE)
    if world.get('world_id') == 'medieval':
        neg.append(MEDIEVAL_MODERN_NEGATIVE)
        if location_key(world) in OUTDOOR_LOCATIONS and not edit:
            neg.append('indoor room, bedroom, ceiling, walls')
    if world.get('world_id') in _wp.PLACES and location_key(world) in _wp.OUTDOOR and not edit:
        neg.append(_wp.OUTDOOR_NEGATIVE)   # V3.116.17: an outdoor place of the other worlds — no room around her
    if world.get('world_id') == _nw.WORLD_ID:
        neg.append(_nw.NEGATIVE)
        if location_key(world) in _nw.OUTDOOR and not edit:
            neg.append(_nw.OUTDOOR_NEGATIVE)
    if world.get('dark'):
        neg.append(DARK_NEGATIVE)
    if world.get('world_id') == 'ottoman':
        neg.append(OTTOMAN_NEGATIVE)
    return ' '.join(p for p in pos if p), ', '.join(neg)


# ───────────────────────── analytics ─────────────────────────

def track(telegram_id, event: str, **meta) -> None:
    try:
        from models.app_models import User
        from services.analytics_service import track_event
        with SessionLocal() as s:
            uid = s.execute(select(User.id).where(User.telegram_id == str(int(telegram_id)))).scalar_one_or_none()
        track_event(uid, event, metadata=meta)
    except Exception:
        _log.debug('my_world track failed', exc_info=True)

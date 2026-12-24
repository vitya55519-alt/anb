"""V3.75.2: «Без цензуры» and «Мой мир» share one pipeline; hair, wardrobe, scenes, gifts and level-up follow the world."""
import pathlib

from services import micro_gifts, my_world, my_world_wear
from services.seedream_prompt import finalize

ROOT = pathlib.Path(__file__).resolve().parent.parent
MAIN = (ROOT / 'main.py').read_text(encoding='utf-8')
HTML = (ROOT / 'webapp' / 'index.html').read_text(encoding='utf-8')


def _world(wid='medieval', **kw):
    w = {'world_id': wid, 'historical': wid in ('medieval', 'dark_fantasy', 'pirates', 'japan'), 'dark': False,
         'setting': 'a medieval kingdom', 'outfits': ['a tight laced velvet corset dress'],
         'locations': ['a castle bedchamber'], 'hairstyle': ''}
    w.update(kw)
    return w


def _run(prompt, world):
    tok = my_world.WORLD_CTX.set(world)
    try:
        return finalize(prompt)
    finally:
        my_world.WORLD_CTX.reset(tok)


UNCENSORED = (
    "PRIVATE PLACE OVERRIDE: she wears only lingerie in this frame. The real setting is her bathroom.\n"
    "PHOTO IDENTITY: Lana, age 26 fashion designer, long sleek dark chestnut-brown hair, blue eyes, black latex jumpsuit\n"
    "Location: Bedroom\nLingerie: a triangle lace bralette, in nude beige.\nHAIRSTYLE: high sleek ponytail\n"
    "WARDROBE: skinny jeans and a hoodie\nPOSE: kneeling on the bed\n")


def test_uncensored_medieval_applies_world_to_seedream():
    out = _run(UNCENSORED, _world())
    pos, neg = out.split('\nAvoid:')[0], out.split('\nAvoid:')[-1]
    assert 'medieval' in pos and 'braid' in pos
    for bad in ('bralette', 'jumpsuit', 'jeans', 'hoodie', 'bathroom', 'sleek ponytail', 'Location: Bedroom'):
        assert bad not in pos
    assert 'dark chestnut-brown hair' in pos          # hair colour stays
    for tok in ('wristwatch', 'modern bra', 'zipper', 'latex', 'modern hairstyle', 'tumbler'):
        assert tok in neg


def test_world_hairstyles_cover_all_presets():
    for wid in ('medieval', 'dark_fantasy', 'space', 'cyberpunk', 'pirates', 'zombie', 'japan'):
        assert my_world_wear.HAIRSTYLES[wid]
    assert 'kanzashi' in my_world_wear.HAIRSTYLES['japan'][0]
    assert my_world_wear.hairstyle({'world_id': 'custom', 'hairstyle': 'a Roman braided crown'}) == 'a Roman braided crown'
    cfg = my_world.parse_custom_config('{"custom_hairstyle_en": "a Victorian chignon", "is_historical": true}')
    assert cfg['custom_hairstyle_en'] == 'a Victorian chignon'


def test_duo_frame_gets_one_world_look_for_both_women():
    out = _run("TWO WOMEN IN FRAME: two girls together.\nPHOTO IDENTITY: both women\n", _world())
    assert 'both women wear this' in out and 'BOTH WOMEN keep their own faces' in out
    assert 'large natural breasts' in out and 'HAIRSTYLE (both women' in out


def test_undress_edit_is_not_rewritten():
    out = _run("EDIT THE REFERENCE photo: take off the dress.\nWARDROBE: keep\n", _world())
    assert 'WARDROBE: keep' in out and 'OUTFIT' not in out


def test_tapped_outfit_and_scene_override_the_random_pick():
    tok = my_world.OVERRIDE.set({'outfit': 'a queen gown', 'location': 'a grand throne room'})
    try:
        out = _run("PHOTO IDENTITY: Lana\n", _world())
    finally:
        my_world.OVERRIDE.reset(tok)
    assert 'a queen gown' in out and 'a grand throne room' in out and 'castle bedchamber' not in out


def test_wardrobe_is_a_text_list_per_world():
    items = my_world_wear.wardrobe_items(_world(), 'ru')
    assert [(i['name'], i['price']) for i in items][:2] == [('Бархатное платье с корсетом', 300), ('Тонкая льняная сорочка', 400)]
    assert len(items) >= 8
    assert my_world_wear.wardrobe_items(_world('medieval'), 'en')[0]['name'] == 'Velvet corset dress'
    custom = my_world_wear.wardrobe_items({'world_id': 'custom', 'outfits': ['a Roman stola', 'a toga dress', 'a laurel gown']})
    assert [i['price'] for i in custom] == [300, 350, 400]
    assert my_world_wear.wardrobe_items(None) == []
    assert 'renderWorldWardrobe' in HTML and '/webapp/api/world/outfit' in HTML
    assert "app.router.add_post('/webapp/api/world/outfit'" in MAIN


def test_photo_scenes_cover_every_world_with_private_ones():
    # V3.116.3 (#299): the owner asked for ten more scenes in every world
    for wid in my_world_wear.SCENES:
        sc = my_world_wear.scene_items(_world(wid), 'ru')
        private = sum(1 for s in sc if s['private'])
        assert len(sc) >= 10 and len(sc) * 0.3 <= private <= len(sc) * 0.6, (wid, len(sc), private)
    names = {s['name'] for s in my_world_wear.scene_items(_world(), 'ru')}
    assert {'В тронном зале', 'В таверне', 'У камина в покоях (18+)', 'В одной сорочке при свечах (18+)'} <= names
    assert 'data-wscene' in HTML and 'world_scene' in MAIN


def test_gifts_in_a_world_have_no_coffee_or_sparkling():
    titles = ' '.join(g['title'] for g in micro_gifts.catalog(_world(), 'ru'))
    assert 'Кофе' not in titles and 'игристое' not in titles
    assert [g['peaches'] for g in micro_gifts.catalog(_world(), 'ru')] == [50, 30, 150, 75]
    plain = ' '.join(g['title'] for g in micro_gifts.catalog())
    assert 'Кофе' in plain and 'Кубок' not in plain
    assert micro_gifts.reply_line('playful', 'w_scarf')


def test_level_up_in_a_world_has_no_modern_places():
    i = MAIN.index('_in_world = await asyncio.to_thread(_mw_lv.get_world')
    seg = MAIN[i:i + 900]
    assert 'Она стала ещё откровеннее с тобой в этом мире' in seg
    assert "elif unlocks:" in seg


def test_my_world_card_row_is_styled_like_its_neighbours():
    row = HTML[HTML.index('id="charWorld"') - 60:HTML.index('id="charWorld"') + 300]
    assert 'charblock foldable' in row and 'charWorldVal' in row and '<button' not in row


def test_world_prompt_covers_intimate_scenes():
    block = my_world.prompt_block({'world_id': 'medieval', 'setting': 'a medieval kingdom', 'memory': '', 'roles': ''})
    assert 'intimate and uncensored scenes' in block

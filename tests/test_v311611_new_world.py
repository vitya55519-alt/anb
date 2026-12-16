"""V3.116.11: «🌎 Новый Свет: Куба, Тортуга и Флорида» — 6 chapters, 9 places (photo backgrounds, outdoor handling),
5 era looks + 3 shore costumes (auto unlock on the first visit / for peaches), the shore's lore and [NPC] in the prompt."""
import pathlib

from services import my_world as mw, new_world as nw, npc_partner as npp, my_world_wear as ww
from services.seedream_prompt import finalize

ROOT = pathlib.Path(__file__).resolve().parent.parent
MAIN = (ROOT / 'main.py').read_text(encoding='utf-8')
HTML = (ROOT / 'webapp' / 'index.html').read_text(encoding='utf-8')
KEYS = ['havana_tavern', 'governor_hacienda', 'galleon_deck', 'captain_cabin', 'tortuga_port', 'curacao_harbor',
        'french_mansion', 'florida_tribe', 'uncharted_cove']
BASE = 'Photo of her in the bedroom, indoor, soft light on the ceiling and walls.\nAvoid: blur'


def _w(key='havana_tavern', level=1, msgs=0, owned=()):
    return {'world_id': nw.WORLD_ID, 'historical': True, 'dark': False, 'setting': nw.WORLD['setting'],
            'outfits': [], 'locations': [], 'hairstyle': '', 'location_key': key, 'level': level, 'msg_count': msgs,
            'unlocked_outfits': list(owned)}


def _run(prompt, world, private=False):
    tok, ptok = mw.WORLD_CTX.set(world), mw.PRIVATE_SCENE.set(private)
    try:
        return finalize(prompt)
    finally:
        mw.PRIVATE_SCENE.reset(ptok)
        mw.WORLD_CTX.reset(tok)


def test_world_name_and_six_chapters():
    assert nw.WORLD_ID in mw.WORLDS and nw.WORLD_ID in mw.PRESET_ORDER
    assert mw.world_name(nw.WORLD_ID) == '🌎 Новый Свет: Куба, Тортуга и Флорида'
    assert [c[1] for c in mw.CHAPTERS[nw.WORLD_ID]] == [
        'Душная ночь в испанской Гаване', 'Побег на рассвете и курс в открытое море', 'Вольная бухта Тортуги',
        'Контрабандисты Кюрасао и шёлк Сан-Доминго', 'Дикий берег Флориды и костры племени', 'Хозяева Нового Света']
    assert mw.chapter_info(_w(msgs=40))['n'] == 3 and mw.chapter_info(_w())['total'] == 6


def test_nine_places_backgrounds_and_outdoor_flags():
    assert list(nw.NEW_WORLD_LOCATION_BACKGROUNDS) == KEYS
    assert nw.OUTDOOR == {'galleon_deck', 'tortuga_port', 'curacao_harbor', 'florida_tribe', 'uncharted_cove'}
    btns = mw.location_buttons(_w('tortuga_port'), 'ru')
    assert [b['key'] for b in btns] == KEYS and [b['key'] for b in btns if b['active']] == ['tortuga_port']
    assert btns[0]['label'] == '🇪🇸 Таверна в Гаване' and btns[-1]['label'] == '🏝️ Дикая лагуна'
    for k in KEYS:
        out = _run(BASE, _w(k))
        assert nw.LOCATIONS[k][2][:60] in out, k
        assert 'motorboat, yacht, sunglasses' in out and 'wristwatch' in out
        body = '\n'.join(l for l in out.split('\n') if not l.startswith(('WORLD PLACE', 'Avoid', 'LOCATION:')))
        if k in nw.OUTDOOR:
            assert 'bedroom' not in body and 'ceiling' not in body and 'walls' not in body, k
            assert 'indoor room, bedroom, ceiling, walls' in out
        else:
            assert 'indoor room, bedroom, ceiling, walls' not in out


def test_place_saved_and_shore_costumes_open_on_first_visit():
    tg = 99011611
    assert mw.set_world(tg, ['nw_a', 'nw_b'], nw.WORLD_ID)
    w = mw.get_world(tg, 'nw_a')
    assert w['location_key'] == 'havana_tavern' and w['unlocked_outfits'] == []
    rows = {r['id']: r for r in ww.wardrobe_items(w, 'ru')}
    assert len(rows) == 8 and not rows['nw1']['locked'] and rows['nw_nl']['locked'] and rows['nw_nl']['price'] == 50
    for key, oid in (('curacao_harbor', 'nw_nl'), ('french_mansion', 'nw_fr'), ('florida_tribe', 'nw_fl')):
        assert mw.set_location(tg, ['nw_a', 'nw_b'], key)
        for cid in ('nw_a', 'nw_b'):
            w = mw.get_world(tg, cid)
            assert w['location_key'] == key and oid in w['unlocked_outfits']
            assert not {r['id']: r for r in ww.wardrobe_items(w)}[oid]['locked']
    assert mw.set_location(tg, ['nw_a'], 'curacao_harbor')
    assert mw.get_world(tg, 'nw_a')['unlocked_outfits'].count('nw_nl') == 1
    assert not mw.set_location(tg, ['nw_a'], 'tavern')        # a medieval place is not a New World place
    assert mw.set_world(tg, ['m_x'], 'medieval') and not mw.set_location(tg, ['m_x'], 'tortuga_port')


def test_base_looks_open_by_chapter_or_peaches():
    rows = {r['id']: r for r in nw.wardrobe_rows(_w(), 'ru')}
    assert [rows[i]['price'] for i in ('nw2', 'nw3', 'nw4', 'nw5')] == [50, 50, 75, 100]
    assert rows['nw4']['unlock'].startswith('Откроется в главе 5') and rows['nw2']['buy']
    got = nw.unlocked(_w(msgs=125))
    assert {'nw1', 'nw2', 'nw3', 'nw4', 'nw5'} <= got
    tg = 99011612
    assert mw.set_world(tg, ['nw_c'], nw.WORLD_ID) and mw.unlock_outfit(tg, ['nw_c'], 'nw3')
    assert 'nw3' in nw.unlocked(mw.get_world(tg, 'nw_c'))
    assert not mw.unlock_outfit(tg, ['nw_c'], 'bogus')


def test_photo_look_by_level_shore_costume_and_nude_only_private():
    assert 'Spanish colonial dress' in nw.photo_outfit(_w(level=10), False)          # only the start look owned
    all_base = ('nw2', 'nw3', 'nw4', 'nw5')
    assert 'wet clinging' in nw.photo_outfit(_w(level=10, owned=all_base), False)    # nude never in a dressed frame
    assert 'completely nude' in nw.photo_outfit(_w(level=10, owned=all_base), True)
    assert 'mantilla' in nw.photo_outfit(_w(level=3, owned=all_base), False)
    assert 'Flemish lace' in nw.photo_outfit(_w('curacao_harbor', owned=('nw_nl',)), False)
    out = _run(BASE, _w('florida_tribe', owned=('nw_fl',)))
    assert 'deerskin suede' in out


def test_shore_lore_and_npc_role_in_prompt():
    for k, words in (('havana_tavern', 'SPANISH RULE'), ('tortuga_port', 'TORTUGA'), ('curacao_harbor', 'DUTCH CURACAO'),
                     ('french_mansion', 'FRENCH PLANTATION'), ('florida_tribe', 'WILD FLORIDA')):
        b = mw.prompt_block(_w(k))
        assert words in b and nw.NPC_ROLE[k] in b and 'STRICTLY NO ANACHRONISMS' in b, k
    assert 'pirate captain or a quartermaster' in mw.prompt_block(_w('tortuga_port'))
    assert 'chief or a warrior of the tribe' in mw.prompt_block(_w('florida_tribe'))
    ad = npp.relationship_adapter(_w('french_mansion'), 'mar_married', 'boring')
    assert 'French marquis' in ad and 'Новый Свет' in ad and 'motorboats' in ad
    on = npp.prompt_block('mar_married', 'boring', True, 'secret', world=_w('tortuga_port'))
    assert 'pirate captain' in on


def test_app_and_endpoints():
    assert 'my_world.is_place_key(key)' in MAIN and "'unlocked': _names" in MAIN
    assert "my_world.unlock_outfit" in MAIN and "'private_only'" in MAIN
    assert 'Новый наряд в гардеробе' in HTML and 'it.locked && !it.buy' in HTML

"""V3.116.6: «Средневековье» — six places saved per pair, the place is the photo background, 5 looks, Мачеха adapter."""
import pathlib

from services import my_world as mw, npc_partner as npp
from services.seedream_prompt import finalize

ROOT = pathlib.Path(__file__).resolve().parent.parent
MAIN = (ROOT / 'main.py').read_text(encoding='utf-8')
HTML = (ROOT / 'webapp' / 'index.html').read_text(encoding='utf-8')
KEYS = ['tavern', 'hayloft', 'bathhouse', 'hearth_bedroom', 'forest_stream', 'manor']


def _run(prompt, world, private=False):
    tok, ptok = mw.WORLD_CTX.set(world), mw.PRIVATE_SCENE.set(private)
    try:
        return finalize(prompt)
    finally:
        mw.PRIVATE_SCENE.reset(ptok)
        mw.WORLD_CTX.reset(tok)


def _world(key='tavern', level=1):
    return {'world_id': 'medieval', 'historical': True, 'dark': False, 'setting': 'a medieval kingdom',
            'outfits': ['x'], 'locations': ['a castle bedchamber'], 'hairstyle': '', 'location_key': key, 'level': level}


def test_location_is_saved_per_pair_and_defaults_to_tavern():
    tg = 99011661
    assert mw.set_world(tg, ['m_01', 'm_02'], 'medieval')
    assert mw.get_world(tg, 'm_01')['location_key'] == 'tavern'
    assert mw.set_location(tg, ['m_01', 'm_02'], 'hayloft')
    for cid in ('m_01', 'm_02'):
        w = mw.get_world(tg, cid)
        assert w['location_key'] == 'hayloft'
        btns = mw.location_buttons(w, 'ru')
        assert [b['key'] for b in btns] == KEYS and [b['key'] for b in btns if b['active']] == ['hayloft']
        assert btns[0]['label'] == '🍺 Таверна у тракта'
        assert 'hayloft above the stable' in mw.prompt_block(w)
    assert not mw.set_location(tg, ['m_01'], 'spaceship')
    assert mw.set_world(tg, ['m_03'], 'zombie') and not mw.set_location(tg, ['m_03'], 'tavern')
    assert mw.get_world(tg, 'm_03')['location_key'] == 'zb_barricade'   # V3.116.17: zombie has its own places
    assert "body.get('action') == 'location'" in MAIN and "action: 'location'" in HTML


def test_every_photo_uses_the_picked_background_and_bans_modern_rooms():
    base = 'Photo of her.\nSCENE: a cozy modern apartment bedroom.\nCAMERA/POSE: full body.'
    for key in KEYS:
        out = _run(base, _world(key))
        bg = mw.MEDIEVAL_LOCATION_BACKGROUNDS[key][2]
        assert out.startswith('WORLD PLACE') and bg in out.split('\n')[0], key
        assert 'modern apartment' not in out.split('Avoid')[0]
        assert mw.MEDIEVAL_MODERN_NEGATIVE in out
    priv = _run('Photo of her.\nCAMERA/POSE: lying on the bed.', _world('bathhouse'), private=True)
    assert 'oak barrel tub' in priv.split('\n')[0]


def test_forest_stream_has_no_indoor_words():
    out = _run('Photo of her in the bedroom, indoors.\nSCENE: bedroom.\nLIGHT: soft indoor light from the ceiling lamp.\n'
               'CAMERA/POSE: full body.', _world('forest_stream'))
    body = out.split('Avoid')[0].lower()
    assert 'forest clearing' in body and 'bedroom' not in body and 'indoor' not in body and 'ceiling' not in body
    assert 'indoor room, bedroom, ceiling' in out
    assert 'bedroom' in _run('Photo of her in the bedroom.\nCAMERA/POSE: full body.', _world('manor')).split('Avoid')[0]


def test_five_level_looks_nude_only_in_private_frames():
    assert [mw.medieval_outfit_step(lv, False) for lv in range(1, 11)] == [1, 1, 2, 2, 3, 3, 4, 4, 4, 4]
    assert [mw.medieval_outfit_step(lv, True) for lv in range(1, 11)] == [1, 1, 2, 2, 3, 3, 4, 4, 5, 5]
    dressed = _run('Photo of her.\nCAMERA/POSE: full body.', _world('tavern', level=10))
    assert 'completely nude' not in dressed and 'wet clinging sheer white linen shift' in dressed
    assert 'completely nude' in _run('Photo of her.\nCAMERA/POSE: full body.', _world('tavern', level=10), private=True)
    assert 'tavern keeper dress' in _run('Photo of her.\nCAMERA/POSE: full body.', _world('manor', level=1))
    assert all('room' not in o and 'tavern upper' not in o for o in mw.MEDIEVAL_LEVEL_OUTFITS)


def test_stepmother_adapter_in_the_medieval_world():
    w = _world('tavern')
    on = npp.prompt_block('mar_married', 'stepmom', True, 'secret', world=w)
    assert '[WORLD + RELATIONSHIP ADAPTER]' in on and 'common room of the tavern' in on and 'no blood tie' in on
    assert 'phones' in on and 'TV' in on and '[NPC: Отец]' in on
    off = npp.prompt_block('mar_married', 'stepmom', False, 'secret', world=w)
    assert '[WORLD + RELATIONSHIP ADAPTER]' in off
    assert npp.relationship_adapter({'world_id': 'zombie'}, 'mar_married', 'stepmom') == ''
    assert npp.relationship_adapter(w, 'free', None) == ''
    assert 'horses in the yard' in npp.relationship_adapter(_world('hayloft'), 'mar_married', 'stepmom')

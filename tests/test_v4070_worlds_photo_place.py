"""V3.107.0: three richer worlds, the world place leads the photo, «хочу тебя увидеть на заправке» is a photo request."""
from services import my_world as mw, my_world_wear as ww, seedream_prompt as sp
from services.photo_service import parse_photo_request


def test_three_worlds_have_20_outfits_8_hairstyles_10_scenes_and_roles():
    for wid in ('medieval', 'dark_fantasy', 'space'):
        assert len(ww.WARDROBE[wid]) == 30 and len({x[1] for x in ww.WARDROBE[wid]}) == 30   # V3.116.3: +10
        assert len(ww.HAIRSTYLES[wid]) == 8 and len(ww.SCENES[wid]) == 20
        assert all(x[4].endswith('no coat, no bag') or 'no bag' in x[4] for x in ww.WARDROBE[wid])
        w = mw.WORLDS[wid]
        assert w['plot'].startswith('STORY OF THIS WORLD') and len(w['intros_ru']) == 5 and w['roles_ru']
        assert w['roles_ru'] in mw.top_block({'world_id': wid, 'setting': w['setting']})
    assert 'never blood' in mw.WORLDS['dark_fantasy']['plot']


def test_world_place_leads_and_scene_lines_leave():
    tok = mw.WORLD_CTX.set({'world_id': 'zombie', 'setting': 'zombie world', 'level': 3, 'locations': ['a bunker']})
    ov = mw.OVERRIDE.set({'location': 'an empty roadside gas station by an old pickup'})
    try:
        out = sp.finalize('Photo of her.\nSCENE: a cozy cafe.\nSEASON/WEATHER: winter snow.\nCAMERA/POSE: waist-up selfie.')
    finally:
        mw.OVERRIDE.reset(ov)
    assert out.startswith('WORLD PLACE (the only background') and 'gas station' in out.split('\n')[0]
    assert 'cozy cafe' not in out and 'winter snow' not in out
    out2 = sp.finalize('Photo.\nSCENE: a sunny sandy beach by the sea (the place he asked for).\nCAMERA/POSE: full body.')
    assert out2.split('\n')[0].endswith('a sunny sandy beach by the sea.')
    assert mw.OVERRIDE.get() is None
    mw.WORLD_CTX.reset(tok)


def test_see_you_at_a_place_is_a_photo_request():
    r = parse_photo_request('хочу тебя увидеть на заправке')
    assert r and 'gas station' in r.location and r.customized
    assert parse_photo_request('покажись на пляже').location.startswith('a sunny sandy beach')
    assert parse_photo_request('хотел бы увидеть тебя в бассейне').location.startswith('a hotel swimming pool')
    for t in ('рад тебя видеть', 'тебя видеть приятно', 'как дела'):
        assert parse_photo_request(t) is None, t

"""V3.99.0: a bought outfit's try-on photo shows exactly that outfit — no coat, scarf, tights or bag over it."""
from pathlib import Path

from services import photo_service as ps, my_world as mw, wardrobe_catalog as wc
from services.seedream_prompt import finalize, TRYON_OUTFIT


def _p(req):
    return finalize(ps._build_prompt(req, 0, seedream=True, relationship_level=5, character_id='angelina_01'))


def test_regular_wardrobe_tryon_leads_with_the_item():
    it = next(i for i in wc.ITEMS if i.id == 'lbd')
    tok = TRYON_OUTFIT.set(it.prompt)
    try:
        p = _p(ps.PhotoRequest(scene=it.tryon, clothing=it.prompt))
    finally:
        TRYON_OUTFIT.reset(tok)
    assert p.split('\n')[0].startswith('WARDROBE TRY-ON') and it.prompt in p.split('\n')[0]
    for gone in ('SEASON/WEATHER:', 'PUBLIC DRESS CODE:', '\nWARDROBE:', 'bag in hand'):
        assert gone not in p
    assert p.count('WARDROBE TRY-ON') == 1


def test_world_outfit_tryon_and_summer_setting():
    w = {'world_id': 'zombie', 'msg_count': 0, 'setting': mw.WORLDS['zombie']['setting'], 'outfits': [], 'locations': [],
         'historical': False, 'dark': True, 'level': 5}
    t1, t2 = mw.WORLD_CTX.set(w), mw.OVERRIDE.set({'outfit': 'OUTFIT_X'})
    try:
        p = _p(ps.PhotoRequest(scene='outfit'))
    finally:
        mw.WORLD_CTX.reset(t1); mw.OVERRIDE.reset(t2)
    assert 'nothing over it: OUTFIT_X' in p and 'SEASON/WEATHER' not in p
    assert 'winter' not in mw.WORLDS['zombie']['setting']
    assert 'TRYON_OUTFIT.set(item.prompt)' in Path('main.py').read_text(encoding='utf-8')


def test_plain_photo_untouched():
    p = _p(ps.PhotoRequest(scene='mirror'))
    assert 'WARDROBE TRY-ON' not in p and 'SEASON/WEATHER' in p

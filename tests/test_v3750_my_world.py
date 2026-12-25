import asyncio
import pathlib

from services import my_world as mw, seedream_prompt as sp

ROOT = pathlib.Path(__file__).resolve().parent.parent


def _tg():
    import random
    return 7_000_000_000 + random.randrange(10**6)


def test_presets_and_names():
    assert mw.PRESET_ORDER == ['default', 'medieval', 'dark_fantasy', 'goblins', 'virus', 'life', 'space', 'cyberpunk', 'pirates', 'new_world_colonies', 'zombie',
                               'stalker', 'arctic', 'heatwave', 'island', 'pompeii', 'invisible', 'wrong_number',
                               'closet', 'lottery', 'no_rules',
                               'victorian', 'vikings', 'japan', 'ottoman', 'custom']   # V3.116.24 +3, V3.116.26 +7, V3.116.79 +2
    assert mw.world_name('medieval', 'en').endswith('Medieval') and 'Средневековье' in mw.world_name('medieval')
    assert mw.world_name('default', 'en') == 'Real World'
    assert mw.CUSTOM_CHIPS['en'][0] == 'Wild West' and len(mw.CUSTOM_CHIPS['ru']) == 5   # V3.116.79: Victorian is its own world now


def test_set_get_duo_shares_world_and_exit():
    tg = _tg()
    assert mw.get_world(tg, 'a_01') is None
    assert mw.set_world(tg, ['a_01', 'b_01'], 'zombie', roles='we survive', lang='en')
    for cid in ('a_01', 'b_01'):
        w = mw.get_world(tg, cid)
        assert w['world_id'] == 'zombie' and w['dark'] and not w['historical'] and w['roles'] == 'we survive'
    assert mw.in_world(tg)
    assert mw.set_world(tg, ['a_01', 'b_01'], 'default')
    assert mw.get_world(tg, 'a_01') is None and not mw.in_world(tg)
    assert not mw.set_world(tg, 'a_01', 'nope')


def test_prompt_block_rule_and_memory():
    tg = _tg()
    mw.set_world(tg, 'a_01', 'medieval')
    w = mw.get_world(tg, 'a_01')
    w['memory'] = 'they met in a tavern'
    blk = mw.prompt_block(w)
    assert 'Stay 100% in this world. Never mention smartphones, taxis, offices, or modern tech' in blk
    assert 'they met in a tavern' in blk and 'medieval' in blk


def test_custom_config_parse_and_storage():
    raw = 'sure: {"custom_outfits_en":["a","b","c","d","e"],"custom_locations_en":["x","y"],"is_historical":true,"quick_buttons":["🏛 Форум","🛁 Термы"]}'
    cfg = mw.parse_custom_config(raw)
    assert len(cfg['custom_outfits_en']) == 5 and cfg['is_historical'] and len(cfg['quick_buttons']) == 2
    assert mw.parse_custom_config('garbage')['custom_outfits_en'] == []
    tg = _tg()
    mw.set_world(tg, 'a_01', 'custom', custom_prompt='Древний Рим', config=cfg)
    w = mw.get_world(tg, 'a_01')
    assert w['historical'] and w['outfits'][0] == 'a' and 'Древний Рим' in mw.prompt_block(w)
    assert mw.location_buttons(w)[0]['label'].startswith('🏛')


def test_seedream_tags_zombie_medieval_default():
    tg = _tg()
    base = 'Photo of a woman.\nFACE LOCK: same face.'
    WC = mw.WORLD_CTX
    WC.set(None)
    assert 'Hollywood' not in sp.finalize(base)
    mw.set_world(tg, 'a_01', 'zombie')
    mw.activate(tg, 'a_01')
    z = sp.finalize(base)
    assert 'Hollywood action heroine aesthetic' in z and any(o in z for t in __import__('services.my_world_wear', fromlist=['x']).OUTFIT_TIERS['zombie'] for o in t)
    assert 'dirty face, muddy skin' in z and 'modern clothes' not in z
    assert sp.finalize(z).count('Hollywood action heroine') == 1
    mw.set_world(tg, 'a_01', 'medieval')
    mw.activate(tg, 'a_01')
    m = sp.finalize(base)
    assert mw.ANTI_MODERN_NEGATIVE in m
    # an Undress edit keeps the reference photo's clothes and place: no new outfit line
    e = sp.finalize('EDIT THE REFERENCE PHOTO, keep everything.\ncompletely nude')
    assert 'OUTFIT' not in e and 'modern clothes' in e
    WC.set(None)


def test_chat_and_endpoint_wiring():
    cs = (ROOT / 'services/chat_service.py').read_text()
    assert 'my_world.prompt_block(_world)' in cs and 'my_world.in_world(user_id)' in cs.replace('_mw.', 'my_world.')
    mn = (ROOT / 'main.py').read_text()
    assert "add_post('/webapp/api/world'" in mn and '@_world_ctx' in mn and "'my_world_start'" in (ROOT / 'main.py').read_text()


def test_weekly_report_line():
    from services import weekly_report as wr
    line = wr._world_line({'open': 4, 'open_users': 3, 'start': 8, 'by_world': {'medieval': 5, 'zombie': 3}, 'messages': 40})[0]
    assert line.startswith('· Мой мир: открыли 4 (3 чел.) · запусков 8 (топ: Средневековье 5, Зомби-апокалипсис 3)')
    assert line.endswith('сообщений 40')


def test_generate_custom_config_falls_back_without_llm(monkeypatch):
    async def boom(*a, **k):
        raise RuntimeError('x')
    import services.llm_provider_service as lp
    monkeypatch.setattr(lp, 'generate_text', boom)
    cfg = asyncio.run(mw.generate_custom_config('Vikings', 'en'))
    assert cfg['custom_outfits_en'] == [] and cfg['is_historical'] is False

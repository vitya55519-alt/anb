import pathlib
import re

from services import my_world, my_world_wear as ww, seedream_prompt

ROOT = pathlib.Path(__file__).resolve().parent.parent
BASE = ('A photo of her in the shelter\nRelationship visual level {n}/6: figure-hugging bodycon dress, a discreet lingerie '
        'outline under fitted fabric is allowed\nCAMERA/POSE: waist-up')


def _render(level, private=False, wid='zombie', key=('1', 'milana_01')):
    world = dict(my_world.WORLDS[wid], world_id=wid, setting=my_world.WORLDS[wid]['setting'], level=level,
                 historical=my_world.WORLDS[wid]['historical'], dark=my_world.WORLDS[wid]['dark'],
                 outfits=my_world.WORLDS[wid]['outfits'], locations=my_world.WORLDS[wid]['locations'], _user_key=key)
    t1 = my_world.WORLD_CTX.set(world)
    t2 = my_world.PRIVATE_SCENE.set(private)
    try:
        return seedream_prompt.finalize(BASE.format(n=min(level, 6)))
    finally:
        my_world.WORLD_CTX.reset(t1)
        my_world.PRIVATE_SCENE.reset(t2)


def _outfit_line(prompt):
    line = next(l for l in prompt.split('\n') if 'OUTFIT (fits this world)' in l)
    return line[line.index('OUTFIT (fits this world)'):].split('HAIRSTYLE')[0]


def _pos(prompt):
    return prompt.split('\nAvoid')[0].lower()


def test_zombie_dressed_scene_levels_5_and_7_have_tier_outfit_and_no_underwear():
    for lvl, tier in ((5, 1), (7, 2)):
        p = _render(lvl)
        line = _outfit_line(p)
        assert any(o in line for o in ww.OUTFIT_TIERS['zombie'][tier]), (lvl, line)
        pos = _pos(p)
        assert not re.search(r'\bbras?\b', pos) and 'lingerie' not in pos and 'underwear' not in pos
        assert 'Relationship visual level' not in p
        neg = p.split('\nAvoid:')[-1]
        assert 'bra, underwear, lingerie, naked, topless' in neg


def test_private_scene_keeps_underwear_allowed():
    p = _render(7, private=True)
    assert 'bra, underwear, lingerie, naked, topless' not in p
    assert 'Relationship visual level' in p


def test_tiers_differ_and_never_repeat_last():
    for wid, tiers in ww.OUTFIT_TIERS.items():
        assert len(tiers) == 3 and all(len(t) == 4 for t in tiers), wid
        flat = [o for t in tiers for o in t]
        assert len(set(flat)) == 12, wid
        for o in flat:
            low = o.lower()
            assert not re.search(r'\bbras?\b', low) and 'lingerie' not in low and 'underwear' not in low, (wid, o)
    assert (ww.tier_for_level(1), ww.tier_for_level(3), ww.tier_for_level(4), ww.tier_for_level(6),
            ww.tier_for_level(7), ww.tier_for_level(10)) == (0, 0, 1, 1, 2, 2)
    seen = set()
    for lvl in (2, 5, 8):
        seen.add(ww.pick_tier_outfit('zombie', lvl, ('t', 'c')))
    assert len(seen) == 3
    last = None
    for _ in range(40):
        cur = ww.pick_tier_outfit('zombie', 5, ('rot', 'c'))
        assert cur != last
        last = cur


def test_every_world_gets_guard_in_dressed_scene():
    for wid in ww.OUTFIT_TIERS:
        p = _render(5, wid=wid, key=('2', wid))
        assert 'bra, underwear, lingerie, naked, topless' in p.split('\nAvoid:')[-1], wid
        if wid == 'medieval':   # V3.116.6: the medieval world uses its own 5-level ladder (my_world.MEDIEVAL_LEVEL_OUTFITS)
            assert any(o in _outfit_line(p) for o in my_world.MEDIEVAL_LEVEL_OUTFITS[:4]), wid
            continue
        assert any(o in _outfit_line(p) for o in ww.OUTFIT_TIERS[wid][1]), wid


def test_wrapper_marks_private_scenes():
    src = (ROOT / 'main.py').read_text()
    assert "_mw.PRIVATE_SCENE.set(True)" in src and src.count('PRIVATE_SCENE.set(True)') >= 3

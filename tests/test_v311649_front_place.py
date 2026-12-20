"""V3.116.49 (owner 20.12): «Все фото модель попой стоит в камеру — чтоб передом стояла» and «Кровать в кафе».

Rear: the ✨ Фигура rear shot came every 2nd photo (rhythm 2–3 and every photo counted twice, because ``finalize`` runs in
``_build_prompt`` and again in the SpicyAPI render), and the random pose pools carried their own back-turned poses. Now
5–7 front photos sit between two rear shots, a front frame says FACING, and the pools face the camera.

Place: the Mode: Life ``photo_setting`` listed every place of the world («a corner café … a business hotel room»), the
idea bank added its own place, and bed poses / the bed set of rear positions followed a «hotel room» word from that list
into a living room. A world photo now keeps only the world look plus his picked place."""
import asyncio
import contextvars
import re

import pytest

from services import body_fx as B, my_world as mw, photo_service as ps, private_photo_service as pps, rear_poses as rp

LIFE = 'life'
HOME = mw.PLACE_WORLDS[LIFE][0]['lf_home'][2]


def _ctx(fn):
    return contextvars.copy_context().run(fn)


def _w(wid=LIFE, key='lf_home'):
    w = mw.WORLDS[wid]
    return {'world_id': wid, 'msg_count': 2, 'setting': w['setting'], 'roles': '', 'memory': '', 'level': 5,
            'locations': list(w.get('locations') or []), 'outfits': list(w.get('outfits') or []), 'quick_buttons': [],
            'location_key': key, '_user_key': ('t49', wid), 'dark': w.get('dark'), 'historical': w.get('historical'),
            'uid': '49', 'worn_outfit': ''}


# ── «Кровать в кафе» ────────────────────────────────────────────────────

PLACE_WORDS = re.compile(r'caf[eé]|office|hotel|cinema|park|restaurant|bedroom|\bbed\b|flat\b|apartment', re.I)


def test_life_photo_setting_names_no_place():
    assert not PLACE_WORDS.search(mw.WORLDS[LIFE]['photo_setting'])


def test_world_photo_keeps_only_his_place():
    for wid in ('life', *mw.ADMIN_ONLY_WORLDS):
        w = mw.WORLDS.get(wid) or {}
        if not w.get('photo_setting'):
            continue
        key = mw.PLACE_WORLDS[wid][1]
        pos, _ = _ctx(lambda: mw.photo_tags(_w(wid, key)))
        setting = re.search(r'SETTING: ([^.]*)\.', pos).group(1)
        assert ':' not in setting and setting == w['photo_setting'].split(':')[0].strip(), wid
        assert 'LOCATION: ' + mw.PLACE_WORLDS[wid][0][key][2] in pos, wid
    pos, _ = _ctx(lambda: mw.photo_tags(_w(LIFE, 'lf_home')))
    setting = re.search(r'SETTING: ([^.]*)\.', pos).group(1)
    assert not re.search(r'caf[eé]|hotel|\bbed\b', setting, re.I) and 'LOCATION: ' + HOME in pos


def test_bed_poses_only_where_the_world_place_has_a_bed():
    bed = [p for p in ps.SPICY_POSE_POOL if ps._BEDDING.search(p)]
    assert bed
    kept = ps.drop_bedding_poses(ps.SPICY_POSE_POOL, '', 'selfie', world_place=HOME)
    assert kept and not any(ps._BEDDING.search(p) for p in kept)
    bedroom = mw.PLACE_WORLDS[LIFE][0]['lf_bedroom'][2]
    assert set(bed) <= set(ps.drop_bedding_poses(ps.SPICY_POSE_POOL, '', 'selfie', world_place=bedroom))


def test_world_place_text_follows_the_world_bar():
    def run():
        mw.WORLD_CTX.set(_w(LIFE, 'lf_home'))
        return ps._world_place_text()
    assert _ctx(run) == HOME
    assert _ctx(ps._world_place_text) == ''


def test_rear_positions_read_only_the_world_place():
    living = f'WORLD PLACE (the only background): {HOME}\nSETTING: a business hotel room, a café.'
    assert rp.rear_pool(living) == rp.ANY
    assert rp.rear_pool('WORLD PLACE (x): a cosy modern bedroom with a big bed\nfoo') == rp.ANY + rp.BED
    assert rp.rear_pool('PLACE: a hotel room with a view') == rp.ANY + rp.BED   # outside a world: the old rule


def test_hands_rule_names_no_bed():
    assert not re.search(r'\bbed\b', ps.HANDS_RULE)


def test_no_idea_bank_place_inside_a_world(monkeypatch):
    from services import photo_idea_service as pis, scene_card_service
    monkeypatch.setattr(pis, 'PHOTO_IDEAS_ENABLED', True)
    monkeypatch.setattr(scene_card_service, 'scene_for', lambda *a, **k: None)
    monkeypatch.setattr(pis, 'pick_idea', lambda *a, **k: {'scene': 'selfie', 'location': 'a corner café table'})
    monkeypatch.setattr(pis, '_mark_used', lambda *a, **k: None)
    req = ps.PhotoRequest(scene='selfie')

    def in_world():
        mw.WORLD_CTX.set(_w(LIFE, 'lf_home'))
        return asyncio.run(pis.enrich_request_with_idea(1, req, character_id='zhanna_01'))

    out, src = _ctx(in_world)
    assert src is None and out.location == ''
    out, src = _ctx(lambda: asyncio.run(pis.enrich_request_with_idea(1, req, character_id='zhanna_01')))
    assert src == 'bank' and out.location == 'a corner café table'


# ── «передом стояла» ────────────────────────────────────────────────────

def test_random_pose_pools_face_the_camera():
    pools = {'POSE_POOL': ps.POSE_POOL, 'SPICY': ps.SPICY_POSE_POOL, 'PRIVATE': ps.PRIVATE_POSE_POOL,
             'PASSION_PUBLIC': ps.PASSION_PUBLIC_POSE_POOL, 'pps.PRIVATE': pps.PRIVATE_POSE_POOL}
    for name, pool in pools.items():
        for p in pool:
            assert not B._REAR_INTENT.search(p), (name, p)
    for scene in ('park', 'gym', 'mirror', 'outfit', 'embankment', 'selfie', 'home'):
        for v in ps.SHOT_VARIANTS[scene]:
            assert not B._REAR_INTENT.search(v), (scene, v)
    # his own ask still turns her: the «tease» scene and the «Вид сзади» builder pose stay rear
    assert any(B._REAR_INTENT.search(v) for v in ps.SHOT_VARIANTS['tease'])


def test_rear_rhythm_is_rare():
    assert min(B.REAR_GAP) >= 5


PROMPT = ('Photo of the same woman.\nVIEWPOINT: a third-person photo of her, seen from two metres in front of her.\n'
          'POSE NOTE: standing with one hand on her hip.\nAvoid: blur')


def _with_fx(steps, fn):
    def run():
        B.FX_CTX.set({'steps': steps, 'extra': [], 'worn_parts': set(), 'makeup': ''})
        return fn()
    return _ctx(run)


def test_front_line_on_every_non_rear_frame_while_a_butt_effect_acts():
    out = _with_fx({'butt': 4}, lambda: B.front_apply(PROMPT))
    lines = out.split('\n')
    assert lines[lines.index(next(l for l in lines if l.startswith('VIEWPOINT:'))) + 1] == B.FRONT_LINE
    assert _with_fx({'butt': 4}, lambda: B.front_apply(out)) == out                 # idempotent
    assert _with_fx({}, lambda: B.front_apply(PROMPT)) == PROMPT                     # no butt effect — untouched
    assert _with_fx({'bust': 2}, lambda: B.front_apply(PROMPT)) == PROMPT
    for special in ('EDIT THE REFERENCE image: keep her\n', 'TWO WOMEN IN FRAME: both\n', 'REAR VIEW FRAME (x): y\n',
                    'UNDRESS REVEAL: z\n'):
        assert _with_fx({'butt': 4}, lambda: B.front_apply(special + PROMPT)) == special + PROMPT
    rear_pose = PROMPT.replace('standing with one hand on her hip', 'seen from behind, looking back over her shoulder')
    assert _with_fx({'butt': 4}, lambda: B.front_apply(rear_pose)) == rear_pose      # his «сзади» stays rear
    from services import pov_photo

    def pov():
        tok = pov_photo.POV.set({'kind': 'pov'})
        try:
            return B.front_apply(PROMPT)
        finally:
            pov_photo.POV.reset(tok)
    assert _with_fx({'butt': 4}, pov) == PROMPT


def test_front_line_wording_is_positive():
    low = B.FRONT_LINE.lower()
    for bad in (' no ', 'never', 'not ', 'butt', 'behind', 'phone', 'camera phone'):
        assert bad not in low, bad
    assert 'faces the camera' in low


def test_a_decided_front_frame_is_never_counted_again(monkeypatch):
    calls = []
    monkeypatch.setattr(B, '_butt_sig', lambda *a: calls.append(a) or '4:1')

    def run():
        B.FX_CTX.set({'steps': {'butt': 4}, 'extra': [], 'worn_parts': set(), 'makeup': ''})
        B._ACTIVE.set((49, 'zhanna_01'))
        return (B.rear_pick(B.FRONT_LINE + '\n' + PROMPT),
                B.rear_pick(PROMPT.replace('standing with one hand on her hip', 'walking away from the camera')))
    assert _ctx(run) == (False, False) and calls == []


def test_finalize_twice_keeps_one_front_line():
    from services import seedream_prompt as sp

    def run():
        B.FX_CTX.set({'steps': {'butt': 4}, 'extra': [], 'worn_parts': set(), 'makeup': ''})
        once = sp.finalize(PROMPT)
        return once, sp.finalize(once)
    once, twice = _ctx(run)
    assert once.count(B.FRONT_MARK) == 1 and twice.count(B.FRONT_MARK) == 1
    assert 'REAR VIEW FRAME' not in twice

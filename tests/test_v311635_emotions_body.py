"""V3.116.35: varied faces per mood, clinic +3 (cap 4), one figure on every photo path, the sporty track suit with
both legs dressed alike, no sofa POSE NOTE in a scene frame, the «🧲 Все к ней пристают» chat style."""
import contextvars
import random


def test_faces_vary_and_sulky_pose_drops_the_smile():
    from services import mood_visual as mv
    for mood in ('aroused', 'happy', 'neutral', 'offended', 'angry'):
        assert len(set(mv.FACES[mood])) >= 6, mood
        got = {mv.face(mood, random.Random(i)) for i in range(40)}
        assert len(got) >= 4, mood
    pose = 'relaxed and natural, a soft smile at the camera, one hand in her hair'
    assert 'smile' not in mv.mood_pose(pose, 'offended')
    assert 'one hand in her hair' in mv.mood_pose(pose, 'offended')
    assert mv.mood_pose(pose, 'happy') == pose
    # one face per prompt: the mood line can carry none
    assert 'face:' not in mv.layer('offended', 'emotion', face_text='')


def test_legs_clause_only_for_full_length_bottoms():
    from services import photo_builder as pb
    assert 'both of her legs' in pb.legs_clause('black track jacket, matching full-length black track pants')
    assert pb.legs_clause('short black A-line skirt, white tee') == ''
    assert pb.legs_clause('denim shorts and a crop top') == ''
    line = pb.legs_clause('fitted jeans and a white tee')
    assert 'waist' not in line and 'bare' not in line   # finalize crops «from the waist», the scrub eats «bare»


def test_track_suit_is_sporty_not_velour():
    from data import wardrobe_more as wm
    row = next(r for r in wm.BASE_MORE if r[0] == 'base_29')
    assert 'velour' not in row[2].lower() and 'pink' not in row[2].lower()
    assert 'track pants' in row[2] and 'sneakers' in row[2]


def test_clinic_is_plus_three_and_steps_go_to_four():
    from services import body_fx as B
    assert B.CAP == 4
    for iid, part in (('clinic_lips', 'lips'), ('clinic_bust', 'bust'), ('clinic_butt', 'butt')):
        it = next(i for i in B.ORDINARY if i['id'] == iid)
        assert it['fx'] == {part: 3}, iid
    for p in B.PARTS:
        for n in (1, 2, 3, 4):
            assert B.STEP_EN[p][n] and B.STEP_RU[p][n], (p, n)


def test_every_cup_spelling_follows_the_bust_change():
    from services import body_fx as B
    line = ('an enormous round F-cup bust; BODY IDENTITY: a heavy round bust (Russian size 6, F cup); '
            'BUST LOCK: exactly F cup')
    out = B._unlock(line, {'bust': 3})
    assert 'F-cup' not in out and 'F cup' not in out and 'size 6' not in out
    assert out.count('I-cup') == 1 and out.count('I cup') == 2 and 'Russian size 9' in out
    assert 'Russian size 10' in B._unlock('Russian size 9, J cup', {'bust': 3})


def test_ensure_loads_her_figure_once_per_heroine():
    from services import body_fx as B
    calls = []

    def run():
        orig = B.current
        B.current = lambda tid, cid, world=None: (calls.append((tid, cid)) or
                                                  {'steps': {'bust': 3}, 'extra': [], 'worn_parts': set(), 'makeup': ''})
        try:
            fx = B.ensure(42, 'zhanna_01', world={'id': 'x'})
            assert fx and fx['steps'] == {'bust': 3}
            B.ensure(42, 'zhanna_01', world={'id': 'x'})
            assert calls == [(42, 'zhanna_01')]           # already loaded: no second DB read
            B.ensure(42, 'milana_01', world={'id': 'x'})
            assert calls[-1] == (42, 'milana_01')
            assert B.ensure(0, '') == B.FX_CTX.get()      # nobody to load: keep what is there
        finally:
            B.current = orig
    contextvars.copy_context().run(run)


def test_scene_frame_drops_the_pool_pose_note():
    from services import seedream_prompt as sp, photo_builder as pb

    def run():
        pb.BUILDER_CTX.set({'pose': 'standing at the kitchen counter, stirring a pan', 'scene': 'kitchen_cooking'})
        t = ('PHOTO IDENTITY: Zhanna.\nPOSE: standing at the kitchen counter.\n'
             'POSE NOTE: sitting on the floor against a sofa.\nAvoid: blur.')
        return sp.finalize(t)
    out = contextvars.copy_context().run(run)
    assert 'against a sofa' not in out


def test_magnet_chat_style():
    from services import char_voice as cv, personality_engine as pe, role_voice as rv
    assert next(iter(cv.VULGAR)) == 'magnet'
    emoji, title, _keys, card = cv.VULGAR['magnet']
    assert emoji == '🧲' and title == 'Все к ней пристают'
    assert 'Против её воли — никогда' in card and 'рассказывает' in card
    assert pe.VOICE_ARCH['magnet'] and rv.VOICE_FAMILY['magnet']
    assert any(o.get('id', o.get('value')) in ('magnet', cv.PREFIX + 'magnet') or 'magnet' in str(o)
               for o in cv.options())

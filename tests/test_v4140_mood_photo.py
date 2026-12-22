"""V3.114.0: her mood sets the pose, body language and face on every photo (owner ТЗ)."""
from services import mood_service, mood_visual as mv, photo_builder, undress_stages

MOODS = ('aroused', 'happy', 'neutral', 'offended', 'angry')


def _face_in(mood, text):
    return any(f in text for f in mv.FACES[mood])


COVER = ('arms crossed', 'covering her', 'covers her', 'hands over', 'hiding her', 'crossed over chest', 'arms folded')


def test_full_layer_for_all_five_moods():
    for m in MOODS:
        line = mv.photo_line(m)
        assert line.startswith('POSE AND EMOTION') and mv.MOOD_VISUAL_MODIFIERS[m]['full_pose_and_emotion'] in line
    assert mv.norm('calm') == 'neutral' and mv.norm(None) == 'neutral'
    # V3.116.35: the face is a fresh pick from FACES on every photo
    assert _face_in('offended', mv.layer('offended', 'full')) and _face_in('angry', mv.layer('angry', 'full'))
    assert any('pouty' in f for f in mv.FACES['offended']) and any('glare' in f for f in mv.FACES['angry'])


def test_undress_in_bad_mood_never_covers_her():
    for m in ('offended', 'angry'):
        p = undress_stages.stage_prompt(2, mood=m)
        body = p.split('\n')[1]
        assert body.startswith(mv.NUDE_LEAD)            # V3.115.1: nude tags lead in every mood
        assert mv.MOOD_VISUAL_MODIFIERS[m]['undress_pose_and_emotion'] in body
        low = mv.MOOD_VISUAL_MODIFIERS[m]['undress_pose_and_emotion'].lower()
        assert not any(c in low for c in COVER), m
        assert 'without covering body' in low and 'clear neck and jawline' in low
        assert 'natural relaxed pose' not in body          # the neutral pose gives way
        assert mv.ANATOMY_GUARD in p
    # stage 1 (partial undress): face only, no nude lead
    p1 = undress_stages.stage_prompt(1, variant='top', mood='angry')
    assert 'playful teasing smile' not in p1 and _face_in('angry', p1) and mv.NUDE_LEAD not in p1
    # no mood = old prompt
    assert 'natural relaxed pose' in undress_stages.stage_prompt(2)


def test_bad_mood_never_bends_her_neck():
    bad = ('chin raised', 'torso pulled back', 'turned slightly away', 'hands on hips')
    for m in ('offended', 'angry'):
        for k in ('full_pose_and_emotion', 'undress_pose_and_emotion'):
            t = mv.MOOD_VISUAL_MODIFIERS[m][k].lower()
            assert not any(b in t for b in bad), (m, k)


def test_closeup_keeps_the_angle_and_carries_only_the_face():
    for m in ('offended', 'angry', 'aroused'):
        for kind in ('butt', 'chest'):
            p = undress_stages.closeup_prompt(kind, mood=m)
            assert mv.face_base(m) in p and _face_in(m, p) and undress_stages.CLOSE_GUARD in p   # V3.116.69: face may crop
            for b in ('posture', 'body language', 'hands on hips', 'arms crossed', 'chin raised'):
                assert b not in mv.face_only(m)
    assert 'from behind' in undress_stages.closeup_prompt('butt', mood='offended')
    assert 'collarbones' in undress_stages.closeup_prompt('chest', mood='angry')
    fo = mv.face_only('neutral')
    assert fo.startswith('calm composed facial expression, ') and fo.split(', ', 1)[1] in mv.FACES['neutral']


def test_constructor_pose_stays_and_gets_emotion_only():
    tok = mood_service.PHOTO_MOOD.set('offended')
    try:
        spec = {'location': 'kitchen', 'outfit': 'red dress', 'pose': 'sitting on the counter', 'pose_fixed': True}
        head = photo_builder.prompt_head(spec)
        emo = mv.MOOD_VISUAL_MODIFIERS['offended']
        assert 'sitting on the counter' in head and emo['emotion_only'] in head and _face_in('offended', head)
        assert emo['full_pose_and_emotion'] not in head
        spec['pose_fixed'] = False
        assert emo['full_pose_and_emotion'] in photo_builder.prompt_head(spec)
    finally:
        mood_service.PHOTO_MOOD.reset(tok)
    assert mv.photo_line('happy', pose_fixed=True).startswith('HER MOOD (keep his chosen pose')


def test_builder_marks_his_own_pose():
    src = open('services/photo_builder.py', encoding='utf-8').read()
    assert "'pose_fixed': pose_fixed" in src


def test_bad_mood_photo_gets_grumpy_line_and_gift_button():
    assert mv.is_sulky('offended') and mv.is_sulky('angry') and not mv.is_sulky('happy')
    assert 'Доволен?' in mv.GRUMPY_LINES[0]
    kb = mv.gifts_markup()
    btn = kb.inline_keyboard[0][0]
    assert btn.text == '🎁 Поднять настроение' and btn.web_app.url.endswith('/webapp?open=gifts')
    main = open('main.py', encoding='utf-8').read()
    assert "'mood_lift': mood_lift" in main and "'mood_lift': _mood_lift" in main
    assert 'reply_markup=_mvb.gifts_markup()' in main
    app = open('webapp/index.html', encoding='utf-8').read()
    assert 'function moodLiftOffer' in app and app.count('moodLiftOffer(box, j.mood_lift_label)') == 2
    assert 'openGifts()' in app.split('function moodLiftOffer')[1][:600]


def test_bad_mood_no_longer_blocks_hot_frames():
    import config
    assert config.MOOD_BLOCKS_PHOTOS is False
    main = open('main.py', encoding='utf-8').read()
    assert 'MOOD_BLOCKS_PHOTOS and _mood_gate.intimacy_blocked' in main
    assert 'MOOD_BLOCKS_PHOTOS and await asyncio.to_thread(_mood_gate.intimacy_blocked' in main

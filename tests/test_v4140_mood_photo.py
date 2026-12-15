"""V3.114.0: her mood sets the pose, body language and face on every photo (owner ТЗ)."""
from services import mood_service, mood_visual as mv, photo_builder, undress_stages

MOODS = ('aroused', 'happy', 'neutral', 'offended', 'angry')
COVER = ('arms crossed', 'covering her', 'covers her', 'hands over', 'hiding her', 'crossed over chest', 'arms folded')


def test_full_layer_for_all_five_moods():
    for m in MOODS:
        line = mv.photo_line(m)
        assert line.startswith('POSE AND EMOTION') and mv.MOOD_VISUAL_MODIFIERS[m]['full_pose_and_emotion'] in line
    assert mv.norm('calm') == 'neutral' and mv.norm(None) == 'neutral'
    assert 'arms crossed' in mv.layer('offended', 'full') and 'glare' in mv.layer('angry', 'full')


def test_undress_in_bad_mood_never_covers_her():
    for m in ('offended', 'angry'):
        p = undress_stages.stage_prompt(2, mood=m)
        body = p.split('\n')[1]
        assert mv.MOOD_VISUAL_MODIFIERS[m]['undress_pose_and_emotion'] in body
        low = mv.MOOD_VISUAL_MODIFIERS[m]['undress_pose_and_emotion'].lower()
        assert not any(c in low for c in COVER), m
        assert 'without covering body' in low and 'nothing covering her breasts' in body
        assert 'natural relaxed pose' not in body          # the neutral pose gives way
    # stage 1: the teasing smile gives way to the sulk
    p1 = undress_stages.stage_prompt(1, variant='top', mood='angry')
    assert 'playful teasing smile' not in p1 and 'stern piercing glare' in p1
    # no mood = old prompt
    assert 'natural relaxed pose' in undress_stages.stage_prompt(2)


def test_closeup_keeps_the_angle_and_carries_the_mood():
    sulky = undress_stages.closeup_prompt('butt', mood='offended')
    play = undress_stages.closeup_prompt('butt', mood='aroused')
    assert 'from behind' in sulky and 'sulky pouty look' in sulky
    assert 'sultry half-lidded look' in play and sulky.count('over her shoulder') == 1
    chest = undress_stages.closeup_prompt('chest', mood='angry')
    assert 'collarbones' in chest and mv.layer('angry', 'emotion') in chest


def test_constructor_pose_stays_and_gets_emotion_only():
    tok = mood_service.PHOTO_MOOD.set('offended')
    try:
        spec = {'location': 'kitchen', 'outfit': 'red dress', 'pose': 'sitting on the counter', 'pose_fixed': True}
        head = photo_builder.prompt_head(spec)
        assert 'sitting on the counter' in head and mv.layer('offended', 'emotion') in head
        assert mv.layer('offended', 'full') not in head
        spec['pose_fixed'] = False
        assert mv.layer('offended', 'full') in photo_builder.prompt_head(spec)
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

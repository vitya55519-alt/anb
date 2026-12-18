import pathlib
import random
import re

from services import undress_stages as us

ROOT = pathlib.Path(__file__).resolve().parent.parent
CYR = re.compile('[а-яА-ЯёЁ]')
LOC = 'modern gym with mirrors and dumbbells'
OUT = 'black sports tank top and black leggings'


def test_stage_transitions_and_button():
    assert us.next_stage(0) == 1 and us.next_stage(1) == 2 and us.next_stage(2) == 2
    assert us.next_stage(0, nude=True) == 2          # an old nude frame without a stage
    assert us.button(0) == 'undress'
    assert us.button(1) == 'undress_more'
    assert us.button(2) == '' and us.button(0, nude=True) == ''
    html = (ROOT / 'webapp/index.html').read_text()
    assert "Number(m.stage) === 2" in html and "Number(m.stage) === 1 ? (L.pa_undress_more" in html
    assert "pa_undress_more: '🔥 Раздеть ещё'" in html


def test_stage1_keeps_place_and_clothes_and_is_not_nude():
    for variant, phrase in (('top', 'lifting up her top'), ('bottom', 'pulling down her bottoms'),
                            ('skirt', 'lifting up her skirt or dress')):
        p = us.stage_prompt(1, location=LOC, outfit=OUT, variant=variant)
        assert phrase in p
        assert f'same {LOC} background' in p and 'same lighting' in p
        assert 'completely nude' not in p and 'fully naked' not in p
        assert 'two arms only, two hands total, natural anatomy' in p
        assert not CYR.search(p)
    assert 'still wearing her bottoms' in us.stage_prompt(1, variant='top')
    assert 'still wearing her top' in us.stage_prompt(1, variant='bottom')


def test_stage2_is_nude_in_the_same_place_english_only():
    p = us.stage_prompt(2, location=LOC, outfit=OUT)
    assert 'completely nude, fully naked' in p and f'same {LOC} background' in p and 'same lighting' in p
    assert 'two arms only, two hands total' in p and not CYR.search(p)
    # without stored place the reference photo carries it
    assert 'same location and background as the reference photo' in us.stage_prompt(2)
    # Cyrillic that slips in is removed by the gate
    assert not CYR.search(us.stage_prompt(1, location='зал с зеркалами', variant='top'))


def test_variant_follows_the_outfit():
    assert us.pick_variant('red mini skirt and blouse') == 'skirt'
    assert us.pick_variant('black sports tank top') == 'top'
    assert us.pick_variant('black leggings') == 'bottom'
    assert us.pick_variant('', random.Random(3)) in ('top', 'bottom')


def test_ctx_round_trip_and_endpoint_wiring():
    raw = us.dump_ctx(LOC, OUT, 'top')
    assert us.parse_ctx(raw) == {'location': LOC, 'outfit': OUT, 'variant': 'top'}
    assert us.parse_ctx('') == {} and us.parse_ctx('not json') == {}
    src = (ROOT / 'main.py').read_text()
    assert 'undress_stages.next_stage(stage_box[0]' in src
    # the call must match the real signature (the first deploy shipped frame_nude= and every tap failed)
    call = re.search(r'undress_stages\.next_stage\(([^)]*)\)', src).group(1)
    kw = re.findall(r'(\w+)=', call)
    import inspect
    assert set(kw) <= set(inspect.signature(us.next_stage).parameters), kw
    # only the fully nude frame opens the window (V3.116.34: a zone step — topless / bare from behind — does not)
    assert "if new_stage == 2 and action == 'undress' and not _zone:\n                undress_nudity.mark" in src
    assert "'stage': (new_stage if action in ('undress', 'butt', 'chest') else 0)" in src
    assert "stage_box[0] == 1" in src


def test_stage_saved_and_returned_in_history():
    import main
    from models.app_models import Message
    from services.memory_service import save_message, get_recent_messages
    from services.db import SessionLocal
    uid = main.ensure_user(774501, 'T')
    save_message(uid, 'lexi_01', 'assistant', 'x', media_kind='photo', media_url='/webapp/media/a.jpg',
                 undress_stage=1, undress_ctx=us.dump_ctx(LOC, OUT, 'top'))
    save_message(uid, 'lexi_01', 'assistant', 'y', media_kind='photo', media_url='/webapp/media/b.jpg',
                 media_nude=True, undress_stage=2)
    rows = {m.media_url: m for m in get_recent_messages(uid, 'lexi_01', 10)}
    assert rows['/webapp/media/a.jpg'].undress_stage == 1
    assert us.parse_ctx(rows['/webapp/media/a.jpg'].undress_ctx)['variant'] == 'top'
    assert rows['/webapp/media/b.jpg'].undress_stage == 2

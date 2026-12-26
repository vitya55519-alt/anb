import inspect
import random
from pathlib import Path

from services import strip_game as sg
from services import strip_game_phrases as sgp
from services import weekly_report as wr


def test_round_kinds_rotate_and_buttons():
    kinds = {sg.round_kind(n, 0) for n in range(3)}
    assert kinds == set(sg.ROUND_KINDS)
    assert len(sg.round_buttons('rps')) == 3
    assert sg.round_buttons('dice')[0]['arg'] == 'roll'
    assert {b['arg'] for b in sg.round_buttons('truth_dare')} == {'truth', 'dare'}


def test_play_round_results_are_decided_in_code():
    rng = random.Random(1)
    seen = {sg.play_round('rps', 'rock', rng)['result'] for _ in range(60)}
    assert seen == {'win', 'lose', 'draw'}
    res = {sg.play_round('dice', 'roll', rng)['result'] for _ in range(60)}
    assert res <= {'win', 'lose', 'draw'} and 'win' in res and 'lose' in res
    td = {sg.play_round('truth_dare', 'dare', rng)['result'] for _ in range(60)}
    assert td == {'win', 'lose'}


def test_bundle_locks_one_room_outfit_lingerie_and_slot():
    b = sg.make_bundle(10, False, random.Random(2))
    assert b['time_bucket'] == 'morning' and b['tier'] == 'base'
    assert sg.make_bundle(14, True)['tier'] == 'passion'
    p0, p1 = sg.stage_prompt(0, b), sg.stage_prompt(1, b, 'top')
    # V3.116.40: one fixed scene for every round — she sits opposite him across the low table
    assert 'she sits opposite him on a soft sofa' in p0 and 'she sits opposite him on a soft sofa' in p1
    assert 'seen through his eyes' in p0 and 'fictional adult' in p0


def test_final_poses_chest_vs_butt():
    b = sg.make_bundle(20, False, random.Random(3))
    chest = sg.stage_prompt(2, b, 'chest')
    butt = sg.stage_prompt(2, b, 'butt')
    assert 'bare breasts' in chest and 'panties still on' in chest and 'REAR VIEW FRAME' not in chest
    assert 'REAR VIEW FRAME' in butt and 'looking back over her shoulder' in butt and 'still on' in butt
    assert sg.stage_prompt(1, b, 'bottom') != sg.stage_prompt(1, b, 'top')


def test_pool_decision_never_repeats_for_user_and_caps_at_five():
    rng = random.Random(4)
    assert sg.pool_decision([1, 2, 3], {1, 2, 3}, rng) is None   # saw all -> fresh
    assert sg.pool_decision([1, 2, 3, 4, 5], {1}, rng) in (2, 3, 4, 5)
    assert sg.pool_decision([], set(), rng) is None
    picks = [sg.pool_decision([1, 2, 3], set(), random.Random(i)) for i in range(200)]
    share = sum(1 for p in picks if p is not None) / 200
    assert 0.7 < share < 0.9   # about 4 of 5 games reuse while the pool fills


def test_cache_tables_roundtrip_and_user_never_sees_a_frame_twice():
    b = sg.make_bundle(14, False, random.Random(5))
    ids = [sg.cache_save(9001, 'tcache', 1, b, f'1/f{i}.jpg') for i in range(7)]
    assert sum(1 for i in ids if i) == sg.POOL_SIZE   # pool capped at 5
    got = set()
    for _ in range(40):
        hit = sg.cache_get(9002, 'tcache', 1, b['time_bucket'], b['tier'])
        if hit:
            assert hit['id'] not in got
            got.add(hit['id'])
    assert len(got) <= sg.POOL_SIZE
    assert sg.cache_get(9002, 'tcache', 2, b['time_bucket'], b['tier']) is None  # final is never cached


def test_phrase_bank_has_60_and_no_repeat_of_last_three():
    assert sgp.TOTAL == 60
    status = ('free', 'boyfriend', 'married', 'divorced', 'open')
    for k in status + tuple(s + '_off' for s in status) + ('final_choice', 'lose_revenge'):
        assert len(sgp.PHRASES[k]) == 5
    last = []
    for _ in range(30):
        ph = sgp.pick(777, 'married', random.Random())
        assert ph not in last[-3:]
        last.append(ph)
    assert sgp.key_for_status('mar_married') == 'married' and sgp.key_for_status('mar_open') == 'open'


def test_offer_cadence():
    tid = 880011
    assert sg.offer_due(tid, 0, random.Random(1)) is False
    hits = [n for n in range(1, 80) if sg.offer_due(tid, n, random.Random(n))]
    assert 10 <= hits[0] <= 12
    assert all(15 <= b - a <= 20 for a, b in zip(hits, hits[1:]))


def test_prices_and_endpoint_wiring():
    assert (sg.REVENGE_PEACHES, sg.FINAL_PEACHES, sg.ANIMATE_PEACHES) == (50, 250, 400)
    import main
    src = inspect.getsource(main._webapp_api_chat_strip)
    assert 'paid_only=True' in src and 'is_adult_confirmed' in src and 'has_accepted' in src
    assert 'strip_game_final' in src and 'grant_photo_credits' in src
    assert "'/webapp/api/chat/strip'" in inspect.getsource(main)
    assert "payload['strip_offer']" in inspect.getsource(main)


def test_weekly_report_strip_lines_skip_admin():
    lines = wr._strip_lines({
        'strip_game_started': (5, 3), 'strip_game_revenge_paid': (2, 2), 'strip_game_final_paid': (4, 3),
        'strip_game_to_video_clicked': (3, 2), 'strip_game_to_video_paid': (1, 1),
        'final_chest': 3, 'final_butt': 1, 'round1': 4, 'cache_hit': 6, 'cache_new': 4})
    text = '\n'.join(lines)
    assert 'стартов 5 (3 чел.)' in text and 'грудь 3 / попа 1' in text
    assert 'кликов 3 · запусков 1' in text and '(60%' in text
    assert 'is_admin' in inspect.getsource(wr.strip_stats)


def test_webapp_has_strip_ui():
    html = Path('webapp/index.html').read_text(encoding='utf-8')
    assert 'function stripRun' in html and '/webapp/api/chat/strip' in html and 'stripOfferShow' in html


def _drive(monkeypatch, tid, credits, render_ok=True):
    import asyncio, json
    import main
    from services import webapp_service
    from services.db import SessionLocal
    from models.app_models import User
    uid = main.ensure_user(tid, 'T')
    with SessionLocal() as s:
        s.get(User, uid).photo_credits = credits
        s.commit()
    monkeypatch.setattr(webapp_service, 'validate_init_data', lambda raw: [('user', '{}')])
    monkeypatch.setattr(webapp_service, 'init_data_user', lambda pairs: {'id': tid, 'first_name': 'T'})
    monkeypatch.setattr(main, 'has_accepted', lambda t: True)
    monkeypatch.setattr(main, 'is_adult_confirmed', lambda t: True)
    monkeypatch.setattr(main, 'get_card', lambda c: type('C', (), {'status': 'active'})())
    monkeypatch.setattr(main, 'is_custom_character', lambda c: False)
    monkeypatch.setattr(main, '_remember_character', lambda t, c: None)
    calls = []

    async def fake_media(t, c, cat, **kw):
        calls.append(kw.get('theme_text'))
        if not render_ok:
            raise RuntimeError('boom')
        return b'\xff\xd8fake', 'image/jpeg', 'jpg'

    monkeypatch.setattr(main, '_webapp_media_hot', fake_media)
    monkeypatch.setattr(sg, 'play_round', lambda kind, choice, rng=None: {'result': 'win', 'detail': 'x'})
    sg.clear_state(tid)

    class Req:
        query = {'init_data': 'x'}

        def __init__(self, body):
            self._b = body

        async def json(self):
            return self._b

    def call(act, arg=''):
        resp = asyncio.run(main._webapp_api_chat_strip(Req({'character_id': 'anna', 'act': act, 'arg': arg})))
        return resp.status, json.loads(resp.text)
    return call, calls, uid


def _credits(tid):
    from services.payments import get_photo_credits
    return get_photo_credits(tid)


def test_full_game_flow_charges_only_paid_steps(monkeypatch):
    tid = 880100
    call, calls, uid = _drive(monkeypatch, tid, 1000)
    st, j = call('start')
    assert st == 200 and j['photo_url'] and j['phrase'] and j['buttons']
    st, j = call('move', 'rock')
    assert j['phase'] == 'pick1' and _credits(tid) == 1000          # free so far
    st, j = call('pick', 'top')
    assert st == 200 and j['photo_url'] and _credits(tid) == 1000
    st, j = call('move', 'rock')
    assert j['phase'] == 'final'
    st, j = call('final', 'butt')
    assert st == 200 and j['photo_url'] and _credits(tid) == 750      # 250 charged
    assert 'REAR VIEW FRAME' in calls[-1] and 'looking back over her shoulder' in calls[-1]


def test_final_render_failure_refunds_250(monkeypatch):
    tid = 880101
    call, calls, uid = _drive(monkeypatch, tid, 1000)
    call('start'); call('move', 'rock'); call('pick', 'bottom'); call('move', 'rock')
    import main
    async def boom(*a, **k):
        raise RuntimeError('spicy down')
    monkeypatch.setattr(main, '_webapp_media_hot', boom)
    st, j = call('final', 'chest')
    assert st == 502 and j['refunded'] is True and _credits(tid) == 1000


def test_final_needs_credits(monkeypatch):
    tid = 880102
    call, calls, uid = _drive(monkeypatch, tid, 100)
    call('start'); call('move', 'rock'); call('pick', 'top'); call('move', 'rock')
    st, j = call('final', 'chest')
    assert st == 402 and _credits(tid) == 100


def test_lost_round_offers_revenge_for_50(monkeypatch):
    tid = 880103
    call, calls, uid = _drive(monkeypatch, tid, 200)
    call('start')
    monkeypatch.setattr(sg, 'play_round', lambda kind, choice, rng=None: {'result': 'lose', 'detail': 'x'})
    st, j = call('move', 'rock')
    assert j['phase'] == 'lost' and any(b['act'] == 'revenge' for b in j['buttons'])
    st, j = call('revenge')
    assert st == 200 and _credits(tid) == 150

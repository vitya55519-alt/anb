import asyncio
import inspect
import json
import random
from pathlib import Path

import pytest

import main
from services import chat_service, micro_gifts, mood_service as mood, webapp_service
from services import weekly_report as wr
from services.db import SessionLocal
from models.app_models import User


def _uid(tid):
    return main.ensure_user(tid, 'T')


# ---- tag never leaks ---------------------------------------------------------

@pytest.mark.parametrize('raw', [
    '[MOOD:happy|+2] привет ||| как ты',
    'THOUGHT: тихо\nMESSAGE: [MOOD:angry|-4] отстань',
    '[MOOD: offended | -2]понятно',
    'ладно [MOOD:calm|0]',
])
def test_mood_tag_is_stripped_everywhere(raw):
    assert '[MOOD' not in chat_service._clean(raw).upper()
    thought, msg = chat_service.novel_pair(raw)
    assert 'MOOD' not in (thought + msg).upper()


def test_cut_off_tag_does_not_leak():
    assert 'MOOD' not in mood.strip_tag('привет [MOOD:ha').upper()


def test_parse_tag_and_no_tag_means_no_change():
    assert mood.parse_tag('[MOOD:happy|+2] x') == ('happy', 2)
    assert mood.parse_tag('[MOOD:angry|-9] x') == ('angry', -5)   # one message moves at most 5
    assert mood.parse_tag('просто текст') is None
    uid = _uid(990001)
    mood.apply_from_raw(uid, 'm_notag', 'просто текст')
    assert mood.get(uid, 'm_notag')['score'] == 0


# ---- states, inertia, archetypes ---------------------------------------------

def test_state_thresholds():
    got = {s: mood.state_for(s) for s in (-10, -6, -5, -2, -1, 2, 3, 6, 7, 10)}
    assert got == {-10: 'angry', -6: 'angry', -5: 'offended', -2: 'offended', -1: 'calm', 2: 'calm',
                   3: 'happy', 6: 'happy', 7: 'aroused', 10: 'aroused'}


def test_four_archetypes_cover_the_roster():
    ids = [f'girl_{i:02d}' for i in range(50)] + ['anna_01', 'rita_01', 'vika_01']
    kinds = {mood.archetype_for(i) for i in ids}
    assert kinds == set(mood.ARCHETYPES)
    assert mood.archetype_for(ids[3]) == mood.archetype_for(ids[3])          # stable
    assert mood.archetype_for('custom_77') == 'playful'                        # default


def _cid_of(kind):
    for i in range(500):
        if mood.archetype_for(f'a{i}') == kind:
            return f'a{i}'


def test_archetype_scaling_gentle_sassy_passionate_playful():
    g, s_, p, pl = (_cid_of(k) for k in ('gentle', 'sassy', 'passionate', 'playful'))
    u = _uid(990002)
    assert mood.shift(u, g, -2)[2] == -3          # x1.5
    assert mood.shift(u, s_, -2)[2] == -2         # sassy -2*1.25 -> -2 (rounded) but goes angry faster below
    mood.set_score(u, s_, 0)
    assert mood.shift(u, s_, -4)[2] == -5         # -4*1.25 = -5
    assert mood.shift(u, pl, -2)[2] == -2         # playful: no extra penalty
    assert mood.shift(u, p, 2, passion=True)[2] == 3   # +2*1.3 = 3 (rounded)


def test_inertia_mood_drifts_back_slowly():
    u = _uid(990003)
    c = 'inert_01'
    mood.set_score(u, c, -4)
    for _ in range(mood.INERTIA_MSGS - 1):
        mood.shift(u, c, 0)
    assert mood.get(u, c)['score'] == -4
    mood.shift(u, c, 0)
    assert mood.get(u, c)['score'] == -3


def test_tier_change_is_read_once_and_logged():
    u = _uid(990004)
    c = 'tier_01'
    mood.shift(u, c, -4, raw=True)
    ch = mood.pop_change(u, c)
    assert ch and ch['to'] == 'offended' and ch['text'].startswith('💔')
    assert mood.pop_change(u, c) is None
    mood.shift(u, c, 5, raw=True)
    assert mood.pop_change(u, c)['text'].startswith('✨')


# ---- rudeness vs roleplay ----------------------------------------------------

def test_prompt_distinguishes_roleplay_from_insults():
    plain = mood.prompt_block('anna_01', 'calm', roleplay_ok=False)
    rp = mood.prompt_block('anna_01', 'calm', roleplay_ok=True)
    assert '[MOOD:' in plain and 'шалава' in plain and 'снижают настроение' in plain
    assert 'ролевой сцене' in rp and 'не обижайся' in rp
    for k in mood.ARCHETYPES:
        assert mood.ARCH_LINES[k] in mood.prompt_block(_cid_of(k), 'happy', roleplay_ok=False)


def test_roleplay_dirty_talk_does_not_drop_mood_but_a_real_insult_does():
    u = _uid(990005)
    mood.apply_from_raw(u, 'rp_01', '[MOOD:offended|-2] x', roleplay_ok=True)
    assert mood.get(u, 'rp_01')['score'] == 0
    mood.apply_from_raw(u, 'rp_01', '[MOOD:angry|-5] x', roleplay_ok=True)   # a real insult still counts
    assert mood.get(u, 'rp_01')['score'] < 0
    mood.apply_from_raw(u, 'ins_01', '[MOOD:offended|-4] x', roleplay_ok=False)
    assert mood.get(u, 'ins_01')['state'] == 'offended'


def test_chat_service_wires_the_block_and_the_tag():
    src = inspect.getsource(chat_service.reply)
    assert 'prompt_block' in src and 'apply_from_raw' in src
    assert 'LIVELY_RULE' in src   # the previous layer stays


# ---- photo expression --------------------------------------------------------

def test_expression_by_mood_state():
    for st in ('angry', 'offended'):
        e = mood.expression_for(st)
        assert 'glare' in e or 'pouting' in e
    assert 'parted lips' in mood.expression_for('aroused') and 'dewy glowing skin' in mood.expression_for('aroused')  # V3.116.42: no red cheeks
    assert 'genuine smile' in mood.expression_for('happy')
    assert 'half-smile' in mood.expression_for('calm')


def test_photo_prompt_carries_the_mood_expression():
    from services import photo_service as ps
    req = ps.PhotoRequest(scene='cafe') if hasattr(ps, 'PhotoRequest') else None
    if req is None:
        pytest.skip('PhotoRequest missing')
    tok = mood.PHOTO_MOOD.set('angry')
    try:
        body = ps._build_prompt(req, 0, seedream=True)
    finally:
        mood.PHOTO_MOOD.reset(tok)
    # V3.114.0: the mood sets the pose and body language too (services/mood_visual.py)
    # V3.116.35: the face is a fresh pick from mood_visual.FACES (or the rotating EXPRESSION line) on every photo
    assert 'POSE AND EMOTION (her current mood): natural upright posture with clear neck and jawline, irritated strict expression' in body
    assert 'POSE AND EMOTION (her current mood)' not in ps._build_prompt(req, 0, seedream=True)


# ---- gifts -------------------------------------------------------------------

def test_five_gifts_prices_and_deltas():
    g = micro_gifts.GIFTS
    assert [g[k]['peaches'] for k in ('coffee', 'bouquet', 'wine', 'berries', 'jewelry')] == [30, 50, 75, 100, 150]
    assert [g[k]['delta'] for k in ('coffee', 'bouquet', 'wine', 'berries', 'jewelry')] == [2, 5, 4, 6, 10]
    assert micro_gifts.RECONCILE_PEACHES == 50
    for arch in mood.ARCHETYPES:
        for k in g:
            assert micro_gifts.reply_line(arch, k)


def test_bouquet_reconciles_from_angry_by_at_least_two():
    u = _uid(990006)
    mood.set_score(u, 'g_01', -9)
    r = micro_gifts.apply(u, 'g_01', 'bouquet')
    assert r['reconcile'] is True and r['score'] >= -9 + 5
    mood.set_score(u, 'g_02', -10)
    assert micro_gifts.apply(u, 'g_02', 'bouquet')['score'] >= -8


def test_berries_push_to_happy_or_aroused_and_jewelry_sets_ten():
    u = _uid(990007)
    assert micro_gifts.apply(u, 'g_03', 'berries')['score'] >= 5
    r = micro_gifts.apply(u, 'g_04', 'jewelry')
    assert r['score'] == 10 and r['to'] == 'aroused'


# ---- endpoints ---------------------------------------------------------------

class Req:
    query = {'init_data': 'x'}

    def __init__(self, body):
        self._b = body

    async def json(self):
        return self._b


def _prep(monkeypatch, tid, credits, admin=False):
    from services.payments import get_photo_credits  # noqa
    uid = _uid(tid)
    with SessionLocal() as s:
        s.get(User, uid).photo_credits = credits
        s.commit()
    monkeypatch.setattr(webapp_service, 'validate_init_data', lambda raw: [('user', '{}')])
    monkeypatch.setattr(webapp_service, 'init_data_user', lambda pairs: {'id': tid, 'first_name': 'T'})
    monkeypatch.setattr(main, 'has_accepted', lambda t: True)
    monkeypatch.setattr(main, 'get_card', lambda c: type('C', (), {'status': 'active'})())
    monkeypatch.setattr(main, 'is_custom_character', lambda c: False)
    monkeypatch.setattr(main, '_remember_character', lambda t, c: None)
    monkeypatch.setattr(main, 'ADMIN_TELEGRAM_IDS', {tid} if admin else set())

    async def _fake_reply(*a, **k):  # V3.73.3: her gift reaction is an LLM turn
        return 'ну спасибо'
    monkeypatch.setattr(main, 'anna_reply', _fake_reply)
    return uid


def _call(fn, body):
    resp = asyncio.run(fn(Req(body)))
    return resp.status, json.loads(resp.text)


def _credits(tid):
    from services.payments import get_photo_credits
    return get_photo_credits(tid)


def test_send_gift_charges_and_moves_mood(monkeypatch):
    tid = 990100
    uid = _prep(monkeypatch, tid, 500)
    st, j = _call(main._webapp_api_send_gift, {'character_id': 'ep_01', 'gift_id': 'wine'})
    assert st == 200 and j['ok'] and j['gift']['peaches'] == 75
    assert _credits(tid) == 425 and j['mood']['score'] == 4 and j['text']
    st, j = _call(main._webapp_api_send_gift, {'character_id': 'ep_01', 'gift_id': 'nope'})
    assert st == 400 and _credits(tid) == 425


def test_send_gift_needs_bought_peaches(monkeypatch):
    tid = 990101
    _prep(monkeypatch, tid, 20)
    st, j = _call(main._webapp_api_send_gift, {'character_id': 'ep_02', 'gift_id': 'coffee'})
    assert st == 402 and _credits(tid) == 20


def test_reconcile_through_the_endpoint_from_offended(monkeypatch):
    tid = 990102
    uid = _prep(monkeypatch, tid, 200)
    mood.set_score(uid, 'ep_03', -4)
    st, m = _call(main._webapp_api_mood, {'character_id': 'ep_03'})
    assert m['reconcile'] is True and m['mood']['state'] == 'offended'
    st, j = _call(main._webapp_api_send_gift, {'character_id': 'ep_03', 'gift_id': 'bouquet'})
    assert st == 200 and _credits(tid) == 150 and j['mood']['score'] >= -2


def test_admin_sends_free_and_can_set_mood(monkeypatch):
    tid = 990103
    uid = _prep(monkeypatch, tid, 0, admin=True)
    st, j = _call(main._webapp_api_send_gift, {'character_id': 'ep_04', 'gift_id': 'jewelry'})
    assert st == 200 and _credits(tid) == 0 and j['mood']['state'] == 'aroused'
    st, j = _call(main._webapp_api_mood, {'character_id': 'ep_04', 'action': 'set', 'state': 'angry'})
    assert st == 200 and j['mood']['state'] == 'angry'


def test_ordinary_user_cannot_set_mood(monkeypatch):
    tid = 990104
    _prep(monkeypatch, tid, 0)
    st, j = _call(main._webapp_api_mood, {'character_id': 'ep_05', 'action': 'set', 'state': 'aroused'})
    assert st == 403
    assert _call(main._webapp_api_mood, {'character_id': 'ep_05'})[1]['mood']['state'] == 'calm'


def test_onboarding_flag_is_saved_once(monkeypatch):
    tid = 990105
    _prep(monkeypatch, tid, 0)
    assert _call(main._webapp_api_mood, {'character_id': 'ep_06'})[1]['onboarding_seen'] is False
    _call(main._webapp_api_mood, {'character_id': 'ep_06', 'action': 'seen'})
    assert _call(main._webapp_api_mood, {'character_id': 'ep_06'})[1]['onboarding_seen'] is True


# ---- admin ------------------------------------------------------------------

def test_admin_ids_alias_and_existing_bypasses():
    import config
    assert config.ADMIN_IDS is config.ADMIN_TELEGRAM_IDS
    src = Path('main.py').read_text(encoding='utf-8')
    assert 'telegram_id not in ADMIN_TELEGRAM_IDS and not can_send_message(telegram_id)' in src   # daily limit / sleep wall
    assert "Command('testmood')" in src and '/testmood angry|offended|calm|happy|aroused' in src
    assert 'is_adult_confirmed(telegram_id)' in inspect.getsource(main._webapp_api_chat_strip)   # safety stays for admin


def test_admin_cost_labels_exist():
    from services import spend_service
    assert 'admin' in spend_service.SPEND_SOURCES and 'admin_video' in spend_service.SPEND_SOURCES
    assert "'admin_video' if is_admin" in inspect.getsource(main._webapp_api_chat_strip)


def test_gift_and_status_events_flag_admin():
    assert "'is_admin': is_admin" in inspect.getsource(main._webapp_api_send_gift)
    assert 'relationship_status_bought' in Path('main.py').read_text(encoding='utf-8')


# ---- weekly report -----------------------------------------------------------

def test_weekly_report_renders_emotion_lines():
    lines = wr._emo_lines({'slots': {'morning': 3, 'day': 5, 'evening': 7, 'night': 1}, 'photos': 16, 'passion': 4,
                           'status_n': 2, 'status_top': {'mar_married': 2}, 'tier_n': 9, 'hurt_n': 4, 'aroused_n': 2,
                           'gift_n': 6, 'gift_peaches': 380, 'gift_reconcile': 2})
    t = '\n'.join(lines)
    assert 'утро 3 · день/работа 5 · вечер 7 · ночь 1 (в режиме Страсть: 25%)' in t
    assert 'покупки статусов: 2 шт. (топ статус: mar_married)' in t
    assert 'смен настроения 9 (обид/злости 4 · заведена 2)' in t
    assert 'микроподарки: 6 шт. на 380 🍑 (из них «Помириться»: 2)' in t
    assert len(lines) == 4


def test_emo_stats_skips_admin_rows():
    from datetime import datetime, timedelta
    from services.analytics_service import track_event
    u = _uid(990200)
    with SessionLocal() as s:
        base = wr.emo_stats(s, datetime.utcnow() - timedelta(minutes=5))
    track_event(u, 'micro_gift_sent', metadata={'gift_id': 'coffee', 'peaches': 30, 'is_admin': True})
    track_event(u, 'micro_gift_sent', metadata={'gift_id': 'coffee', 'peaches': 30, 'was_reconcile': False, 'is_admin': False})
    with SessionLocal() as s:
        o = wr.emo_stats(s, datetime.utcnow() - timedelta(minutes=5))
    assert o['gift_n'] - base['gift_n'] == 1 and o['gift_peaches'] - base['gift_peaches'] == 30


def test_cache_line_has_saving():
    t = '\n'.join(wr._strip_lines({'cache_hit': 10, 'cache_new': 10, 'strip_game_started': (1, 1)}))
    assert 'экономия ~$0.40' in t and '50%' in t


# ---- webapp ------------------------------------------------------------------

def test_webapp_has_mood_ui():
    h = Path('webapp/index.html').read_text(encoding='utf-8')
    for needle in ('function moodSheetOpen', '/webapp/api/send-gift', 'featMoodGift', 'Настроение и подарки',
                   'Помириться · ', 'Новое: у девушек появились живые эмоции', 'emo_seen_v1', 'moodFromTurn(j.mood'):
        assert needle in h, needle

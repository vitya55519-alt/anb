"""V3.116.47 (owner ТЗ, release ②): «👁 Риск разоблачения» in «Новый Свет» — the thread grows with closeness where
people are, a short fork once a chapter at 60 %, the crisis «Вас почти поймали!» at 100 % with three exits; paid exits
take peaches (bonus first), a double tap never pays twice; every exit lands in «📖 Память»; her reply hears it."""
import asyncio
import json
import random
import re
from pathlib import Path

import main
from models.app_models import User
from services import my_world as mw
from services import new_world as nw
from services import world_risk as wr
from services import world_story as ws
from services.db import SessionLocal

HTML = Path('webapp/index.html').read_text(encoding='utf-8')
MAIN = Path('main.py').read_text(encoding='utf-8')
CHAT = Path('services/chat_service.py').read_text(encoding='utf-8')
WID = 'new_world_colonies'
CID = 'zhanna_01'
INTIMATE = 'обнимаю и целую тебя'


def _tg():
    return 6_500_000_000 + random.randrange(10 ** 6)


def _start(tg=None, place='havana_tavern', wid=WID):
    tg = tg or _tg()
    assert mw.set_world(tg, [CID], wid)
    if wid == WID:
        assert mw.set_location(tg, [CID], place)
    return tg, mw.get_world(tg, CID)


def _set(tg, **kw):
    def fn(st, row, cfg):
        st.update(kw)
    wr._update(tg, CID, fn)


def _state(tg):
    return mw.get_world(tg, CID)['risk']


def _user(tg, paid, bonus=0):
    from services.user_service import ensure_user
    ensure_user(tg)
    with SessionLocal() as s:
        u = s.query(User).filter(User.telegram_id == str(tg)).one()
        u.photo_credits, u.bonus_peaches = paid, bonus
        s.commit()


def _bal(tg):
    with SessionLocal() as s:
        u = s.query(User).filter(User.telegram_id == str(tg)).one()
        return int(u.photo_credits or 0), int(u.bonus_peaches or 0)


# ── the thread (pure) ─────────────────────────────────────────────────────

def test_closeness_where_people_are_raises_the_thread_and_quiet_brings_it_down():
    rnd = random.Random(3)
    st = wr.state_of({})
    assert st['v'] == wr.START == 10
    wr.step(st, INTIMATE, 'havana_tavern', 1, rnd)
    assert 16 <= st['delta'] <= 20 and st['v'] == 10 + st['delta']
    v = st['v']
    wr.step(st, 'тише, кто-то идёт — погаси свечу', 'havana_tavern', 1, rnd)
    assert st['v'] < v
    cove = wr.state_of({'risk': {'v': 40}})
    wr.step(cove, INTIMATE, 'uncharted_cove', 1, rnd)
    assert cove['v'] == 40                     # nobody on a wild shore: closeness is free there
    wr.step(cove, 'как тут красиво', 'uncharted_cove', 1, rnd)
    assert cove['v'] == 36                     # …and the tension melts away


def test_shield_turns_hold_the_thread():
    st = wr.state_of({'risk': {'v': 50, 'shield': 2}})
    wr.step(st, INTIMATE, 'governor_hacienda', 1)
    assert st['v'] == 50 and st['shield'] == 1
    wr.step(st, 'осторожно', 'governor_hacienda', 1)
    assert st['v'] == 42 and st['shield'] == 0
    wr.step(st, INTIMATE, 'governor_hacienda', 1)
    assert st['v'] > 42


def test_the_fork_opens_once_a_chapter_and_the_crisis_at_100():
    st = wr.state_of({'risk': {'v': 55}})
    wr.step(st, INTIMATE, 'havana_tavern', 2)
    p = st['pending']
    assert p['kind'] == 'fork' and p['ch'] == 2 and p['k'] == 'havana_tavern' and st['fork_ch'] == 2
    wr._resolve(st, 'quiet')
    assert st['v'] >= 45 and 'passed by without seeing them' in st['just']
    wr.step(st, 'да', 'havana_tavern', 2)       # her reply to his exit: the thread holds still, the note goes to her
    assert st['note'] and 'just' not in st and st['delta'] == 0
    st['v'] = 70
    wr.step(st, INTIMATE, 'havana_tavern', 2)
    assert st['pending'] is None               # the chapter's fork is used up
    st['v'] = 95
    wr.step(st, INTIMATE, 'havana_tavern', 2)
    assert st['v'] == 100 and st['pending']['kind'] == 'crisis' and st['caught'] == 1
    assert wr.level(100, st['pending'])[0] == 'caught'
    st2 = wr.state_of({'risk': {'v': 58, 'fork_ch': 2}})
    wr.step(st2, INTIMATE, 'havana_tavern', 3)
    assert st2['pending']['kind'] == 'fork'    # a new chapter, a new fork


def test_an_open_card_resolves_by_itself_after_three_messages():
    st = wr.state_of({'risk': {'v': 100, 'pending': {'id': 'x1', 'kind': 'crisis', 'ch': 1, 'k': 'galleon_deck',
                                                     'turns': 0}}})
    for _ in range(wr.AUTO_TURNS - 1):
        wr.step(st, INTIMATE, 'galleon_deck', 1)
        assert st['pending'] and st['v'] == 100
    wr.step(st, INTIMATE, 'galleon_deck', 1)
    assert st['pending'] is None and st['v'] == 35 and 'the boatswain' in st['note']
    fork = wr.state_of({'risk': {'v': 64, 'pending': {'id': 'f', 'kind': 'fork', 'ch': 1, 'k': 'galleon_deck',
                                                      'turns': wr.AUTO_TURNS - 1}}})
    wr.step(fork, 'ну', 'galleon_deck', 1)
    assert fork['pending'] is None and fork['v'] == 64


def test_levels_and_options():
    assert [wr.level(v)[0] for v in (0, 29, 30, 59, 60, 89, 90, 99)] == \
        ['calm', 'calm', 'alert', 'alert', 'danger', 'danger', 'critical', 'critical']
    f = wr.options({'kind': 'fork', 'k': 'havana_tavern'})
    assert [(o['id'], o['price']) for o in f] == [('quiet', 0), ('distract', wr.FORK_PRICE)]
    assert f[0]['label'] == '🤫 Погасить свечу' and wr.FORK_PRICE == 20
    c = wr.options({'kind': 'crisis', 'k': 'havana_tavern'})
    assert [(o['id'], o['price']) for o in c] == [('hide', 0), ('bribe', wr.BRIBE_PRICE), ('stay', 0)]
    assert wr.BRIBE_PRICE == 25 and c[1]['hint'].startswith('риск → 20%')
    assert set(wr.THREATS) == set(nw.LOCATIONS) == set(wr.PLACE_HEAT)


def test_everything_stays_a_thrill_between_adults():
    text = json.dumps([wr.THREATS, wr.CRISIS_OPTS, wr._OUTCOME_EN, wr._LEVEL_EN], ensure_ascii=False).lower()
    for bad in ('шантаж', 'blackmail', 'наказ', 'punish', 'плен', 'насил', 'force', 'убь', 'kill', 'школ', 'минут'):
        assert bad not in text, bad
    line = wr.prompt_line({'world_id': WID}, {'v': 100, 'k': 'havana_tavern',
                                              'pending': {'kind': 'crisis', 'k': 'havana_tavern'}})
    assert line.endswith('Being seen is a thrill and a close call, never a punishment; everything stays their free choice.')


# ── the run (DB) ──────────────────────────────────────────────────────────

def test_his_messages_move_the_thread_and_other_worlds_are_untouched():
    tg, w = _start()
    assert w['risk'] is None
    rs = wr.turn(tg, CID, w, INTIMATE)
    assert rs['k'] == 'havana_tavern' and rs['v'] > wr.START and _state(tg)['v'] == rs['v']
    tg2, w2 = _start(wid='life')   # V3.116.53: every preset world but 🏠/🦴 has its story
    assert wr.turn(tg2, CID, w2, INTIMATE) is None and wr.view(tg2, CID) is None
    assert w2.get('risk') is None
    _set(tg, v=88, shield=1)
    _, w = _start(tg)                           # a new pick of the world: a new run, a clean thread
    assert w['run'] == 2 and w['risk'] is None and wr.view(tg, CID)['v'] == wr.START


def test_view_shape_for_the_chip_tip_and_card():
    tg, w = _start(place='captain_cabin')
    _set(tg, v=59)
    for _ in range(4):
        wr.turn(tg, CID, mw.get_world(tg, CID), INTIMATE)
        if _state(tg)['pending']:
            break
    v = wr.view(tg, CID)
    assert v['ok'] and v['on'] and v['level'] == 'danger' and v['label'] == 'На грани'
    assert v['threat'] == 'Капитан' and v['role'] == 'капитан галеона' and v['crowd'] == 'есть глаза'
    assert v['place'] == nw.LOCATIONS['captain_cabin'][0] and v['lock'] is False and v['suspicion'] is None
    card = v['card']
    assert card['kind'] == 'fork' and card['question'] == 'Капитан спускается по трапу к каюте'
    assert card['kick'] == f"тревога · {v['v']}%" and len(card['options']) == 2
    en = wr.view(tg, CID, 'en')
    assert en['threat'] == 'the captain' and en['label'] == 'On the edge'


def test_free_exit_lands_in_memory_and_the_threat_joins_the_cast():
    tg, w = _start()
    _set(tg, v=58)
    wr.turn(tg, CID, w, INTIMATE)
    card = wr.view(tg, CID)['card']
    v0 = _state(tg)['v']
    res = wr.choose(tg, CID, card['id'], 'quiet')
    assert res['ok'] and res['picked'] == 'quiet' and res['say'] == '🤫 Погасить свечу' and res['card'] is None
    assert res['v'] == v0 - 15 and not any('🍑' in s for s in res['sys'])
    assert res['sys'][-1].startswith('📖 В памяти: «Погасить свечу: комендант прошёл мимо')
    w = mw.get_world(tg, CID)
    ev = [e for e in ws.events(tg, CID, w) if e.kind == 'choice']
    assert len(ev) == 1 and ev[0].pinned and ev[0].text.startswith('Таверна') and 'комендант прошёл мимо' in ev[0].text
    npc = [p for p in ws.npcs(tg, CID, w) if p.name == 'Комендант'][0]
    assert npc.status == 'sus' and npc.suspicion == 35 and npc.role == 'комендант гарнизона' and npc.bribes == 0
    assert wr.view(tg, CID)['suspicion'] == 35
    assert wr.choose(tg, CID, card['id'], 'quiet')['error'] == 'gone'   # a second tap pays and moves nothing
    _set(tg, v=100, pending={'id': 'c2', 'kind': 'crisis', 'ch': 1, 'k': 'havana_tavern', 'turns': 0})
    assert wr.choose(tg, CID, 'c2', 'stay')['ok'] and wr.view(tg, CID)['suspicion'] == 75
    _set(tg, v=70, pending={'id': 'f3', 'kind': 'fork', 'ch': 2, 'k': 'havana_tavern', 'turns': 0})
    assert wr.choose(tg, CID, 'f3', 'quiet')['ok'] and wr.view(tg, CID)['suspicion'] == 75   # never forgets


def test_paid_exit_spends_bonus_first_and_gives_quiet_turns():
    tg, w = _start()
    _user(tg, 100, 15)
    _set(tg, v=58)
    wr.turn(tg, CID, w, INTIMATE)
    card = wr.view(tg, CID)['card']
    v0 = _state(tg)['v']
    res = wr.choose(tg, CID, card['id'], 'distract')
    assert res['ok'] and res['shield'] == 2 and res['v'] == v0 - 30
    assert _bal(tg) == (95, 0)                   # 15 bonus + 5 bought
    assert res['sys'][0] == '🪙 −20 🍑 · 🛡 2 хода под защитой'
    w = mw.get_world(tg, CID)
    assert [e.kind for e in ws.events(tg, CID, w)].count('bribe') == 1
    assert [p for p in ws.npcs(tg, CID, w) if p.name == 'Комендант'][0].bribes == 1


def test_not_enough_peaches_keeps_the_card_and_a_double_tap_never_pays_twice():
    tg, w = _start()
    _user(tg, 5, 7)
    _set(tg, v=58)
    wr.turn(tg, CID, w, INTIMATE)
    card = wr.view(tg, CID)['card']
    res = wr.choose(tg, CID, card['id'], 'distract')
    assert res == {'ok': False, 'error': 'insufficient_peaches', 'need': 20, 'have': 12, 'show_topup': True}
    assert _bal(tg) == (5, 7) and wr.view(tg, CID)['card']['id'] == card['id']
    assert wr.choose(tg, CID, card['id'], 'nope')['error'] == 'bad_option'
    _set(tg, pending=dict(_state(tg)['pending'], claimed='quiet'))
    assert wr.choose(tg, CID, card['id'], 'quiet')['error'] == 'busy'      # the first tap is still paying
    assert wr.choose(tg, CID, 'other', 'quiet')['error'] == 'gone'


def test_the_crisis_locks_the_input_and_offers_three_exits():
    tg, w = _start(place='governor_hacienda')
    _user(tg, 0, 30)
    _set(tg, v=95, fork_ch=1)
    wr.turn(tg, CID, w, INTIMATE)
    v = wr.view(tg, CID)
    assert v['v'] == 100 and v['level'] == 'caught' and v['label'] == 'Разоблачение' and v['lock'] is True
    card = v['card']
    assert card['kind'] == 'crisis' and card['kick'] == 'разоблачение · 100%'
    assert card['question'] == 'Офицер стражи распахнул дверь. Что делаешь?' and len(card['options']) == 3
    line = wr.prompt_line(w, dict(_state(tg), k='governor_hacienda'))
    assert 'RIGHT NOW an officer of the guard is at the door' in line and 'wait for his choice' in line
    res = wr.choose(tg, CID, card['id'], 'bribe')
    assert res['ok'] and res['v'] == 20 and res['shield'] == 3 and res['lock'] is False and _bal(tg) == (0, 5)
    assert res['sys'][0] == '🪙 −25 🍑 · 🛡 3 хода под защитой'
    assert res['sys'][1] == '📖 В памяти: «Откупились: Офицер стражи ушёл, но запомнил тебя в лицо»'
    st = _state(tg)
    assert st['caught'] == 1 and 'paid an officer of the guard off with a coin' in st['just']
    rs = wr.turn(tg, CID, mw.get_world(tg, CID), 'ты в порядке?')
    assert 'JUST HAPPENED: he paid an officer of the guard off' in wr.prompt_line(w, rs)
    assert 'just' not in _state(tg) and 'note' not in _state(tg)
    ev = [e for e in ws.events(tg, CID, mw.get_world(tg, CID)) if e.kind == 'bribe']
    assert len(ev) == 1 and ev[0].text.startswith('Асьенда наместника: Откупились') and ev[0].pinned


def test_admin_plays_free():
    tg, w = _start()
    _user(tg, 0, 0)
    _set(tg, v=100, pending={'id': 'c1', 'kind': 'crisis', 'ch': 1, 'k': 'havana_tavern', 'turns': 0})
    res = wr.choose(tg, CID, 'c1', 'bribe', free=True)
    assert res['ok'] and res['sys'][0] == '🪙 −25 🍑 (админ — бесплатно) · 🛡 3 хода под защитой' and _bal(tg) == (0, 0)
    w = mw.get_world(tg, CID)
    assert [p for p in ws.npcs(tg, CID, w) if p.name == 'Комендант'][0].bribes == 1


# ── what she reads ────────────────────────────────────────────────────────

def test_prompt_line_and_block():
    w = {'world_id': WID, 'location_key': 'french_mansion'}
    assert wr.prompt_line({'world_id': 'life'}, {'v': 50}) == ''
    assert wr.prompt_line(w, None) == ''
    calm = wr.prompt_line(w, {'v': 12})
    assert calm.startswith('RISK OF BEING CAUGHT: 12%. Who could see them: the marquis, who right now ')
    assert nw.NPC_WHERE['french_mansion'] in calm and 'Nobody is close' in calm
    hot = wr.prompt_line(w, {'v': 93, 'shield': 2, 'k': 'french_mansion'})
    assert 'steps right at the door' in hot and 'safe for 2 more turn(s)' in hot
    fork = wr.prompt_line(w, {'v': 64, 'k': 'french_mansion', 'pending': {'kind': 'fork'}})
    assert 'waits for his move' in fork
    tg, _ = _start()
    _set(tg, v=71)
    block = mw.prompt_block(mw.get_world(tg, CID))
    assert 'RISK OF BEING CAUGHT: 71%' in block and block.index('RISK OF BEING CAUGHT') > block.index(
        nw.prompt_lines(mw.get_world(tg, CID))[:40])
    tg2, w2 = _start(wid='life')   # V3.116.53: every preset world but 🏠/🦴 has its story
    assert 'RISK OF BEING CAUGHT' not in mw.prompt_block(w2)


def test_chat_service_moves_the_thread_before_the_world_block():
    i = CHAT.index("_world['risk_state'] = _wr.turn(user_id, character_id, _world, user_text)")
    assert CHAT.index("if _sw.applies(_world):") < i   # V3.116.52: every story world («Сталкер» too)
    assert i < CHAT.index("messages.append({'role': 'system', 'content': my_world.prompt_block(_world)})")
    assert "_wr.prompt_line(world, world.get('risk_state') or world.get('risk'))" in Path(
        'services/my_world.py').read_text(encoding='utf-8')


# ── API ───────────────────────────────────────────────────────────────────

def _api(monkeypatch, tg, body=None, admin=False):
    from aiohttp.test_utils import make_mocked_request
    monkeypatch.setattr(main.webapp_service, 'validate_init_data', lambda s: [('user', '{}')])
    monkeypatch.setattr(main.webapp_service, 'init_data_user', lambda pairs: {'id': tg})
    monkeypatch.setattr(mw, 'is_admin', lambda t: admin)
    if body is None:
        req = make_mocked_request('GET', f'/webapp/api/world/risk?init_data=x&character_id={CID}')
    else:
        req = make_mocked_request('POST', '/webapp/api/world/risk?init_data=x')

        async def b():
            return dict(body, character_id=CID)
        req.json = b
    r = asyncio.run(main._webapp_api_world_risk(req))
    return r.status, json.loads(r.body)


def test_api_flow(monkeypatch):
    assert "add_get('/webapp/api/world/risk', _webapp_api_world_risk)" in MAIN
    assert "add_post('/webapp/api/world/risk', _webapp_api_world_risk)" in MAIN
    tg = _tg()
    assert _api(monkeypatch, tg) == (200, {'ok': True, 'on': False})
    _start(tg)
    _user(tg, 3, 0)
    _set(tg, v=100, pending={'id': 'c9', 'kind': 'crisis', 'ch': 1, 'k': 'havana_tavern', 'turns': 0})
    s, j = _api(monkeypatch, tg)
    assert s == 200 and j['on'] and j['lock'] and j['card']['id'] == 'c9'
    s, j = _api(monkeypatch, tg, {'card_id': 'c9', 'option': 'bribe'})
    assert s == 402 and j['need'] == 25 and j['have'] == 3
    s, j = _api(monkeypatch, tg, {'card_id': 'c9', 'option': 'bribe'}, admin=True)
    assert s == 200 and j['picked'] == 'bribe' and j['v'] == 20 and _bal(tg) == (3, 0)
    s, j = _api(monkeypatch, tg, {'card_id': 'c9', 'option': 'hide'})
    assert s == 409 and j['error'] == 'gone'
    s, j = _api(monkeypatch, tg, {'card_id': 'c9'})
    assert s == 409


# ── the Mini App ──────────────────────────────────────────────────────────

def test_mini_app_chip_thread_tip_and_cards():
    assert '<button id="worldBarEye" class="wbeye" type="button" style="display:none"></button>' in HTML
    assert '<div class="riskdock" id="riskDock" style="display:none"></div>' in HTML
    assert "inp.placeholder = on ? RK.lockPh : L.input_ph;" in HTML and "lockPh: '🚨 Сначала выбери выход'" in HTML
    for s in ("'/webapp/api/world/risk?init_data='", 'function riskRender(flash)', 'function riskTip(refresh)',
              'function riskPick(card, opt)', "RK_C = { calm: '#7fc8a0', alert: '#e6c36a', danger: '#ec8d4f', "
              "critical: '#e5484d', caught: '#e5484d' }", "lock: '🚨 Сначала выбери, как выкрутиться'",
              "crisis: 'Вас почти поймали!'", "need: (n, h) => 'Нужно ' + n + ' 🍑, у тебя ' + h",
              "if (j.say) sendChat(j.say);", "quickBuy('peaches')", '.rkcard.crisis {', '.rkthread i {',
              '.chat-field.rklock input::placeholder'):
        assert s in HTML, s
    assert HTML.count('riskAfterReply(chatId);') == 2
    assert 'riskApply(null); plotApply(null); lifeApply(null); return; }' in HTML and '  riskApply(w);   // V3.116.47' in HTML
    assert "if (riskLocked()) { toast(RK.lock); return; }" in HTML
    assert not re.search(r'#(?:ff69b4|e91e63|9c27b0|c2185b)', HTML.split('V3.116.47: «👁', 1)[1][:6000], re.I)

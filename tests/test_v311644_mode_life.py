"""V3.116.44: 💍 «Mode: Life» — admin-only world (he is the husband, she is the wife, 25+) with the NTR | NTS switch,
the ❤️ 😈 🔥 meters and «📱 Её телефон» as in the approved mockup (owner: «Mode Life … NTR / NTS … её телефон»).
NTR: a PIN (their wedding date), a real-time window while she is in the shower / asleep, suspicion 0…3 → a new PIN and
the phone closed. NTS: she hands him the phone herself and asks his permission. The phone shows HER READY chat photos."""
import asyncio
import json
import random
import re
from datetime import datetime, timedelta
from pathlib import Path

import config
import main
from services import body_fx as B
from services import chat_service
from services import extra_worlds as xw
from services import extra_worlds4 as x4
from services import mode_life as ml
from services import my_world as mw
from services import my_world_wear as ww
from services import world_places as wp
from services.memory_service import save_message
from services.user_service import ensure_user

HTML = Path('webapp/index.html').read_text(encoding='utf-8')
WID = 'life'
CID = 'anna_01'
NOW = datetime(2026, 12, 20, 21, 0, 0)


def _tg():
    return 6_300_000_000 + random.randrange(10 ** 6)


def _w(n=2, life=None):
    w = mw.WORLDS[WID]
    return {'world_id': WID, 'msg_count': n, 'setting': w['setting'], 'roles': '', 'memory': '', 'level': 5,
            'locations': list(w['locations']), 'outfits': list(w['outfits']), 'quick_buttons': [],
            'location_key': mw.PLACE_WORLDS[WID][1], '_user_key': ('t44', WID), 'dark': w['dark'],
            'historical': w['historical'], 'uid': '44', 'worn_outfit': '', 'life': life or {}}


def _start(monkeypatch):
    tg = _tg()
    monkeypatch.setattr(config, 'ADMIN_TELEGRAM_IDS', {tg})
    assert mw.set_world(tg, [CID], WID)
    return tg


# ── the world: admin-only, everyday, rich like the others ──────────────────

def test_world_is_open_premium_and_everyday(monkeypatch):
    tg, other = _tg(), _tg()
    monkeypatch.setattr(config, 'ADMIN_TELEGRAM_IDS', {tg})
    # V3.116.51 (owner: «для админа оставь только гоблины мир, остальное для всех»): open to all, with 💎 Premium
    assert WID not in mw.ADMIN_ONLY_WORLDS and x4.ADMIN_ONLY == () and WID in xw.OPENED and WID in mw.PREMIUM_WORLDS
    assert WID in mw.EVERYDAY_WORLDS and WID not in xw.NEW_IDS and WID not in mw.NO_CIVILIZATION_WORLDS
    assert mw.PRESET_ORDER.index(WID) == mw.PRESET_ORDER.index('virus') + 1
    plain = {c['id']: c for c in mw.catalog('ru')}
    assert plain[WID]['prem'] and plain[WID]['new'] and 'admin' not in plain[WID]
    cat = {c['id']: c for c in mw.catalog('ru', admin=True)}
    assert 'admin' not in cat[WID] and cat[WID]['emoji'] == '💍' and cat[WID]['name'] == 'Mode: Life'
    assert [r['t'] for r in cat[WID]['roles']] == ['💍 Её муж', '😈 Её любовник']
    assert mw.world_allowed(WID, tg) and mw.world_allowed(WID, other)
    assert mw.needs_premium(WID, other) and not mw.needs_premium(WID, tg)


def test_content_is_as_rich_as_the_other_worlds():
    w = mw.WORLDS[WID]
    assert len(w['locations']) == len(w['buttons']) == 10 and len(w['outfits']) >= 5
    assert len(w['intros_ru']) == len(w['intros_en']) == 5 and mw.intro_text(WID) in w['intros_ru']
    assert w['roles_ru'].startswith('Ты в этом мире — его жена') and 'Never' in w['safety'] and 'NEVER' not in w['safety']
    assert len(ww.HAIRSTYLES[WID]) == 6 and len(ww.WARDROBE[WID]) == 10 and len(ww.CHAPTER_WARDROBE[WID]) == 8
    assert [len(t) for t in ww.OUTFIT_TIERS[WID]] == [4, 4, 4] and len(ww.SCENES[WID]) == 12
    assert [c[1] for c in mw.CHAPTERS[WID]] == ['Обычная жизнь', 'Задержки на работе', 'Корпоратив', 'Командировка',
                                               'Секреты', 'Выбор']
    assert len(wp.PLACES[WID]) == 8 and wp.DEFAULT[WID] == 'lf_home' and xw.MASSAGE[WID][0].count('массаж') == 1
    assert not w['historical'] and not w['dark'] and xw.HOT_START[WID]
    assert B.PACKS[WID]['trader'] == 'Аптека в ТЦ' and "life: R('🧴 Косметичка')" in HTML


def test_adults_consent_and_only_her_in_photos():
    w = mw.WORLDS[WID]
    text = (w['plot'] + ' ' + w['safety']).lower()
    for bad in ('student', 'school', 'teen', 'daughter', 'sister', 'child', 'kid'):
        assert not re.search(r'\b' + bad, text), bad
    assert 'blackmail' in text and 'drug' in text and 'forces' in text and '«стоп»' in text
    assert 'only her' in w['safety']
    names = re.compile(r'Роберт|Robert|Катя|Katya|Айви|Ivy')
    assert not names.search(w['photo_setting'])
    for s in ww.SCENES[WID]:
        assert not names.search(s[-1]), s
    for bg in (p[2] for p in wp.PLACES[WID].values()):
        assert not names.search(bg), bg


# ── state, meters, the window, PIN and suspicion ───────────────────────────

def test_default_state_pins_are_two_different_dates():
    st = ml.default_state('x')
    assert st['mode'] == 'ntr' and (st['love'], st['tempt'], st['lust'], st['susp']) == (6, 2, 3, 0)
    d, m = st['wed']
    assert st['pin'] == f'{d:02d}{m:02d}' and len(st['album_pin']) == 4 and st['pin'] != st['album_pin']
    assert ml.default_state('x') == st                                  # stable per pair


def test_tick_moves_the_meters_with_the_story():
    st = ml.default_state('t')
    ml.tick(st, 24, 0, NOW)
    assert st['tempt'] == 4 and st['lust'] == 5 and st['tick'] == 24     # love 6 → temptation grows
    st['love'] = 8
    ml.tick(st, 36, 0, NOW)
    assert st['tempt'] == 3                                             # love high → it fades
    ml.tick(st, 36, 5, NOW)
    assert st['tempt'] == 5                                             # NTR: never below the chapter
    ml.tick(st, 36, 5, NOW)
    assert st['lust'] == 6                                              # no double counting
    st.update(susp=2, susp_at=(NOW - timedelta(hours=49)).isoformat())
    ml.tick(st, 36, 0, NOW)
    assert st['susp'] == 0


def test_shower_and_sleep_open_the_window_in_ntr_only():
    assert ml.detect_moment('Иду в душ, не скучай 🚿') == 'shower'
    assert ml.detect_moment('Я в душ, подождёшь?') == 'shower'
    assert ml.detect_moment('Всё, засыпаю… спокойной ночи ❤️') == 'sleep'
    assert ml.detect_moment('У меня на душе спокойно') == ''
    st = ml.default_state('w')
    assert ml.open_window(st, 'shower', NOW) and ml.window_left(st, NOW) == ml.WINDOW_SECONDS == 480
    assert not ml.open_window(st, 'shower', NOW)                       # one window at a time
    assert st['win_n'] == 1 and ml.phone_open_ok(st, NOW) and not ml.unlocked(st, NOW)
    assert not ml.phone_open_ok(st, NOW + timedelta(seconds=481))
    nts = ml.default_state('n')
    ml.set_mode(nts, 'nts')
    assert not ml.open_window(nts, 'shower', NOW) and ml.phone_open_ok(nts, NOW) and ml.unlocked(nts, NOW)


def test_pin_hints_wrong_tries_and_the_lock():
    st = ml.default_state('p')
    ml.open_window(st, 'shower', NOW)
    assert ml.try_pin(st, '9999' if st['pin'] != '9999' else '0000', NOW)['error'] == 'wrong_pin'
    assert ml.window_left(st, NOW) == 480 - ml.WRONG_PIN_COST
    assert ml.take_hint(st, NOW)['hint'].startswith('💡 Четыре цифры')
    assert 'важная для вас' in ml.take_hint(st, NOW)['hint']
    d, m = st['wed']
    assert f'{d} {ml.MONTHS[m - 1]}' in ml.take_hint(st, NOW)['hint']
    assert ml.window_left(st, NOW) == 480 - ml.WRONG_PIN_COST - ml.HINT_COST
    assert ml.try_pin(st, st['pin'], NOW)['ok'] and ml.unlocked(st, NOW) and st['pin_known']
    # three wrong tries in a row → suspicion +1; suspicion 3 → a new PIN and the phone closed for LOCK_HOURS
    st2 = ml.default_state('q')
    old = st2['pin']
    ml.open_window(st2, 'sleep', NOW)
    st2['susp'] = 2
    bad = '0000' if old != '0000' else '1111'
    r = [ml.try_pin(st2, bad, NOW) for _ in range(3)][-1]
    assert r['changed'] and st2['pin'] != old and st2['susp'] == 0 and st2['love'] == 5
    assert ml.locked_left(st2, NOW) == ml.LOCK_HOURS * 3600 and not ml.phone_open_ok(st2, NOW)
    assert not ml.open_window(st2, 'shower', NOW)
    assert 'сменила пароль' in ml.hint_text(dict(st2, hint=1))


def test_asking_for_the_pin():
    st = ml.default_state('a')
    st['love'] = 8
    r = ml.ask_pin(st, NOW)
    assert r['told'] and 'день нашей свадьбы' in r['say'] and st['pin_known'] and st['susp'] == 1
    st2 = ml.default_state('b')
    r2 = ml.ask_pin(st2, NOW)
    assert not r2['told'] and 'Зачем тебе мой пароль' in r2['say'] and st2['susp'] == 1
    ml.set_mode(st2, 'nts')
    assert ml.ask_pin(st2, NOW)['told'] and st2['susp'] == 0


def test_caught_when_time_runs_out_once_per_window():
    st = ml.default_state('c')
    ml.open_window(st, 'shower', NOW)
    assert not ml.caught(st, NOW + timedelta(minutes=2))['caught'] and st['love'] == 6   # a stale client: she is still in the shower
    later = NOW + timedelta(seconds=ml.WINDOW_SECONDS + 1)
    r = ml.caught(st, later)
    assert r['caught'] and 'Шум воды стих' in r['say'] and r['her'] and st['love'] == 5 and st['susp'] == 1
    assert not ml.caught(st, later)['caught'] and not ml.window_left(st, later)


def test_tools_ntr_and_nts():
    st = ml.default_state('t')
    st['phone'] = ml.seed_content(st, 1, 'Анна', NOW)
    ml.open_window(st, 'shower', NOW)
    assert ml.tool(st, 'save', 'robert', '/webapp/media/a.jpg', NOW)['ok'] and st['saved'] == ['/webapp/media/a.jpg']
    ml.tool(st, 'save', 'robert', 'https://evil/x.jpg', NOW)
    assert st['saved'] == ['/webapp/media/a.jpg']
    assert ml.tool(st, 'remember', 'robert', '', NOW)['ok'] and st['known'][0].startswith('«Бухгалтерия Р.»: Роберт:')
    r = ml.tool(st, 'ask', 'robert', '', NOW)
    assert r['close'] and 'Бухгалтерия Р.' in r['send'] and st['love'] == 5 and st['susp'] == 1
    assert not ml.window_left(st, NOW)
    assert ml.tool(st, 'allow', 'robert', '', NOW)['ok'] is False        # NTS only
    ml.set_mode(st, 'nts')
    t0, l0 = st['tempt'], st['love']
    assert ml.tool(st, 'allow', 'robert', '', NOW)['send'].startswith('Разрешаю') and st['tempt'] == t0 + 1
    assert ml.tool(st, 'not_now', 'robert', '', NOW)['send'] and st['love'] == l0 + 1
    assert ml.tool(st, 'ask', 'katya', '', NOW)['send'].startswith('Почитал') and st['susp'] == 0


def test_acts_raise_the_meters_once_per_cooldown():
    st = ml.default_state('k')
    assert ml.apply_act(st, 'cinema', NOW) == {'love': 1, 'tempt': -1} and st['love'] == 7 and st['tempt'] == 1
    assert ml.apply_act(st, 'cinema', NOW + timedelta(hours=1)) == {}
    assert ml.apply_act(st, 'cinema', NOW + timedelta(hours=7))['love'] == 1
    assert ml.apply_act(st, 'massage', NOW) == {'love': 1, 'lust': 1}
    assert 'кино' in ml.ACT_TEXT['cinema']


# ── the chat prompt ────────────────────────────────────────────────────────

def test_prompt_line_mode_meters_and_what_he_knows():
    assert ml.prompt_line(None) == '' and ml.prompt_line({'world_id': 'medieval'}) == ''
    st = ml.default_state('l')
    line = ml.prompt_line(_w(2, st))
    assert line.startswith('MODE: NTR — BEHIND HIS BACK') and '❤️ love 6/10' in line and '😈 temptation 2/10' in line
    assert 'blackmail' in line and 'SHE SUSPECTS' not in line and 'HE KNOWS' not in line
    st.update(susp=2, known=['«Катя 💅»: Катя: ну что, было??'])
    line = ml.prompt_line(_w(2, st))
    assert 'SHE SUSPECTS he checks her phone (2/3)' in line and 'HE KNOWS (he read it in her phone): «Катя 💅»' in line
    st['mode'] = 'nts'
    assert ml.prompt_line(_w(2, st)).startswith('MODE: NTS — WITH HIS CONSENT')
    # it rides the world rule of both prompts
    pb, tb = mw.prompt_block(_w(2, st)), mw.top_block(_w(2, st))
    assert 'MODE: NTS — WITH HIS CONSENT' in pb and 'MODE: NTS — WITH HIS CONSENT' in tb
    assert 'MODE: NT' not in mw.mech_line(dict(_w(2), world_id='medieval', life=None))


# ── her phone content ──────────────────────────────────────────────────────

def test_seed_content_follows_the_temptation_band_and_mode():
    st = ml.default_state('s')
    ph = ml.seed_content(st, 0, 'Анна', NOW)
    rob = [m['x'] for m in ph['chats']['robert']]
    assert 'Зря. Я бы заметил.' in rob and not any(m.get('photo') for m in ph['chats']['robert'])
    bd, bm = st['bday']
    assert f'{bd} {ml.MONTHS[bm - 1]}' in ph['chats']['katya'][0]['x']             # the album clue
    assert ph['chats']['office'][0]['x'].startswith('Ирина: встречаем нового коллегу')
    st['tempt'] = 9
    hot = ml.seed_content(dict(st, phone={}), 3, 'Анна', NOW)
    assert any(m.get('photo') for m in hot['chats']['robert']) and any(m.get('deleted') for m in hot['chats']['robert'])
    assert hot['looper'][0]['img'] and 'Камера 4' in hot['cctv'][0]['cam']
    nts = ml.seed_content(dict(st, phone={}, mode='nts'), 3, 'Анна', NOW)
    assert any('Муж в курсе' in m['x'] or 'Он разрешил' in m['x'] for m in nts['chats']['robert'])
    for cid, (title, av, color) in ml.CHATS.items():
        assert color.lower() not in ('#c06a8a', '#7a5b8a')                            # no pink / purple


def test_merge_generated_validates_the_model_json():
    st = ml.default_state('g')
    st['phone'] = ml.seed_content(st, 0, 'Анна', NOW)
    n0 = len(st['phone']['chats']['robert'])
    raw = ('Вот: {"robert": [{"f": "r", "x": "Ты сегодня красивая"}, {"f": "h", "x": "", "del": true}, '
           '{"f": "x", "x": "чужой"}, {"f": "h", "x": "лови", "photo": true}], "katya": [{"f": "k", "x": "ну?"}], '
           '"office": ["Шеф: планёрка в 9"], "looper": {"x": "кофе ☕", "c": "😏", "img": true}, '
           '"cctv": {"t": "20:10", "cam": "Камера 2 · Опенспейс", "x": "Они смеются у принтера"}}')
    data = ml._parse(raw)
    assert ml.merge_generated(st, data, NOW)
    rob = st['phone']['chats']['robert'][n0:]
    assert [m['f'] for m in rob] == ['r', 'h', 'h'] and rob[1]['deleted'] and rob[2]['photo']
    assert st['phone']['looper'][0]['x'] == 'кофе ☕' and st['phone']['cctv'][0]['x'] == 'Они смеются у принтера'
    assert not ml.merge_generated(ml.default_state('z'), {'robert': 'bad'}, NOW)
    assert ml._parse('no json') is None


def test_phone_view_uses_her_ready_photos_and_hides_nude_ones():
    st = ml.default_state('v')
    st['tempt'] = 8
    st['phone'] = ml.seed_content(st, 2, 'Анна', NOW)
    photos = [{'url': f'/webapp/media/p{i}.jpg', 'nude': i in (1, 4)} for i in range(8)]
    him = [{'f': 'u', 'x': 'Привет', 't': '20:00'}, {'f': 'h', 'x': 'Привет, любимый', 't': '20:01'}]
    v = ml.phone_view(st, photos, him, 'Анна', NOW)
    ids = [c['id'] for c in v['chats']]
    assert ids[:3] == ['robert', 'katya', 'him'] and v['chats'][0]['title'] == 'Бухгалтерия Р.' and v['chats'][0]['sus']
    assert v['chats'][2]['rows'][1]['x'] == 'Привет, любимый'
    g = v['gallery']
    assert all(not p['url'].endswith(('p1.jpg', 'p4.jpg')) for p in g['recent'])
    assert g['hidden_count'] == 2 and not g['album_open'] and g['hidden'] == [] and 'день рождения' in g['album_hint']
    sent = [r['img'] for r in v['chats'][0]['rows'] if r.get('img')]
    assert sent and sent[0] == '/webapp/media/p1.jpg'                                 # band 2: the photo he was sent
    assert v['wallpaper'] == '/webapp/media/p0.jpg' and v['looper'][0]['me'] == 'anna.v'
    ml.open_window(st, 'shower', NOW)
    st['unlocked_n'] = st['win_n']
    assert ml.try_album(st, st['album_pin'], NOW)['ok']
    v2 = ml.phone_view(st, photos, him, 'Анна', NOW)
    assert v2['gallery']['album_open'] and v2['gallery']['hidden'] == ['/webapp/media/p1.jpg', '/webapp/media/p4.jpg']
    lock = ml.lock_view(st, photos, NOW)
    assert lock['notifs'][0]['blur'] and lock['wallpaper'] == '/webapp/media/p0.jpg' and lock['pin_len'] == 4
    pub = ml.public(st, NOW)
    assert 'pin' not in pub and 'album_pin' not in pub and pub['window']['open'] and pub['unlocked']


# ── the chat hook and the API ──────────────────────────────────────────────

def test_world_view_carries_the_life_state_and_after_turn_opens_the_window(monkeypatch):
    tg = _start(monkeypatch)
    w = mw.get_world(tg, CID)
    assert w['character_id'] == CID and w['life'] == {}
    assert ml.after_turn(tg, CID, 'Ну всё, иду в душ 🚿') == 'shower'
    st = ml.get_state(tg, CID)
    assert st['win_reason'] == 'shower' and ml.window_left(st) > 470
    assert mw.get_world(tg, CID)['life']['win_n'] == 1
    assert 'MODE: NTR' in mw.prompt_block(mw.get_world(tg, CID))
    assert ml.after_turn(tg, 'nobody_01', 'иду в душ') == ''                    # not in Life → nothing


def test_chat_service_hooks_after_turn():
    src = Path(chat_service.__file__).read_text(encoding='utf-8')
    assert "    _world = None\n    try:\n        from services import my_world\n        _world = my_world.get_world" in src
    tail = src.split('async def proactive_reply(', 1)[0][-900:]
    assert "_world.get('world_id') == 'life'" in tail and '_ml.after_turn(user_id, character_id' in tail


def _api(monkeypatch, tg, body=None):
    from aiohttp.test_utils import make_mocked_request
    monkeypatch.setattr(main.webapp_service, 'validate_init_data', lambda s: [('user', '{}')])
    monkeypatch.setattr(main.webapp_service, 'init_data_user', lambda pairs: {'id': tg})
    monkeypatch.setattr(main, '_world_lang', lambda t: 'ru')
    if body is None:
        req = make_mocked_request('GET', f'/webapp/api/life?init_data=x&character_id={CID}')
    else:
        req = make_mocked_request('POST', '/webapp/api/life?init_data=x')

        async def b():
            return dict(body, character_id=CID)
        req.json = b
    r = asyncio.run(main._webapp_api_life(req))
    return r.status, json.loads(r.body)


def test_api_flow_ntr(monkeypatch):
    tg = _start(monkeypatch)
    uid = ensure_user(tg)
    for i in range(3):
        save_message(uid, CID, 'assistant', f'фото {i}', media_kind='photo', media_url=f'/webapp/media/q{i}.jpg',
                     media_nude=(i == 2))
    s, j = _api(monkeypatch, tg)
    assert s == 200 and j['life']['mode'] == 'ntr' and j['chapter']['title'] == 'Обычная жизнь' and j['name'] == 'Анна'
    s, j = _api(monkeypatch, tg, {'action': 'open'})
    assert not j['ok'] and j['error'] == 'no_window'
    s, j = _api(monkeypatch, tg, {'action': 'content'})
    assert not j['ok'] and j['error'] == 'locked'
    ml.after_turn(tg, CID, 'засыпаю, сладких снов')
    s, j = _api(monkeypatch, tg, {'action': 'open'})
    assert j['ok'] and j['lock']['wallpaper'] == '/webapp/media/q1.jpg' and j['life']['window']['reason'] == 'sleep'
    pin = ml.get_state(tg, CID)['pin']
    s, j = _api(monkeypatch, tg, {'action': 'unlock', 'pin': pin})
    assert j['result']['ok'] and j['life']['unlocked']
    s, j = _api(monkeypatch, tg, {'action': 'content'})
    assert j['ok'] and j['phone']['chats'][0]['id'] == 'robert' and j['phone']['gallery']['hidden_count'] == 1
    s, j = _api(monkeypatch, tg, {'action': 'tool', 'tool': 'remember', 'chat': 'katya'})
    assert j['result']['ok'] and j['life']['known'] == 1
    s, j = _api(monkeypatch, tg, {'action': 'act', 'act': 'massage'})
    assert j['gain'] == {'love': 1, 'lust': 1} and 'массаж' in j['text']
    s, j = _api(monkeypatch, tg, {'action': 'act', 'act': 'rob'})
    assert s == 400
    s, j = _api(monkeypatch, tg, {'action': 'cctv'})
    assert j['cctv'] and j['cctv'][0]['cam'].startswith('Камера')
    s, j = _api(monkeypatch, tg, {'action': 'caught'})
    assert not j['result']['caught'] and j['life']['window']['open']     # the timer has not run out yet
    _real_now = ml._now
    monkeypatch.setattr(ml, '_now', lambda: _real_now() + timedelta(seconds=ml.WINDOW_SECONDS + 5))
    s, j = _api(monkeypatch, tg, {'action': 'caught'})
    assert j['result']['caught'] and not j['life']['window']['open']
    from services.memory_service import get_recent_messages
    assert get_recent_messages(uid, CID, 1)[0].content == j['result']['her']    # her reaction lands in the chat
    s, j = _api(monkeypatch, tg, {'action': 'mode', 'mode': 'nts'})
    assert j['life']['mode'] == 'nts' and j['life']['phone_ok']
    s, j = _api(monkeypatch, tg, {'action': 'open'})
    assert j['ok'] and j['lock'] is None


def test_api_needs_the_life_world(monkeypatch):
    tg = _start(monkeypatch)
    s, j = _api(monkeypatch, _tg())   # V3.116.51: not admin-only any more — he just is not in the world
    assert s == 409 and j['error'] == 'not_life'
    mw.set_world(tg, [CID], 'default')
    s, j = _api(monkeypatch, tg)
    assert s == 409 and j['error'] == 'not_life'
    src = Path('main.py').read_text(encoding='utf-8')
    assert "app.router.add_get('/webapp/api/life', _webapp_api_life)" in src
    assert "app.router.add_post('/webapp/api/life', _webapp_api_life)" in src


# ── the app ────────────────────────────────────────────────────────────────

def test_html_bar_phone_and_hooks():
    for el in ('id="lifeBar"', 'id="lifeMeters"', 'id="lifePill"', 'id="lifeActs"', 'id="phoneSheet"', 'id="lfpBody"',
               'id="lfpTimer"', 'id="lfpPut"'):
        assert el in HTML, el
    assert HTML.index('id="worldQuick"') < HTML.index('id="lifeBar"')
    for s in ("phone: '📱 Её телефон'", "cam: '📹 Камера офиса'", "cinema: '🎬 Кино'", "take: '📱 Взять её телефон'",
              "ask_cost: '❤️ −1 · подозрение +1'", "allow: '✅ Разрешаю'", "not_now: '✋ Не сейчас'"):
        assert s in HTML, s
    assert 'lifeApply(w);' in HTML and 'lifeApply(null); return; }' in HTML
    assert "function lifeAfterReply(chatId) {\n  if (WORLD && WORLD.id === 'life') setTimeout(() => lifeRefresh(chatId), 1800);" in HTML
    assert 'lifeAfterReply(chatId);   // V3.116.44' in HTML
    assert "'/webapp/api/life?init_data='" in HTML and "localStorage.setItem(key, String(LIFE.window.n))" in HTML
    css = HTML.split('/* V3.116.44: 💍', 1)[1].split('</style>', 1)[0]
    for bad in ('#c06a8a', '#7a5b8a', 'pink', 'purple', 'violet'):
        assert bad not in css.lower(), bad
    assert '.lf-acts button.hot { background: var(--acg); color: var(--on);' in css


def test_phone_times_are_moscow_and_never_in_the_future():
    import random
    # 18:16 UTC = 21:16 in Moscow: «today» messages may not be stamped 23:23
    now = datetime(2026, 12, 20, 18, 16, 0)
    for seed in range(40):
        ts = ml._times(5, random.Random(seed), 18, 23, now)
        assert ts == sorted(ts) and all('00:00' <= t <= '21:15' for t in ts), ts
    # just after midnight in Moscow there is still a valid (early) time
    early = datetime(2026, 12, 20, 21, 5, 0)   # 00:05 MSK
    assert all(t <= '00:04' for t in ml._times(3, random.Random(1), 18, 23, early))
    assert ml._msk(early).strftime('%Y-%m-%d') == '2026-12-21'


def test_a_mode_switch_does_not_repeat_the_day_and_the_clock_never_runs_back():
    st = ml.default_state('dup')
    st['tempt'] = 9
    st['phone'] = ml.seed_content(st, 0, 'Анна', NOW)
    st['mode'] = 'nts'                                    # same day, new key -> seeded again
    st['phone'] = ml.seed_content(st, 0, 'Анна', NOW)
    st['phone'] = ml.seed_content(st, 0, 'Анна', NOW)    # and once more: nothing new to add
    for cid in ('robert', 'katya', 'office'):
        rows = st['phone']['chats'][cid]
        texts = [(m['d'], m['x']) for m in rows if m['x']]
        assert len(texts) == len(set(texts)), cid
        ts = [m['t'] for m in rows if m['d'] == rows[-1]['d']]
        assert ts == sorted(ts), (cid, ts)
    assert any('Он разрешил' in m['x'] or 'Муж в курсе' in m['x'] for m in st['phone']['chats']['robert'])
    rob = [m['x'] for m in st['phone']['chats']['robert'] if m['x']]
    assert len(rob) == len(set(rob))

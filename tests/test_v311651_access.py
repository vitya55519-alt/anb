"""V3.116.51 (owner: «Показать только новым пользователям и на главном экране выбора режима общения добавить строку с
ссылкой, что можно настроить под себя любую героиню… половина миров можно играть, половина с премиумом, для режима
лайв добавь роль что игрок любовник, для админа оставь только гоблины мир, остальное для всех»).

- «✨ Настрой её под себя» before the dialogue — newcomers only (api_me ``new_user``); «⚡ Ещё» keeps it for everyone;
- the entry screen (#modeScreen) has one line «Любую героиню можно настроить под себя» → the explainer without a chat;
- worlds: 11 free, 11 with 💎 Premium (the start and a new run are gated, 402); admin-only = 🦴 goblins;
- 💍 Mode: Life — «😈 Её любовник»: he takes Роберт's place, her husband Андрей stays at home."""
import asyncio
import json
import random
import re
from pathlib import Path

import config
import main
from services import access_service
from services import extra_worlds as xw
from services import mode_life as ml
from services import my_world as mw
from services import webapp_service
from services.memory_service import save_message
from services.user_service import ensure_user

HTML = Path('webapp/index.html').read_text(encoding='utf-8')
MAIN = Path('main.py').read_text(encoding='utf-8')
FREE = {'medieval', 'dark_fantasy', 'space', 'cyberpunk', 'pirates', 'zombie', 'arctic', 'japan', 'island',
        'invisible', 'wrong_number', 'vikings'}
LOVER = 'Я — твой любовник: ты замужем за Андреем, а я твой новый коллега, и мы встречаемся тайно.'


def _tg():
    return 6_510_000_000 + random.randrange(10 ** 6)


def _fn(name: str) -> str:
    i = HTML.index('function ' + name + '(')
    j = HTML.index('\n}\n', i)
    return HTML[i:j]


def _life(roles='', mode='ntr'):
    w = mw.WORLDS['life']
    st = ml.default_state('x')
    st['mode'] = mode
    return {'world_id': 'life', 'msg_count': 5, 'setting': w['setting'], 'roles': roles, 'memory': '', 'level': 5,
            'locations': list(w['locations']), 'outfits': list(w['outfits']), 'quick_buttons': [],
            'location_key': mw.PLACE_WORLDS['life'][1], '_user_key': ('t51', 'life'), 'dark': w['dark'],
            'historical': w['historical'], 'uid': '51', 'worn_outfit': '', 'life': st}


# ── half free, half 💎 Premium; only 🦴 stays the owner's ──────────────────────────────────────────

def test_worlds_split_half_free_half_premium():
    cat = {c['id']: c for c in mw.catalog('ru')}
    ids = set(cat) - {'default'}
    prem = {w for w in ids if cat[w].get('prem')}
    assert prem == set(mw.PREMIUM_WORLDS) and ids - prem == FREE
    assert len(prem) == len(ids - prem) == 12   # V3.116.79: 🎩 premium, 🛶 free
    assert 'goblins' not in cat and not cat['default'].get('prem')
    assert {'stalker', 'life', 'virus', 'new_world_colonies'} <= prem
    assert mw.ADMIN_ONLY_WORLDS == frozenset({'goblins'}) and set(xw.OPENED) == {'virus', 'life'}
    assert all(mw.world_allowed(w, _tg()) for w in ids)


def test_premium_gate_and_who_passes(monkeypatch):
    user, owner = _tg(), _tg()
    monkeypatch.setattr(config, 'ADMIN_TELEGRAM_IDS', {owner})
    assert all(mw.needs_premium(w, user) for w in mw.PREMIUM_WORLDS)
    assert not any(mw.needs_premium(w, user) for w in FREE | {'default'})
    assert not any(mw.needs_premium(w, owner) for w in mw.PREMIUM_WORLDS)   # the owner plays everything
    # he still sees which worlds carry 💎 (the split is his), the app only skips the gate for him
    assert {c['id'] for c in mw.catalog('ru', admin=True) if c.get('prem')} == set(mw.PREMIUM_WORLDS)
    monkeypatch.setattr(access_service, 'is_premium', lambda t: True)
    assert not any(mw.needs_premium(w, user) for w in mw.PREMIUM_WORLDS)


def test_api_answers_402_for_a_premium_world(monkeypatch):
    from aiohttp.test_utils import make_mocked_request
    tg = _tg()
    monkeypatch.setattr(main.webapp_service, 'validate_init_data', lambda s: [('user', '{}')])
    monkeypatch.setattr(main.webapp_service, 'init_data_user', lambda pairs: {'id': tg})
    monkeypatch.setattr(main, '_world_lang', lambda t: 'ru')

    def post(wid):
        req = make_mocked_request('POST', '/webapp/api/world?init_data=x')

        async def body():
            return {'character_id': 'anna_01', 'world_id': wid}
        req.json = body
        return asyncio.run(main._webapp_api_world(req))

    r = post('stalker')
    assert r.status == 402 and json.loads(r.body)['error'] == 'premium_required'
    assert (mw.get_world(tg, 'anna_01') or {}).get('world_id') != 'stalker'
    # a new run (забег) of 🌎 «Новый Свет» is a new start too
    i = MAIN.index('async def _webapp_api_world_replay')
    rep = MAIN[i:MAIN.index('\nasync def ', i + 10)]
    assert "if my_world.needs_premium(wid, telegram_id):" in rep   # V3.116.52: the world of this run («Сталкер» too)
    assert "wid = cfg.pop('_world', '') or world_plot.WORLD_ID" in rep and "'premium_required'}, status=402" in rep


def test_app_shows_the_badge_and_sends_him_to_premium():
    sheet = _fn('openWorldSheet')
    assert "(w.prem ? '<span class=\"wnew wprem\">💎</span>' : '')" in sheet
    assert "const lockedPrem = !(ME && (ME.premium || ME.admin));" in sheet
    assert 'Без значка — играй бесплатно · 💎 — открывается с Премиумом' in sheet
    assert "if (pw.prem && !(ME && (ME.premium || ME.admin))) { toast(worldPremText()); shopGate('spicy'); return; }" in sheet
    assert "if (!k.ok && k.error === 'premium_required') { toast(worldPremText()); shopGate('spicy'); return; }" in sheet
    assert HTML.count("!k.ok && k.error === 'premium_required'") == 2   # the start and «🔁 Новый забег»
    assert "'Этот мир открывается с Premium 💎'" in _fn('worldPremText')


# ── «✨ Настрой её под себя» — newcomers only; the entry screen line for everyone ────────────────

def test_api_me_says_who_is_new():
    tg = _tg()
    uid = ensure_user(tg, 'Витя')
    assert webapp_service.api_me(tg)['new_user'] is True
    save_message(uid, 'anna_01', 'assistant', 'Привет!')   # her opener does not count
    assert webapp_service.api_me(tg)['new_user'] is True
    save_message(uid, 'anna_01', 'user', 'привет')
    assert webapp_service.api_me(tg)['new_user'] is False
    assert webapp_service._is_new_user(None) is True


def test_card_waits_for_a_newcomer_only():
    assert 'return introFits(c) && !!(ME && ME.new_user);' in _fn('introWanted')
    assert "g('featIntro').style.display = introFits(CHAT) ? '' : 'none';" in HTML
    send = _fn('sendChat')
    assert send.index('chatBusySet.add(chatId);') < send.index('if (ME) ME.new_user = false;')
    assert 'chatBusySet.add(id); if (ME) ME.new_user = false; return id;' in HTML   # his voice note / photo too


def test_entry_screen_line_opens_the_explainer_without_a_chat():
    assert '<div class="ms-sub" id="msSub"></div>\n  <button type="button" class="ms-tune" id="msTune"></button>\n  <div class="cards" id="msCards"></div>' in HTML
    ms = _fn('openModeScreen')
    assert 'Любую героиню можно настроить под себя' in ms and 'причёска · одежда · манера общения · семейное положение' in ms
    assert "tune.onclick = () => openIntroView('', { nochat: true });" in ms
    iv = _fn('openIntroView')
    assert "const nochat = !!(opts && opts.nochat) || !CHAT;" in iv
    assert "classList.toggle('ixtop', !!(opts && opts.nochat))" in iv
    assert "(nochat ? '' : '<button type=\"button\" class=\"ixlink\"" in iv   # no «open it» buttons without a heroine
    assert 'Понятно — выбрать режим' in iv and 'data-ixstart' not in iv   # V3.116.83: no card waits for a start
    css = HTML[HTML.index('/* V3.116.51:'):HTML.index('.wfree {')]
    assert '#introView.ixtop { z-index: 49; }' in css   # above #modeScreen (47)
    colors = set(re.findall(r'#[0-9a-fA-F]{3,6}\b', css)) - {'#introView'}
    assert not colors and not re.search(r'pink|purple|violet|magenta', css)   # noir-gold vars only


# ── 💍 Mode: Life — «😈 Её любовник» ─────────────────────────────────────────────────────────

def test_lover_role_chip_and_detection():
    roles = [r[0] for r in mw.WORLDS['life']['his_roles']]
    assert roles == ['💍 Её муж', '😈 Её любовник']
    assert ml.is_lover(LOVER) and ml.is_lover('your lover') and not ml.is_lover('Я — твой муж') and not ml.is_lover('')
    assert ml.her_role_ru(LOVER) == ml.LOVER_ROLE_RU and ml.her_role_ru('') == ''
    assert 'замужем за Андреем' in ml.LOVER_ROLE_RU and 'любовник' in ml.LOVER_ROLE_RU


def test_lover_prompt_takes_roberts_place():
    ntr = ml.prompt_line(_life(LOVER))
    assert ntr.startswith('HE IS HER LOVER, NOT HER HUSBAND') and 'BEHIND HER HUSBAND\'S BACK' in ntr
    assert '[NPC: Андрей]' in ntr and 'never in her photos' in ntr and 'no blackmail' in ntr
    nts = ml.prompt_line(_life(LOVER, 'nts'))
    assert 'HER HUSBAND KNOWS' in nts and 'BEHIND HER HUSBAND' not in nts
    husband = ml.prompt_line(_life('Я — твой муж'))
    assert husband.startswith('MODE: NTR — BEHIND HIS BACK') and 'HE IS HER LOVER' not in husband
    tb = mw.top_block(_life(LOVER))
    assert ml.LOVER_ROLE_RU in tb and mw.WORLDS['life']['roles_ru'] not in tb
    assert mw.WORLDS['life']['roles_ru'] in mw.top_block(_life('Я — твой муж'))


def test_lover_intro_and_app_bar():
    assert mw.intro_text('life', 'ru', roles=LOVER) in ml.LOVER_INTROS_RU
    assert mw.intro_text('life', 'en', roles=LOVER) in ml.LOVER_INTROS_EN
    assert mw.intro_text('life', 'ru') in mw.WORLDS['life']['intros_ru']
    assert 'intro = my_world.intro_text(world_id, lang, roles=roles)' in MAIN
    assert "out['life']['lover'] = ml.is_lover((w2 or w).get('roles'))" in MAIN
    bar = _fn('lifeRenderBar')
    lov = bar[bar.index('const acts = lover ?'):]
    lov = lov[:lov.index('\n')]
    assert "'phone'" not in lov.split(':')[0] and "['date', LF.date]" in lov
    assert "lover ? LF.love_l : LF.love" in bar and "LIFE.lover ? LF.mode_nts_l : LF.mode_nts" in bar
    assert "love_l: '❤️ К мужу', tempt_l: '😈 К тебе'" in HTML
    assert 'LIFE.lover ||' in _fn('lifeNote')

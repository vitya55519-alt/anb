"""V3.116.53 «всё в одном»: the story engine for 18 more worlds + a quiet log for upstream outages."""
from __future__ import annotations

import json
import logging
import random
import re
import sys
from pathlib import Path

import pytest

from models.app_models import UserWorld, WorldEnding
from services import log_quiet as lq
from services import my_world as mw
from services import story_worlds as sw
from services import world_plot as wp
from services import world_risk as wr
from services.db import SessionLocal

HTML = Path('webapp/index.html').read_text(encoding='utf-8')
MAIN = Path('main.py').read_text(encoding='utf-8')
CID = 'zhanna_01'
_GORE = re.compile(r'(?i)\bкров(?!ат)|труп|ранен|смерт|убий|расчлен|blood|corpse|wound|\bkill|gore|dead body')
_BANNED = re.compile(r'(?i)школ|школьн|несовершеннолет|подрост|мальчик|девочк|\bребён|сестр[аеуы] (?:её|его)|'
                     r'\bотец\b|\bмать\b|раб(?:а|ыня|ство)\b|связан|похит|шантаж|снотворн|напоить|в плену|'
                     r'school|minor|teen|\bboy\b|\bkid\b|slave|kidnap|blackmail|drug(?:ged)?\b|trophy|трофе')
_PRONOUN = re.compile(r'^(?:Ты|Мы|Она|Он|Я|Вы)\b')


def _rec(exc: BaseException, level=logging.ERROR) -> logging.LogRecord:
    try:
        raise exc
    except BaseException:
        return logging.LogRecord('t', level, __file__, 1, 'scene memory failed for %s', ('u1',), sys.exc_info())


# ───────── (A) the log: an outage is a warning, a bug keeps its traceback ─────────

def test_upstream_outage_is_a_one_line_warning():
    for exc in (TimeoutError(), RuntimeError('LLM unavailable: NanoGPT: 503'), ConnectionResetError('peer')):
        r = _rec(exc)
        assert lq.QuietTransient().filter(r) is True
        assert r.levelno == logging.WARNING and r.levelname == 'WARNING' and r.exc_info is None
        assert f'[{type(exc).__name__}' in r.getMessage() and r.getMessage().startswith('scene memory failed for u1')


def test_wrapped_outage_counts_and_a_real_bug_keeps_its_traceback():
    try:
        try:
            raise TimeoutError()
        except TimeoutError as e:
            raise ValueError('wrapped') from e
    except ValueError:
        r = logging.LogRecord('t', logging.ERROR, __file__, 1, 'x %d%%', (5,), sys.exc_info())
    lq.QuietTransient().filter(r)
    assert r.levelno == logging.WARNING and r.getMessage().startswith('x 5%')
    bug = _rec(KeyError('stage'))
    lq.QuietTransient().filter(bug)
    assert bug.levelno == logging.ERROR and bug.exc_info and bug.exc_info[0] is KeyError
    assert lq.transient(RuntimeError('boom')) is None


def test_plain_outage_lines_are_warnings_too():
    def line(name, msg, args):
        r = logging.LogRecord(name, logging.ERROR, __file__, 1, msg, args, None)
        lq.QuietTransient().filter(r)
        return r.levelname
    assert line('aiogram.dispatcher', 'Failed to fetch updates - %s: %s', ('TelegramServerError', 'Bad Gateway')) == 'WARNING'
    assert line('services.llm_provider_service', 'LLM SILENT purpose=%s errors=[%s]',
                ('scene_summary', 'NanoGPT: APITimeoutError: Request timed out.')) == 'WARNING'
    assert line('services.llm_provider_service', 'LLM SILENT purpose=%s errors=[%s]',
                ('chat', 'NanoGPT: KeyError: choices')) == 'ERROR'
    assert line('annabot', 'payment %s lost', ('x',)) == 'ERROR'


def test_quiet_filter_is_installed_once_on_the_root_handlers():
    lg = logging.getLogger('anb.test53')
    h = logging.StreamHandler()
    lg.addHandler(h)
    try:
        lq.install(lg)
        lq.install(lg)
        assert sum(isinstance(f, lq.QuietTransient) for f in h.filters) == 1
    finally:
        lg.removeHandler(h)
    assert 'from services import log_quiet as _log_quiet' in MAIN and '_log_quiet.install()' in MAIN


def test_support_bot_polling_retries_and_bot_name_is_cached():
    assert 'SUPPORT_POLL_RETRY_S = 5' in MAIN and 'support bot polling crashed — retry in %ss' in MAIN
    assert 'async def _my_bot_username()' in MAIN
    body = MAIN.split('async def _my_bot_username()', 1)[1]
    helper, rest = body.split('\nasync def ', 1)[0], MAIN.replace(body.split('\nasync def ', 1)[0], '')
    assert 'get_me()' in helper
    assert not re.search(r'await bot\.get_me\(\)\)?\.username', rest), 'every invite link uses the cached name'
    assert 'utcnow()' not in MAIN


# ───────── (B) the registry ─────────

def test_twenty_story_worlds_and_who_stays_out():
    assert len(sw.IDS) == 22 and len(set(sw.IDS)) == 22 and sw.IDS[2:] == sw.MORE_IDS   # V3.116.79: +🎩 🛶
    for wid in ('goblins', 'life', 'custom', '', None):
        assert sw.get(wid) is None
    assert set(mw._STORY_IDS) == set(sw.IDS)
    lst = re.search(r"const STORY_W = \[([^\]]+)\];", HTML).group(1)
    assert tuple(x.strip().strip("'") for x in lst.split(',')) == sw.IDS


@pytest.mark.parametrize('wid', sw.MORE_IDS)
def test_world_story_content_is_complete_and_clean(wid):
    sp = sw.get(wid)
    d = json.loads((sw.DATA_DIR / f'{wid}.json').read_text(encoding='utf-8'))
    assert sp and d['world_id'] == wid and sp.name[0]
    places = set((mw.PLACE_WORLDS.get(wid) or ({}, ''))[0])
    assert sp.default_place in places
    th = [c[0] for c in sp.chapters()]
    assert th == [0, 15, 35, 60, 90, 125], 'six chapters'
    assert sorted(sp.nodes) == [1, 2, 3, 4, 5, 6] and sp.nodes[6].get('final')
    assert not any(sp.nodes[n].get('final') for n in range(1, 6))
    for ch, node in sp.nodes.items():
        opts = node['opts']
        assert [o[4] for o in opts] == ['rom', 'reb', 'sec', 'pas'], (wid, ch)
        assert [o[7] for o in opts] == [False, False, False, True], 'only the passion way is 18+'
        assert len({o[0] for o in opts}) == 4
        for o in opts:
            assert len(o) == 10 and o[3] in places, (wid, o)
            assert o[1][:1] in '💞🗡🤫🔥' and o[2][:1] == o[1][:1]
            assert not _PRONOUN.match(o[8]), ('the memory reads «как мы …»', wid, o[8])
            assert o[9].startswith('we '), (wid, o[9])
            text = ' '.join(map(str, o[1:3] + o[8:10]))
            assert not _GORE.search(text) and not _BANNED.search(text), (wid, text)
        q = node['q'][0] + ' ' + node['q'][1]
        assert not _GORE.search(q) and not _BANNED.search(q), (wid, q)
    assert set(sp.endings) == set(wp.BRANCHES)
    for k, e in sp.endings.items():
        assert e[5] == f"{d['prefix']}_end_{k}.jpg"
        assert Path('webapp/art/' + e[5]).stat().st_size > 50_000, e[5]
        assert '{her}' in e[8] and '{r1}' in e[8] and '{r2}' in e[8] and '{r1}' in e[9] and '{r2}' in e[9]
        text = ' '.join(e[3:5] + e[6:10])
        assert not _GORE.search(text) and not _BANNED.search(text), (wid, k)
    assert set(sp.threats) == places == set(sp.heat) == set(sp.npc_where)
    for t in sp.threats.values():
        assert len(t) == 7 and t[4].startswith('🤫') and t[5].startswith('🪙') and t[0] in sp.gen
        assert sp.sex.get(t[0]) in ('m', 'f', 'p') and t[0] in sp.low
        assert not _BANNED.search(' '.join(t)), (wid, t)
    assert [c[0] for c in sp.crisis_opts] == ['hide', 'bribe', 'stay'] and sp.crisis_opts[1][1].startswith('🪙')
    assert len(sp.fallback_refs) == 2 and all(r[0].startswith('как ') for r in sp.fallback_refs)
    assert sp.emission is None, 'the ☢️ emission is the Zone only'


def test_npc_names_never_clash_with_the_heroines():
    names = set()
    for f in Path('data/characters').glob('*.json'):
        n = json.loads(f.read_text(encoding='utf-8')).get('name')
        if isinstance(n, str):
            names.add(n)
    assert {'Мирра', 'Жанна', 'Стася'} <= names
    allowed = {'Алиса', 'Юлия'}          # the worlds' own people from their settings
    for wid in sw.MORE_IDS:
        for who in sw.get(wid).sex:
            assert not (set(who.split()) & (names - allowed)), (wid, who)


def test_old_worlds_got_their_chapters():
    for wid in ('medieval', 'dark_fantasy', 'space', 'cyberpunk', 'pirates', 'japan', 'ottoman'):
        ch = mw.CHAPTERS[wid]
        assert len(ch) == 6 and all(len(c) == 4 and c[1] and c[2] for c in ch), wid
    assert mw.CHAPTERS['pirates'][0][1] == 'Новичок на борту'


def test_verbs_agree_with_who_caught_them():
    sp = sw.get('heatwave')
    assert sp.sex['Тётя Валя'] == 'f' and sp.sex['Патруль'] == 'p'
    assert sp.v('Тётя Валя', 'застал', 'застала', 'застали') == 'застала'
    assert sp.v('Патруль', 'застал', 'застала', 'застали') == 'застали'
    assert sp.v('Сосед Аркадий', 'застал', 'застала', 'застали') == 'застал'
    cfg = {}
    wp.on_risk(cfg, 'stay', 'hw_flat', sp=sp)
    who = sp.threats['hw_flat'][0]
    verb = sp.v(who, 'застал', 'застала', 'застали')
    assert cfg['plot']['refs'][-1][0] == f'как {sp.who_low(who)} чуть не {verb} нас'


def test_stalker_memories_read_as_we():
    sk = sw.get('stalker')
    for node in sk.nodes.values():
        for o in node['opts']:
            assert not _PRONOUN.match(o[8]), o[8]
    o = {x[0]: x for x in sk.nodes[3]['opts']}
    assert o['give'][8] == 'Грелись «Жаром» всю дорогу до бункера'


# ───────── (B) the story plays in every world ─────────

def _tg():
    return 6_800_000_000 + random.randrange(10 ** 6)


def _start(wid):
    tg = _tg()
    assert mw.set_world(tg, [CID], wid)
    return tg


def _n(tg, n):
    with SessionLocal() as s:
        r = s.query(UserWorld).filter_by(telegram_id=str(tg), character_id=CID).one()
        r.msg_count = n
        s.commit()


def _open(tg, sp, ch):
    th = [c[0] for c in sp.chapters()]
    _n(tg, (th[ch] - 3) if ch < len(th) else wp.FINAL_AT)
    st = wp.turn(tg, CID, mw.get_world(tg, CID))
    assert st.get('fork'), (sp.world_id, ch)
    return wp.view(tg, CID, adult=True)['card']


@pytest.mark.parametrize('wid', sw.MORE_IDS)
def test_crossroads_final_and_album_in_every_world(wid):
    from services.user_service import ensure_user
    sp = sw.get(wid)
    tg = _start(wid)
    ensure_user(tg)
    card = _open(tg, sp, 1)
    assert card['question'] == sp.nodes[1]['q'][0] and len(card['options']) == 4
    oid = sp.nodes[1]['opts'][2][0]
    res = wp.choose(tg, CID, card['id'], oid, adult=True)
    assert res['ok'] and res['jump'] == 2, (wid, res)
    w = mw.get_world(tg, CID)
    assert w['location_key'] == sp.nodes[1]['opts'][2][3] and w['msg_count'] == 15
    card = _open(tg, sp, 6)
    assert card['kind'] == 'final'
    res = wp.choose(tg, CID, card['id'], sp.nodes[6]['opts'][0][0], adult=True)
    e = sp.endings[res['ending']]
    assert res['fin']['art'] == '/webapp/art/' + e[5] and res['fin']['title'] == e[3]
    assert res['album']['open'] == 1
    with SessionLocal() as s:
        rows = s.query(WorldEnding).filter_by(telegram_id=str(tg)).all()
    assert [r.world_id for r in rows] == [wid]
    assert wp.album(tg, 'ru', 'stalker')['open'] == 0
    v = wp.view(tg, CID)
    assert v['world'] == wid and v['wname'] == sp.name[0]
    cfg = wp.replay_config(tg, CID, True)
    assert cfg['_world'] == wid


@pytest.mark.parametrize('wid', ('arctic', 'medieval', 'wrong_number', 'virus', 'island'))
def test_crisis_card_names_the_world_people(wid):
    sp = sw.get(wid)
    tg = _start(wid)
    _n(tg, 16)
    place = sorted(sp.threats)[0]
    mw.set_location(tg, [CID], place)
    with SessionLocal() as s:
        r = s.query(UserWorld).filter_by(telegram_id=str(tg), character_id=CID).one()
        cfg = json.loads(r.custom_config_json or '{}')
        cfg['risk'] = dict(wr.state_of({}), v=100, pending={'id': 'cr01', 'kind': 'crisis', 'ch': 2, 'k': place,
                                                             'turns': 0})
        r.custom_config_json = json.dumps(cfg, ensure_ascii=False)
        s.commit()
    v = wr.view(tg, CID)
    t = sp.threats[place]
    assert v['lock'] and v['card']['question'] == t[6]
    assert [o['label'] for o in v['card']['options']] == [c[1] for c in sp.crisis_opts]
    res = wr.choose(tg, CID, 'cr01', 'hide')
    verb = sp.v(t[0], 'застал', 'застала', 'застали')
    assert res['ok'] and f'едва не {verb} вас' in res['sys'][-1], res['sys']
    block = mw.prompt_block(dict(mw.get_world(tg, CID), risk_state=dict(wr.state_of({}), v=50, k=place)))
    assert 'RISK OF BEING CAUGHT: 50%' in block


def test_risk_heat_follows_each_world_place():
    for wid in sw.MORE_IDS:
        sp = sw.get(wid)
        hot = max(sp.heat, key=sp.heat.get)
        st = wr.step(wr.state_of({}), 'поцелуй меня', hot, 2, random.Random(1), sp=sp)
        assert st['v'] > wr.START, wid

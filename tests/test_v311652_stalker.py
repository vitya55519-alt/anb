"""V3.116.52 (owner: «Главное проработай хорошо мир сталкера»): «Сталкер: Зона» runs the story engine of «Новый Свет» —
six crossroads, the finale, four endings with art and its own album, a new run, the risk thread with the Zone's people
and the ☢️ emission that drives them into a shelter."""
from __future__ import annotations

import random
import re
from pathlib import Path

from models.app_models import UserWorld, WorldEnding
from services import extra_worlds as xw
from services import my_world as mw
from services import story_worlds as sw
from services import world_places
from services import world_plot as wp
from services import world_risk as wr
from services import world_story as ws
from services.db import SessionLocal

HTML = Path('webapp/index.html').read_text(encoding='utf-8')
MAIN = Path('main.py').read_text(encoding='utf-8')
CHAT = Path('services/chat_service.py').read_text(encoding='utf-8')
WID = 'stalker'
CID = 'zhanna_01'
SP = sw.get(WID)
_GORE = re.compile(r'(?i)кров|труп|ранен|смерт|убий|облучен|язв|blood|corpse|wound|kill|gore|dead body|burn')


def _tg():
    return 6_700_000_000 + random.randrange(10 ** 6)


def _start(tg=None, wid=WID):
    tg = tg or _tg()
    assert mw.set_world(tg, [CID], wid)
    return tg


def _n(tg, n):
    with SessionLocal() as s:
        r = s.query(UserWorld).filter_by(telegram_id=str(tg), character_id=CID).one()
        r.msg_count = n
        s.commit()


def _w(tg):
    return mw.get_world(tg, CID)


def _open(tg, ch):
    th = [c[0] for c in SP.chapters()]
    _n(tg, (th[ch] - 3) if ch < len(th) else wp.FINAL_AT)
    st = wp.turn(tg, CID, _w(tg))
    assert st.get('fork')
    return wp.view(tg, CID, adult=True)['card']


def _user(tg):
    from services.user_service import ensure_user
    ensure_user(tg)


class _Rnd:
    def __init__(self, r=0.0):
        self.r = r

    def random(self):
        return self.r

    def randint(self, a, b):
        return 0


# ───────── content ─────────

def test_registry_has_both_story_worlds_and_nw_keeps_its_tables():
    assert sw.IDS[:2] == ('new_world_colonies', 'stalker')   # V3.116.53: + 18 preset worlds after them
    assert sw.applies({'world_id': 'stalker'}) and wp.applies({'world_id': 'stalker'}) and wr.applies({'world_id': 'stalker'})
    assert not sw.applies({'world_id': 'goblins'}) and sw.get('life') is None and sw.get('custom') is None
    nw = sw.nw()
    assert nw.nodes is wp.NODES and nw.endings is wp.ENDINGS and nw.threats is wr.THREATS and nw.emission is None
    assert wp.WORLD_ID == 'new_world_colonies' == wr.WORLD_ID
    assert set(mw._STORY_IDS) == set(sw.IDS)


def test_six_zone_crossroads_every_branch_and_places_of_the_zone():
    places = set(world_places.PLACES[WID])
    assert {'sk_depot', 'sk_heart'} <= places and len(places) == 10
    assert sorted(SP.nodes) == [1, 2, 3, 4, 5, 6] and SP.nodes[6].get('final')
    for ch, node in SP.nodes.items():
        opts = node['opts']
        assert {o[4] for o in opts} == set(wp.BRANCHES), ch
        assert not opts[0][7], 'the first (auto) way is never 18+'
        assert sum(1 for o in opts if o[7]) == 1, 'one 18+ way per crossroads'
        for o in opts:
            assert len(o) == 10 and o[3] in places, o
            assert not _GORE.search(o[1] + o[2] + o[8] + o[9]), o
        assert not _GORE.search(node['q'][0] + node['q'][1])
    assert [c[1] for c in SP.chapters()] == ['Кордон', 'Сотка', 'Артефакт', 'Выброс', 'Мёртвый город', 'Сердце Зоны']


def test_four_endings_with_their_art_and_non_graphic_epilogues():
    assert set(SP.endings) == set(wp.BRANCHES)
    for k, e in SP.endings.items():
        assert e[5] == f'sk_end_{k}.jpg' and Path('webapp/art/' + e[5]).stat().st_size > 50_000
        assert '{her}' in e[8] and '{r1}' in e[8] and '{r2}' in e[8] and '{r1}' in e[9]
        assert not _GORE.search(e[8] + e[9] + e[3] + e[4])


def test_the_zone_people_who_can_catch_them():
    assert set(SP.threats) == set(world_places.PLACES[WID]) == set(SP.heat) == set(SP.npc_where)
    names = {t[0] for t in SP.threats.values()}
    assert {'Сыч', 'Хмурый', 'Круглов', 'Кузьмич', 'Патруль', 'Дед Матвей', 'Ворон'} <= names
    assert all(n in SP.gen for n in names)
    assert SP.heat['sk_bar'] > SP.heat['sk_lake'] and SP.heat['sk_heart'] == 0
    assert [o[1] for o in SP.crisis_opts][1] == '🪙 Откупиться хабаром'
    plot = xw.WORLDS[WID]['plot']
    assert 'Kuzmich' in plot and 'Ворон' in plot and 'Дед Матвей' in plot


# ───────── the plot ─────────

def test_crossroads_leads_into_the_bar_chapter_and_its_wardrobe():
    tg = _start()
    _user(tg)
    card = _open(tg, 1)
    assert card['question'].startswith('На рассвете') and len(card['options']) == 4
    assert any('Бар «Сотка»' in o['hint'] for o in card['options'])
    res = wp.choose(tg, CID, card['id'], 'wire', adult=True)
    assert res['ok'] and res['jump'] == 2
    assert any('Глава II · «Сотка»' in x for x in res['sys'])
    assert any(x.startswith('👗 В гардеробе мира: «') for x in res['sys'])
    w = _w(tg)
    assert w['location_key'] == 'sk_bar' and w['msg_count'] == 15
    ev = [e for e in ws.events(tg, CID, w) if e.kind == 'choice']
    assert ev and 'колючкой' in ev[-1].text
    assert (w['risk'] or {}).get('v', wr.START) == wr.START + 10


def test_adult_way_only_in_the_explicit_mode():
    a = wp.options(2, False, 'ru', set(), 'sk_bar', sp=SP)
    b = wp.options(2, True, 'ru', set(), 'sk_bar', sp=SP)
    assert len(a) == 3 and len(b) == 4 and b[3]['adult']
    assert 'остаёмся: Бар «Сотка»' in b[0]['hint'] and '→ Депо' in b[2]['hint']


def test_finale_opens_the_zone_ending_in_its_own_album():
    tg = _start()
    _user(tg)
    card = _open(tg, 6)
    assert card['kind'] == 'final' and 'Кристалл' in card['question']
    res = wp.choose(tg, CID, card['id'], 'out', adult=True)
    assert res['ending'] == 'rom' and res['fin']['art'] == '/webapp/art/sk_end_rom.jpg'
    assert res['fin']['title'] == 'За Периметр вдвоём' and res['album']['open'] == 1
    with SessionLocal() as s:
        rows = s.query(WorldEnding).filter_by(telegram_id=str(tg)).all()
    assert [(r.world_id, r.ending) for r in rows] == [('stalker', 'rom')]
    assert wp.album(tg, 'ru', 'new_world_colonies')['open'] == 0
    assert wp.album(tg, 'ru', 'stalker')['open'] == 1
    v = wp.view(tg, CID)
    assert v['world'] == 'stalker' and v['wname'] == 'Сталкер: Зона'


def test_replay_starts_a_new_zone_run():
    tg = _start()
    cfg = wp.replay_config(tg, CID, True)
    assert cfg['_world'] == 'stalker' and 'deja' in cfg
    assert "wid = cfg.pop('_world', '') or world_plot.WORLD_ID" in MAIN
    assert 'my_world.needs_premium(wid, telegram_id)' in MAIN and 'my_world.intro_text(wid, lang)' in MAIN


def test_epilogue_remembers_the_emission_and_the_people():
    cfg = {}
    wp.on_risk(cfg, 'bribe', 'sk_bar', sp=SP)
    wp.on_risk(cfg, 'stay', 'sk_lab', sp=SP)
    wp.on_risk(cfg, 'cellar', 'sk_camp', sp=SP)
    st = cfg['plot']
    assert [r[0] for r in st['refs']] == ['как ты откупился от Сыча', 'как профессор Круглов чуть не застал нас',
                                          'как мы пережидали выброс в подвале брошенной избы']
    assert st['pts']['sec'] == 1 and st['pts']['pas'] == 2
    text = wp.epilogue(st, 'pas', 'Жанна', 'ru', sp=SP)
    assert text.startswith('Небо в круглом окошке') and 'Жанна' in text and '⟦как ты откупился от Сыча⟧' in text
    empty = wp.epilogue(wp.state_of({}), 'sec', '', 'en', sp=SP)
    assert 'by the fire at the Cordon' in empty


# ───────── risk + the emission ─────────

def test_thread_in_the_bar_is_hot_and_the_lake_is_quiet():
    a = wr.step(wr.state_of({}), 'поцелуй меня', 'sk_bar', 2, _Rnd(0.99), sp=SP)
    b = wr.step(wr.state_of({}), 'поцелуй меня', 'sk_lake', 2, _Rnd(0.99), sp=SP)
    assert a['v'] == wr.START + 18 and b['v'] == wr.START + 2


def test_emission_always_comes_in_its_chapter_once():
    st = wr.state_of({})
    wr.step(st, 'идём', 'sk_bar', 4, _Rnd(0.99), sp=SP)
    p = st['pending']
    assert p['kind'] == 'emission' and st['em_ch'] == 4
    assert [o['id'] for o in wr.options(p, SP)] == ['bunker', 'cellar', 'depot']
    st['pending'] = None
    wr.step(st, 'идём', 'sk_bar', 4, _Rnd(0.0), sp=SP)
    assert not st.get('pending'), 'one emission a chapter'


def test_emission_by_chance_only_under_the_open_sky_from_chapter_two():
    assert wr.step(wr.state_of({}), 'привет', 'sk_camp', 2, _Rnd(0.0), sp=SP)['pending']['kind'] == 'emission'
    assert not wr.step(wr.state_of({}), 'привет', 'sk_bar', 2, _Rnd(0.0), sp=SP).get('pending')
    assert not wr.step(wr.state_of({}), 'привет', 'sk_camp', 1, _Rnd(0.0), sp=SP).get('pending')
    assert not wr.step(wr.state_of({}), 'привет', 'sk_camp', 2, _Rnd(0.5), sp=SP).get('pending')
    nw = wr.step(wr.state_of({}), 'привет', 'tortuga_port', 4, _Rnd(0.0))
    assert not nw.get('pending'), '«Новый Свет» has no emission'


def _emission(tg):
    with SessionLocal() as s:
        r = s.query(UserWorld).filter_by(telegram_id=str(tg), character_id=CID).one()
        import json
        cfg = json.loads(r.custom_config_json or '{}')
        cfg['risk'] = dict(wr.state_of({}), v=50,
                           pending={'id': 'em01', 'kind': 'emission', 'ch': 4, 'k': 'sk_camp', 'turns': 0}, em_ch=4)
        r.custom_config_json = json.dumps(cfg, ensure_ascii=False)
        r.msg_count = 60
        s.commit()


def test_shelter_he_picks_moves_the_scene_and_goes_into_memory():
    tg = _start()
    _user(tg)
    _emission(tg)
    v = wr.view(tg, CID)
    assert v['card']['kind'] == 'emission' and v['card']['kick'] == '☢️ выброс' and not v['lock']
    assert v['card']['question'].startswith('☢️ Сирена!') and v['threat'] == 'Хмурый'
    res = wr.choose(tg, CID, 'em01', 'cellar')
    assert res['ok'] and res['v'] == 10 and res['shield'] == 2 and res['moved'] == 'sk_village'
    assert '📍 Брошенная деревня' in res['sys'] and any('подвале брошенной избы' in x for x in res['sys'])
    w = _w(tg)
    assert w['location_key'] == 'sk_village'
    assert any(e.kind == 'emission' for e in ws.events(tg, CID, w))
    assert (w['plot'] or {}).get('pts', {}).get('pas') == 1
    assert wr.choose(tg, CID, 'em01', 'cellar')['error'] == 'gone'


def test_ignored_emission_drags_him_to_the_bunker():
    tg = _start()
    _emission(tg)
    for _ in range(wr.AUTO_TURNS):
        st = wr.turn(tg, CID, _w(tg), 'что?')
    w = _w(tg)
    assert w['location_key'] == 'sk_lab' and not (w['risk'] or {}).get('pending')
    assert 'bunker' in st['note'] and any(e.kind == 'emission' for e in ws.events(tg, CID, w))


def test_fork_and_crisis_use_the_zone_people():
    tg = _start()
    _n(tg, 16)
    mw.set_location(tg, [CID], 'sk_bar')
    with SessionLocal() as s:
        import json
        r = s.query(UserWorld).filter_by(telegram_id=str(tg), character_id=CID).one()
        cfg = json.loads(r.custom_config_json or '{}')
        cfg['risk'] = dict(wr.state_of({}), v=100, pending={'id': 'cr01', 'kind': 'crisis', 'ch': 2, 'k': 'sk_bar',
                                                             'turns': 0})
        r.custom_config_json = json.dumps(cfg, ensure_ascii=False)
        s.commit()
    v = wr.view(tg, CID)
    assert v['lock'] and v['card']['question'] == 'Сыч заглянул в подсобку. Что делаешь?'
    assert [o['label'] for o in v['card']['options']] == ['🤫 Затаиться и замереть', '🪙 Откупиться хабаром',
                                                         '🔥 Рискнуть и остаться']
    assert v['where'] == 'Сыч · 🍺 Бар «Сотка»'
    res = wr.choose(tg, CID, 'cr01', 'hide')
    assert res['ok'] and 'Сыч едва не застал вас' in res['sys'][-1]
    assert any(p.name == 'Сыч' for p in ws.npcs(tg, CID, _w(tg)))


# ───────── the prompt + the client ─────────

def test_prompt_block_carries_risk_plot_and_the_emission():
    tg = _start()
    _emission(tg)
    w = _w(tg)
    w['risk_state'] = dict(w['risk'], k='sk_camp')
    block = mw.prompt_block(w)
    assert 'RISK OF BEING CAUGHT: 50%' in block and 'Khmury the guide' in block and 'THE EMISSION IS COMING' in block
    assert 'CURRENT PLACE' in block
    w['plot_state'] = {'fork': SP.nodes[4]['q'][1]}
    assert 'A CROSSROADS IS NEAR' in mw.prompt_block(w)
    w2 = _w(_start(wid='life'))   # V3.116.53: 18 more worlds have their story; 🏠 life keeps its own mechanics
    assert 'RISK OF BEING CAUGHT' not in mw.prompt_block(w2)
    assert "if _sw.applies(_world):" in CHAT


def test_client_story_worlds_and_the_emission_card():
    import re as _re   # V3.116.53: the client list is the server registry
    lst = _re.search(r"const STORY_W = \[([^\]]+)\];", HTML).group(1)
    assert tuple(x.strip().strip("'") for x in lst.split(',')) == sw.IDS
    assert HTML.count('STORY_W.includes(') == 4 and "WORLD.id === 'new_world_colonies' && CHAT" not in HTML
    assert "card.kind === 'emission' ? ' emis' : ''" in HTML and '.rkcard.emis {' in HTML
    assert "const right = picked || card.kind === 'emission' ? ''" in HTML, 'a shelter has no price tag'
    assert 'if (j.moved) refreshWorldBar(cid);' in HTML
    assert "PLOT.wname + PLT.runFrom" in HTML and "runFrom: ' · с главы I'" in HTML
    assert ws.KINDS['emission'][0] == '☢️' and ws.KINDS['emission'][3]

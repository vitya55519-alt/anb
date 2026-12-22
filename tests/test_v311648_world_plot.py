"""V3.116.48 (owner ТЗ, release ③): the plot of «Новый Свет» — a crossroads at the end of every chapter that leads
into the next one (the place moves, the chapter starts at once), an ignored card takes the first way by itself,
the finale at chapter VI, four endings with art, the album across runs (+25 🍑 once per ending) and a new run with
an optional «Дежавю»; close calls and bribes of «👁 Риск» lean the ending."""
import random
import re
from pathlib import Path

from models.app_models import UserWorld, WorldEnding
from services import my_world as mw
from services import new_world as nw
from services import world_plot as wp
from services import world_risk as wr
from services import world_story as ws
from services.db import SessionLocal

HTML = Path('webapp/index.html').read_text(encoding='utf-8')
MAIN = Path('main.py').read_text(encoding='utf-8')
CHAT = Path('services/chat_service.py').read_text(encoding='utf-8')
WID = 'new_world_colonies'
CID = 'zhanna_01'


def _tg():
    return 6_600_000_000 + random.randrange(10 ** 6)


def _start(tg=None):
    tg = tg or _tg()
    assert mw.set_world(tg, [CID], WID)
    return tg


def _n(tg, n):
    with SessionLocal() as s:
        r = s.query(UserWorld).filter_by(telegram_id=str(tg), character_id=CID).one()
        r.msg_count = n
        s.commit()


def _bump(tg):
    with SessionLocal() as s:
        r = s.query(UserWorld).filter_by(telegram_id=str(tg), character_id=CID).one()
        r.msg_count = int(r.msg_count or 0) + 1
        s.commit()


def _w(tg):
    return mw.get_world(tg, CID)


def _open(tg, ch):
    """Bring the run to the crossroads of chapter ``ch`` and open it."""
    th = [c[0] for c in nw.CHAPTERS]
    _n(tg, (th[ch] - 3) if ch < len(th) else wp.FINAL_AT)
    st = wp.turn(tg, CID, _w(tg))
    assert st.get('fork')
    return wp.view(tg, CID, adult=True)['card']


def _user(tg):
    from services.user_service import ensure_user
    ensure_user(tg)


# ───────── content ─────────

def test_six_nodes_lead_into_the_next_chapter_and_every_branch_is_reachable():
    assert sorted(wp.NODES) == [1, 2, 3, 4, 5, 6] and wp.NODES[6].get('final')
    places = set(nw.LOCATIONS)
    for ch, node in wp.NODES.items():
        opts = node['opts']
        assert {o[4] for o in opts} == set(wp.BRANCHES), ch
        assert not opts[0][7], 'the first (auto) way is never 18+'
        for o in opts:
            assert len(o) == 10 and (o[3] == '' or o[3] in places)
            assert o[8][0].isupper() and o[9].startswith('we ')
    assert set(wp.ENDINGS) == set(wp.BRANCHES)
    for k, e in wp.ENDINGS.items():
        assert Path('webapp/art/' + e[5]).is_file()
        assert '⟦{r1}⟧' in e[8] and '⟦{r2}⟧' in e[8] and '⟦{r1}⟧' in e[9]


def test_18_plus_ways_only_in_the_explicit_mode():
    for ch in range(1, 6):
        assert len(wp.options(ch, adult=False)) == 3
        full = wp.options(ch, adult=True)
        assert len(full) == 4 and full[-1]['adult']
    assert all(not o['adult'] for o in wp.options(6, adult=False))


def test_option_hint_shows_where_it_leads_risk_and_a_new_outfit():
    o = {x['id']: x for x in wp.options(3, adult=True, here='tortuga_port')}
    assert o['smugglers']['hint'].startswith('→ ') and 'риск ↓' in o['smugglers']['hint'] and '👗' in o['smugglers']['hint']
    assert '👗' not in wp.options(3, adult=True, owned={'nw_nl', 'nw_fr'}, here='tortuga_port')[0]['hint']
    assert wp.options(2, lang='en')[0]['label'].startswith('🏴‍☠️ Under')


# ───────── the crossroads ─────────

def test_crossroads_opens_three_messages_before_the_next_chapter_and_stays_open():
    tg = _start()
    _n(tg, nw.CHAPTERS[1][0] - 5)
    assert not wp.turn(tg, CID, _w(tg)).get('fork')
    _bump(tg)
    st = wp.turn(tg, CID, _w(tg))
    assert st['fork'].startswith('The ship sails') and not st['final']
    card = wp.view(tg, CID, adult=False)['card']
    assert card['kind'] == 'fork' and card['kick'] == 'Глава 1 · выбор' and len(card['options']) == 3
    line = wp.prompt_line(_w(tg), st)
    assert 'A CROSSROADS IS NEAR' in line and 'never decides for him' in line


def test_pick_moves_the_place_starts_the_next_chapter_and_lands_in_memory():
    tg = _start()
    card = _open(tg, 3)
    res = wp.choose(tg, CID, card['id'], 'smugglers', adult=False)
    assert res['ok'] and res['jump'] == 4 and res['say'] == '🇳🇱 К контрабандистам Кюрасао'
    assert res['sys'][0] == '📜 Глава IV · «' + nw.CHAPTERS[3][1] + '»'
    assert any(t.startswith('👗 Открыт наряд') for t in res['sys']) and res['unlocked'] == ['nw_nl']
    assert res['sys'][-1] == '📖 В памяти: «Ушли от фрегата к контрабандистам Кюрасао»'
    w = _w(tg)
    assert w['location_key'] == 'curacao_harbor' and w['msg_count'] == nw.CHAPTERS[3][0]
    assert w['plot']['picks'] == {'3': 'smugglers'} and w['plot']['pts']['sec'] == 2
    assert w['risk']['v'] == 5   # 10 at the start − 5
    evs = ws.events(tg, CID, w)
    assert any(e.kind == 'choice' and 'контрабандистам' in e.text for e in evs)
    note = wp.turn(tg, CID, w)
    assert 'he chose: we escaped the frigate' in note['note'] and 'a new chapter begins' in note['note']
    assert 'JUST HAPPENED in the plot' in wp.prompt_line(w, note)
    assert not wp.turn(tg, CID, w).get('note'), 'lived once'


def test_double_tap_and_18_plus_without_the_mode_are_refused():
    tg = _start()
    card = _open(tg, 1)
    assert wp.choose(tg, CID, card['id'], 'cabin', adult=False) == {'ok': False, 'error': 'bad_option'}
    assert wp.choose(tg, CID, card['id'], 'nope', adult=True)['error'] == 'bad_option'
    assert wp.choose(tg, CID, card['id'], 'back')['ok']
    assert wp.choose(tg, CID, card['id'], 'back') == {'ok': False, 'error': 'gone'}
    assert _w(tg)['plot']['pts']['rom'] == 2


def test_an_ignored_card_takes_the_first_way_by_itself():
    tg = _start()
    _open(tg, 2)
    loc = _w(tg)['location_key']
    for _ in range(wp.AUTO_TURNS - 1):
        assert wp.turn(tg, CID, _w(tg)).get('fork')
    st = wp.turn(tg, CID, _w(tg))
    assert st['auto'] == 2 and st['note'].startswith('the story took its own course')
    w = _w(tg)
    assert w['plot']['picks'] == {'2': 'flag*'} and w['plot']['pts']['reb'] == 1 and not w['plot']['pending']
    assert w['location_key'] == loc, 'no place move on its own'
    assert not wp.turn(tg, CID, w).get('fork'), 'the same crossroads never comes back'


def test_risk_exits_lean_the_ending_and_go_into_the_epilogue():
    cfg = {}
    wp.on_risk(cfg, 'bribe', 'tortuga_port')
    wp.on_risk(cfg, 'stay', 'governor_hacienda')
    wp.on_risk(cfg, 'stay', 'governor_hacienda')
    st = cfg['plot']
    assert st['pts']['sec'] == 1 and st['pts']['pas'] == 2
    assert [r[0] for r in st['refs']] == ['как ты откупился от квартирмейстера', 'как офицер стражи чуть не застал нас']
    assert st['refs'][0][1] == 'how you paid off the quartermaster'
    src = Path('services/world_risk.py').read_text(encoding='utf-8')
    assert '_wp.on_risk(cfg, opt' in src


def test_pick_ending_argmax_then_final_branch_then_order():
    st = wp.state_of({})
    st['pts'].update(rom=4, pas=4)
    assert wp.pick_ending(st, 'pas') == 'pas' and wp.pick_ending(st, 'reb') == 'rom'
    st['pts'].update(sec=4)
    assert wp.pick_ending(st, '') == 'rom'
    st['pts'].update(rom=0)
    assert wp.pick_ending(st, '') == 'sec'


def test_epilogue_marks_the_first_way_and_the_boldest_close_call():
    st = wp.state_of({})
    st['refs'] = [['как мы сбежали через чёрный ход таверны', 'how we slipped out'],
                  ['как ты откупился от боцмана', 'how you paid off the bosun'],
                  ['как мы нашли лагуну по старой карте', 'how we found the lagoon']]
    t = wp.epilogue(st, 'sec', 'Жанна')
    assert t.startswith('В костре догорает') and 'Жанна' in t
    assert '⟦как мы сбежали через чёрный ход таверны⟧' in t and '⟦как ты откупился от боцмана⟧' in t
    t2 = wp.epilogue(wp.state_of({}), 'rom', '')
    assert '⟦как всё началось в таверне Гаваны⟧' in t2 and t2.startswith('Она стоит')


# ───────── the finale, the album, the reward ─────────

def test_finale_ending_album_and_reward_once():
    tg = _start()
    _user(tg)
    from services.payments import get_photo_credits
    b0 = get_photo_credits(tg)
    card = _open(tg, 1)
    wp.choose(tg, CID, card['id'], 'servants')
    card = _open(tg, 6)
    assert card['kind'] == 'final' and card['kick'] == 'Глава 6 · финал'
    assert 'THE FINALE IS NEAR' in wp.prompt_line(_w(tg), {'fork': 'x', 'final': True})
    res = wp.choose(tg, CID, card['id'], 'burn')
    assert res['ending'] == 'sec' and res['sys'][-1] == '🏆 Концовка · Тайна · +' + str(wp.REWARD) + ' 🍑'
    fin = res['fin']
    assert fin['title'] == 'Карта, которой нет' and fin['art'] == '/webapp/art/nw_end_sec.jpg'
    assert fin['open'] == 1 and fin['total'] == 4 and fin['reward'] == wp.REWARD
    assert '⟦как мы ушли на корабль переодетыми в слуг⟧' in fin['epilogue']
    assert 'сожгли карту' not in fin['epilogue'].lower(), 'the finale is not a «помнишь»'
    assert get_photo_credits(tg) - b0 == wp.REWARD
    alb = res['album']
    assert [i['open'] for i in alb['items']] == [False, False, False, True]
    assert alb['items'][0]['title'] == 'Романтика · ???' and alb['items'][0]['hint'] and not alb['items'][0]['art']
    assert any(e.kind == 'ending' for e in ws.events(tg, CID, _w(tg)))
    assert 'EPILOGUE' in wp.prompt_line(_w(tg), wp.turn(tg, CID, _w(tg)))
    assert not wp.turn(tg, CID, _w(tg)).get('fork'), 'no more crossroads'
    assert wp.seen(tg, CID) and wp.view(tg, CID)['fin'] is None
    # run II reaches the same ending: the album keeps one row, no second reward
    cfg = wp.replay_config(tg, CID, deja=True)
    roles = cfg.pop('_roles')
    assert mw.set_world(tg, [CID], WID, roles=roles, config=cfg)
    card = _open(tg, 6)
    res2 = wp.choose(tg, CID, card['id'], 'burn')
    assert res2['ending'] == 'sec' and res2['fin']['reward'] == 0 and '🍑' not in res2['sys'][-1]
    assert get_photo_credits(tg) - b0 == wp.REWARD
    with SessionLocal() as s:
        assert s.query(WorldEnding).filter_by(telegram_id=str(tg)).count() == 1


def test_ignored_finale_closes_by_itself():
    tg = _start()
    _open(tg, 6)
    for _ in range(wp.AUTO_TURNS - 1):
        wp.turn(tg, CID, _w(tg))
    st = wp.turn(tg, CID, _w(tg))
    assert st['ending'] == 'rom' and 'reached its ending' in st['note']
    assert wp.view(tg, CID)['fin']['key'] == 'rom'


def test_replay_keeps_outfits_and_dejavu_and_starts_from_chapter_one():
    tg = _start()
    card = _open(tg, 3)
    wp.choose(tg, CID, card['id'], 'ball')
    card = _open(tg, 6)
    wp.choose(tg, CID, card['id'], 'stay')
    run1 = _w(tg)['run']
    cfg = wp.replay_config(tg, CID, deja=True)
    assert 'nw_fr' in cfg['unlocked_outfits'] and cfg['deja'] == {'ending': 'rom', 'run': run1}
    assert 'deja' not in wp.replay_config(tg, CID, deja=False)
    cfg.pop('_roles')
    assert mw.set_world(tg, [CID], WID, config=cfg)
    w = _w(tg)
    assert w['run'] == run1 + 1 and w['msg_count'] == 0 and not w['plot'] and w['deja']['ending'] == 'rom'
    assert 'nw_fr' in (w.get('unlocked_outfits') or [])
    assert 'DÉJÀ VU' in wp.prompt_line(w, None) and 'never a retelling' in wp.prompt_line(w, None)
    assert wp.album(tg)['open'] == 1
    assert wp.replay_config(_tg(), CID, deja=True) is None


def test_other_worlds_have_no_plot():
    tg = _tg()
    assert mw.set_world(tg, [CID], 'life')   # V3.116.53: medieval has its story now
    w = _w(tg)
    assert wp.turn(tg, CID, w) is None and wp.view(tg, CID) is None and wp.prompt_line(w, {'fork': 'x'}) == ''


# ───────── wiring ─────────

def test_routes_chat_and_prompt_are_wired():
    assert "add_get('/webapp/api/world/plot', _webapp_api_world_plot)" in MAIN
    assert "add_post('/webapp/api/world/plot', _webapp_api_world_plot)" in MAIN
    assert "add_post('/webapp/api/world/replay', _webapp_api_world_replay)" in MAIN
    assert 'adult=adult' in MAIN and 'world_story.chapter_turn(telegram_id, character_id, hist' in MAIN
    assert "_world['plot_state'] = _wpl.turn(user_id, character_id, _world)" in CHAT
    assert CHAT.index("_wr.turn(user_id") < CHAT.index('_wpl.turn(user_id') < CHAT.index('my_world.prompt_block(_world)')
    src = Path('services/my_world.py').read_text(encoding='utf-8')
    assert "_wpl.prompt_line(world, world.get('plot_state'))" in src
    assert ws.KINDS['ending'][0] == '🏆' and ws.KINDS['ending'][3]


def test_client_dock_finale_album_and_run():
    assert 'id="plotDock"' in HTML and 'id="plotFin"' in HTML and 'id="runSheet"' in HTML
    assert HTML.index('id="riskDock"') < HTML.index('id="plotDock"')
    assert 'plotApply(w);' in HTML and 'plotApply(null);' in HTML and HTML.count('plotAfterReply(chatId);') == 2
    assert "action: 'pick'" in HTML and "action: 'seen'" in HTML and '/webapp/api/world/replay' in HTML
    assert "['end', PLT.tab]" in HTML and '🏆 Концовки' in HTML
    assert 'Повторное открытие той же концовки не даёт персики второй раз' in HTML
    assert 'Начнётся заново' in HTML and 'Останется навсегда' in HTML and 'Дежавю' in HTML
    assert "replace(/⟦([^⟧]+)⟧/g, '<mark>$1</mark>')" in HTML
    assert 'class="a18">18+' in HTML
    # the plot never locks the input
    blk = HTML[HTML.index('// ── V3.116.48'):HTML.index('// ── V3.116.44: 💍')]
    assert 'riskLock' not in blk and 'rklock' not in blk
    for c in re.findall(r'#[0-9a-fA-F]{6}\b', blk):
        assert c.lower() not in ('#ff00ff', '#e91e63', '#9c27b0'), c

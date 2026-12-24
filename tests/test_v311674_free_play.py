"""V3.116.74 (owner: «Когда человек выбрал мир и нажал на него, ему выходит окно сюжет или свободная игра, каждый наряд
открывается 10-15 сообщений»).

- a tap on a story world asks «📖 Сюжет / 🕊 Свободная игра»; for the running world it switches without a reset;
- free play: the story stands still (no chapters, crossroads, risk, finale) and a closed look opens every 12 messages;
- fixed on the way: a bought «Новый Свет» look survived neither an exit, nor did a bought chapter look stay open."""
import asyncio
import json
import random
import re
from pathlib import Path

import main
from services import body_fx
from services import my_world as mw
from services import my_world_wear
from services import new_world as nw
from services import world_plot, world_risk, world_story
from services import world_wear_shop as ws
from services.user_service import ensure_user

HTML = Path('webapp/index.html').read_text(encoding='utf-8')
NO_CLOSED = {'medieval', 'dark_fantasy', 'space', 'cyberpunk', 'pirates', 'japan', 'ottoman'}


def _fn(name: str) -> str:
    i = HTML.index('function ' + name + '(')
    return HTML[i:HTML.index('\n}\n', i)]


def _tg():
    tg = 6_740_000_000 + random.randrange(10 ** 6)
    ensure_user(tg, 'Витя')
    return tg


def _start(tg, wid, mode='story'):
    assert mw.set_world(tg, ['milana'], wid, mode=mode)
    return mw.get_world(tg, 'milana')


def _say(tg, n):
    for _ in range(n):
        mw.bump_and_due(tg, 'milana')
    return mw.get_world(tg, 'milana')


def _rows(tg, lang='ru'):
    return my_world_wear.wardrobe_items(mw.get_world(tg, 'milana'), lang)


def _locked(tg):
    return [r['id'] for r in _rows(tg) if r.get('locked')]


def test_story_is_the_default_and_nothing_changed_for_it():
    tg = _tg()
    w = _start(tg, 'zombie')
    assert w['mode'] == 'story' and mw.chapter_info(w)['n'] == 1 and mw.chapter_line(w)
    assert all('left' not in r for r in _rows(tg))
    w = _say(tg, 15)
    assert w['msg_count'] == 15 and w['free_msgs'] == 0 and w['free_open'] == []


def test_free_play_stands_still_and_opens_a_look_every_twelve_messages():
    tg = _tg()
    w = _start(tg, 'zombie', 'free')
    assert w['mode'] == 'free' and mw.chapter_info(w) is None and mw.chapter_line(w) == ''
    closed = _locked(tg)
    assert [r['left'] for r in _rows(tg) if r.get('locked')][:3] == [12, 24, 36]
    assert all('unlock' not in r for r in _rows(tg))
    w = _say(tg, mw.FREE_OUTFIT_STEP - 1)
    assert w['free_open'] == [] and mw.take_new_outfits(tg, 'milana') == []
    w = _say(tg, 1)
    assert w['msg_count'] == 0 and w['free_msgs'] == 12 and w['free_open'] == closed[:1]
    names = mw.take_new_outfits(tg, 'milana')
    assert len(names) == 1 and mw.take_new_outfits(tg, 'milana') == []   # told once
    w = _say(tg, 13)
    assert w['free_open'] == closed[:2] and _locked(tg) == closed[2:]
    assert [r['left'] for r in _rows(tg) if r.get('locked')][:2] == [11, 23]


def test_free_play_prompt_has_no_story_risk_or_finale():
    tg = _tg()
    w = _start(tg, 'zombie', 'free')
    pb, tb = mw.prompt_block(w), mw.top_block(w)
    assert mw.FREE_PLAY_RULE in pb and 'CURRENT CHAPTER' not in pb and 'goes in chapters' not in pb
    assert 'survival romance' in pb and 'Drama comes' in pb   # the premise stays
    assert 'СВОБОДНАЯ ИГРА' in tb
    assert world_risk.view(tg, 'milana') is None and world_plot.view(tg, 'milana') is None
    assert not [e for e in world_story.events(tg, 'milana', w) if e.kind == 'chapter' and 'Глава' in e.text]
    for wid in mw._STORY_IDS:
        cut = mw._FREE_PLOT_CUT.sub('', mw.WORLDS[wid].get('plot') or '')
        assert 'goes in chapters' not in cut and not re.search(r'\n\d\) ', cut), wid


def test_switching_the_mode_keeps_the_progress():
    tg = _tg()
    _start(tg, 'zombie')
    _say(tg, 17)
    assert mw.set_mode(tg, ['milana'], 'free')
    w = _say(tg, 12)
    assert w['msg_count'] == 17 and w['free_msgs'] == 12 and len(w['free_open']) == 1
    assert mw.set_mode(tg, ['milana'], 'story')
    w = mw.get_world(tg, 'milana')
    assert w['mode'] == 'story' and mw.chapter_info(w)['n'] == 2 and w['free_open'] and w['free_open'][0] not in _locked(tg)
    assert not mw.set_mode(tg, ['milana'], 'party')
    # the counter of this world survives the exit and another world
    _start(tg, 'default')
    _start(tg, 'arctic')
    w = _start(tg, 'zombie', 'free')
    assert w['free_msgs'] == 12 and len(w['free_open']) == 1 and w['msg_count'] == 0


def test_buying_an_opened_look_opens_nothing_extra():
    tg = _tg()
    _start(tg, 'zombie', 'free')
    w = _say(tg, 12)
    before = _locked(tg)
    ws.buy(tg, 'milana', 'zombie', w['free_open'][0], 0, free=True)
    assert _locked(tg) == before


def test_new_world_looks_open_free_and_a_bought_one_is_not_lost():
    tg = _tg()
    _start(tg, nw.WORLD_ID, 'free')
    mw.unlock_outfit(tg, ['milana'], 'nw4')
    w = _say(tg, 12)
    assert {'nw1', 'nw2', 'nw4'} <= nw.unlocked(w) and len(mw.take_new_outfits(tg, 'milana')) == 1
    assert [r['left'] for r in _rows(tg) if r.get('locked')][0] == 12
    _start(tg, 'default')
    w = _start(tg, nw.WORLD_ID)
    assert 'nw4' in nw.unlocked(w) and 'nw2' in nw.unlocked(w)


def test_a_bought_chapter_look_stays_open_in_a_new_run():
    tg = _tg()
    _start(tg, 'zombie')
    ws.buy(tg, 'milana', 'zombie', 'c8', 0, free=True)
    _start(tg, 'zombie')
    row = next(r for r in _rows(tg) if r['id'] == 'c8')
    assert row['owned'] and not row['locked'] and 'unlock' not in row


def test_free_messages_count_for_the_chapter_items():
    tg = _tg()
    _start(tg, 'stalker', 'free')
    w = _say(tg, 36)
    assert w['msg_count'] == 0 and body_fx._chapter(w) == 3


def test_catalog_marks_the_story_worlds_and_the_closed_looks():
    rows = {r['id']: r for r in mw.catalog('ru', admin=True)}
    assert {k for k, r in rows.items() if r.get('story')} == set(mw._STORY_IDS)
    assert {k for k, r in rows.items() if r.get('story') and not r['looks']} == NO_CLOSED
    assert not rows['custom'].get('story')
    tg = _tg()
    assert mw.set_world(tg, ['milana'], 'custom', custom_prompt='x', mode='free')
    assert mw.get_world(tg, 'milana')['mode'] == '' and not mw.set_mode(tg, ['milana'], 'free')


def test_api_starts_and_switches_the_mode(monkeypatch):
    from aiohttp.test_utils import make_mocked_request
    tg = _tg()
    monkeypatch.setattr(main.webapp_service, 'validate_init_data', lambda s: [('user', '{}')])
    monkeypatch.setattr(main.webapp_service, 'init_data_user', lambda pairs: {'id': tg})
    monkeypatch.setattr(main, '_world_lang', lambda t: 'ru')

    def post(data):
        req = make_mocked_request('POST', '/webapp/api/world?init_data=x')

        async def body():
            return {'character_id': 'milana', **data}
        req.json = body
        r = asyncio.run(main._webapp_api_world(req))
        return r.status, json.loads(r.body)

    def get():
        req = make_mocked_request('GET', '/webapp/api/world?init_data=x&character_id=milana')
        return json.loads(asyncio.run(main._webapp_api_world(req)).body)

    assert post({'world_id': 'zombie', 'mode': 'free'})[0] == 200
    w = get()['world']
    assert w['mode'] == 'free' and w['chapter'] is None and w['new_outfits'] == []
    _say(tg, 12)
    assert len(get()['world']['new_outfits']) == 1 and get()['world']['new_outfits'] == []
    assert post({'action': 'mode', 'mode': 'story'}) == (200, {'ok': True, 'mode': 'story'})
    assert get()['world']['mode'] == 'story' and get()['world']['chapter']['n'] == 1
    post({'world_id': 'default'})
    assert post({'action': 'mode', 'mode': 'free'})[0] == 400


def test_app_asks_the_mode_and_shows_the_counter():
    for i in ('id="modeSheet"', 'data-mode="story"', 'data-mode="free"', 'id="modeAgain"'):
        assert i in HTML, i
    sheet = _fn('openWorldSheet')
    assert 'if (pw.story) askMode(pw);' in sheet and "{ action: 'mode', mode: mode }" in sheet
    assert f'Каждые {mw.FREE_OUTFIT_STEP} сообщений открывается новый наряд' in _fn('modeText')
    assert 'openWorldSheet(null, true)' in _fn('pultRender')
    assert "w.mode === 'free'" in _fn('worldBarLine')
    assert HTML.count('freeAfterReply(chatId);') == 2
    assert 'new_outfits' in _fn('loadWorld')
    assert HTML.count('lockText(it)') >= 5

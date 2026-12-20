"""V3.116.46 (owner ТЗ, release ①): «📖 Память» of a world run — the event log, the side characters and what they
know, the chapter retellings; a run (забег) per pick of the world; the chat prompt reads it; the 📖 sheet shows it."""
import asyncio
import random
import types
from pathlib import Path

import main
from services import chat_service
from services import my_world as mw
from services import world_story as ws

HTML = Path('webapp/index.html').read_text(encoding='utf-8')
MAIN = Path('main.py').read_text(encoding='utf-8')
CHAT = Path('services/chat_service.py').read_text(encoding='utf-8')
WID = 'new_world_colonies'
CID = 'zhanna_01'


def _tg():
    return 6_400_000_000 + random.randrange(10 ** 6)


def _start(tg=None, wid=WID):
    tg = tg or _tg()
    assert mw.set_world(tg, [CID], wid)
    return tg, mw.get_world(tg, CID)


def _fake_llm(monkeypatch, text):
    async def fake(messages, **kw):
        fake.calls.append((messages, kw))
        return types.SimpleNamespace(text=text)
    fake.calls = []
    import services.llm_provider_service as lps
    monkeypatch.setattr(lps, 'generate_text', fake)
    return fake


# ── runs ──────────────────────────────────────────────────────────────────

def test_each_pick_of_a_world_opens_a_new_run_with_clean_memory():
    tg, w = _start()
    assert w['run'] == 1
    evs = ws.events(tg, CID, w)
    assert [e.kind for e in evs] == ['start', 'chapter']
    assert evs[0].text.startswith('Забег #1 · ') and evs[0].pinned and evs[1].text.startswith('Глава I · «')
    ws.add_event(tg, CID, w, 'promise', 'Ты обещал купить ей серьги в порту', src='chat')
    _, w2 = _start(tg)
    assert w2['run'] == 2 and [e.kind for e in ws.events(tg, CID, w2)] == ['start', 'chapter']
    assert len(ws.events(tg, CID, w)) == 3          # run 1 keeps its own log
    assert ws.last_run(tg, CID, WID) == 2


def test_places_and_outfits_land_once_per_run():
    tg, w = _start()
    key = list(mw.PLACE_WORLDS[WID][0])[1]
    assert mw.set_location(tg, [CID], key) and mw.set_location(tg, [CID], key)
    w = mw.get_world(tg, CID)
    places = [e for e in ws.events(tg, CID, w) if e.kind == 'place']
    assert len(places) == 1 and places[0].text == 'Новое место: ' + mw.PLACE_WORLDS[WID][0][key][0]
    oid = next(iter(mw._nw.BY_ID))
    assert mw.unlock_outfit(tg, [CID], oid)
    outfit = [e for e in ws.events(tg, CID, w) if e.kind == 'outfit']
    assert outfit and outfit[0].text.endswith(mw._nw.BY_ID[oid][2]) and not outfit[0].pinned


# ── the event log ────────────────────────────────────────────────────────

def test_event_log_dedupes_blocks_unsafe_text_and_keeps_pinned_lines():
    tg, w = _start()
    assert ws.add_event(tg, CID, w, 'secret', 'Вы вдвоём спрятали карту в таверне')
    assert not ws.add_event(tg, CID, w, 'secret', 'вы вдвоём спрятали карту в таверне!')
    assert not ws.add_event(tg, CID, w, 'event', 'Она вспомнила школьные годы')
    assert not ws.add_event(tg, CID, w, 'nonsense', 'Что-то')
    sec = [e for e in ws.events(tg, CID, w) if e.kind == 'secret'][0]
    start = [e for e in ws.events(tg, CID, w) if e.kind == 'start'][0]
    assert not ws.delete_event(tg, CID, start.id)             # pinned stays
    assert not ws.delete_event(_tg(), CID, sec.id)             # not his
    assert ws.delete_event(tg, CID, sec.id)
    assert not [e for e in ws.events(tg, CID, w) if e.kind == 'secret']


def test_log_is_capped_and_the_oldest_unpinned_lines_go_first(monkeypatch):
    monkeypatch.setattr(ws, 'MAX_EVENTS', 6)
    tg, w = _start()
    for i in range(8):
        ws.add_event(tg, CID, w, 'event', f'Поворот сюжета номер {i} случился')
    evs = ws.events(tg, CID, w)
    assert len(evs) == 6 and [e.kind for e in evs[:2]] == ['start', 'chapter']
    assert evs[-1].text.endswith('номер 7 случился') and 'номер 0' not in ' '.join(e.text for e in evs)


# ── people ───────────────────────────────────────────────────────────────

def test_npc_lines_join_the_cast_and_status_floors_suspicion():
    tg, w = _start()
    ws.note_npc_lines(tg, CID, w, [{'name': 'Дон Мигель', 'text': '…'}, {'name': 'Персонаж', 'text': '…'}])
    ws.note_npc_lines(tg, CID, w, [{'name': 'Дон Мигель', 'text': '…'}])
    ppl = ws.npcs(tg, CID, w)
    assert [p.name for p in ppl] == ['Дон Мигель'] and ppl[0].seen == 2 and ppl[0].status == 'no'
    assert [e.text for e in ws.events(tg, CID, w) if e.kind == 'meet'] == ['Дон Мигель']
    ws.touch_npc(tg, CID, w, 'Дон Мигель', role='муж · комендант', status='know', quote='Я всё видел в порту')
    p = ws.npcs(tg, CID, w)[0]
    assert p.status == 'know' and p.suspicion >= 70 and p.role == 'муж · комендант'
    ws.touch_npc(tg, CID, w, 'Хуан', suspicion=40)
    assert {p.name: p.status for p in ws.npcs(tg, CID, w)}['Хуан'] == 'sus'


# ── chapters and the digest (one LLM call each, never raise) ──────────────

def test_chapter_turn_writes_the_line_and_the_retelling(monkeypatch):
    fake = _fake_llm(monkeypatch, 'ok {"tone": "страсть", "summary": "Встретились в таверне. Едва не попались."}')
    tg, w = _start()
    mw.bump_and_due(tg, CID)
    from models.app_models import UserWorld
    from services.db import SessionLocal
    from sqlalchemy import select
    with SessionLocal() as s:
        row = s.scalar(select(UserWorld).where(UserWorld.telegram_id == str(tg), UserWorld.character_id == CID))
        row.msg_count = 15
        s.commit()
    hist = [{'role': 'user', 'content': 'идём в таверну'}, {'role': 'assistant', 'content': 'идём, только тихо'}]
    assert asyncio.run(ws.chapter_turn(tg, CID, hist, 'Жанна'))
    w = mw.get_world(tg, CID)
    assert [e.text for e in ws.events(tg, CID, w) if e.kind == 'chapter'][-1].startswith('Глава II · «')
    chs = ws.chapters(tg, CID, w)
    assert len(chs) == 1 and chs[0].n == 1 and chs[0].tone == 'страсть' and chs[0].summary.startswith('Встретились')
    assert fake.calls[0][1]['purpose'] == 'world_story_chapter'
    v = ws.view(tg, CID)
    assert [c['n'] for c in v['chapters']] == [2, 1] and v['chapters'][0]['now'] and v['chapters'][1]['summary']


def test_digest_adds_chat_facts_and_people(monkeypatch):
    fake = _fake_llm(monkeypatch, '{"events": [{"kind": "promise", "text": "Ты обещал увезти её на Тортугу"},'
                                  ' {"kind": "boast", "text": "x"}], "npcs": [{"name": "Хуан", "role": "трактирщик",'
                                  ' "status": "sus", "suspicion": 45, "quote": "Видел вас у причала"}]}')
    tg, w = _start()
    n = asyncio.run(ws.digest(tg, CID, [{'role': 'user', 'content': 'увезу тебя на Тортугу'}], 'Жанна'))
    assert n == 1 and fake.calls[0][1]['purpose'] == 'world_story_digest'
    ev = [e for e in ws.events(tg, CID, w) if e.kind == 'promise'][0]
    assert ev.src == 'chat' and not ev.pinned
    p = ws.npcs(tg, CID, w)[0]
    assert (p.name, p.status, p.suspicion, p.quote) == ('Хуан', 'sus', 45, 'Видел вас у причала')


def test_llm_failure_never_raises(monkeypatch):
    async def boom(*a, **k):
        raise RuntimeError('down')
    import services.llm_provider_service as lps
    monkeypatch.setattr(lps, 'generate_text', boom)
    tg, w = _start()
    assert asyncio.run(ws.digest(tg, CID, [{'role': 'user', 'content': 'привет'}])) == 0
    assert asyncio.run(ws.close_chapter(tg, CID, w, 1, [{'role': 'user', 'content': 'привет'}])) is False


# ── the prompt ───────────────────────────────────────────────────────────

def test_top_block_carries_the_story_memory_compactly():
    tg, w = _start()
    assert 'STORY MEMORY' not in mw.top_block(w) or ws.prompt_lines(w)
    ws.add_event(tg, CID, w, 'promise', 'Ты обещал купить ей серьги в порту', src='chat')
    ws.touch_npc(tg, CID, w, 'Дон Мигель', role='муж', status='sus', quote='Где ты была ночью?')
    ws.save_chapter(tg, CID, w, 1, 'Душная ночь', 'тайна', 'Встретились в таверне. Ушли через чёрный ход.')
    top = mw.top_block(mw.get_world(tg, CID))
    assert 'STORY MEMORY of this run (#1)' in top and 'серьги в порту' in top and 'Дон Мигель (муж) — suspects' in top
    assert 'Chapter 1 «Душная ночь» (тайна): Встретились' in top
    for i in range(30):
        ws.add_event(tg, CID, w, 'event', f'Очень длинный поворот сюжета номер {i} с подробностями ' * 2)
    assert len(ws.prompt_lines(mw.get_world(tg, CID))) <= 901


def test_chat_service_wiring():
    assert '_ws.chapter_turn(user_id, character_id, _hist_w, _her_w)' in CHAT
    assert '_ws.digest(user_id, character_id, _hist_w[-18:], _her_w)' in CHAT
    assert '_ws.note_npc_lines, user_id, character_id, _world, list(_npcs)' in CHAT
    assert ws.her_name('zhanna_01') == 'Жанна' and ws.her_name('nobody_01') == 'Она'


# ── the 📖 sheet ─────────────────────────────────────────────────────────

def test_view_shape_for_the_sheet():
    assert ws.view(_tg(), CID) == {'ok': True, 'world': None}
    tg, w = _start()
    ws.add_event(tg, CID, w, 'secret', 'Общая тайна про карту', src='chat')
    v = ws.view(tg, CID)
    assert v['world']['id'] == WID and v['run'] == 1 and v['chapter']['n'] == 1 and v['pinned'] == 2
    top = v['events'][0]
    assert top['kind'] == 'secret' and top['chat'] and not top['pinned'] and top['icon'] == '🤫' and top['label'] == 'Тайна'
    assert v['chapters'][0]['now'] and v['chapters'][0]['roman'] == 'I'


def test_api_routes_are_registered():
    assert "add_get('/webapp/api/world/story', _webapp_api_world_story)" in MAIN
    assert "add_delete('/webapp/api/world/story/{event_id}', _webapp_api_world_story)" in MAIN
    assert callable(main._webapp_api_world_story)


def test_the_compact_route_keeps_the_story_memory():
    from services import deepseek_prompt as dsp
    tg, w = _start(wid='virus' if False else WID)
    ws.add_event(tg, CID, w, 'secret', 'Вы вдвоём спрятали карту в таверне', src='chat')
    ws.save_chapter(tg, CID, w, 1, 'Душная ночь', 'тайна', 'Встретились в таверне. Ушли через чёрный ход.')
    top = mw.top_block(mw.get_world(tg, CID))
    system = dsp.build_system(top + '\n\nТы — Жанна, 27 лет. Ты живёшь в Гаване.', unc_on=False)
    assert 'STORY MEMORY of this run (#1)' in system and 'спрятали карту в таверне' in system
    assert dsp._PARA_CAP['[АКТИВНЫЙ МИР И СЦЕНАРИЙ]'] >= 2700 + 700


def test_memory_sheet_in_the_mini_app():
    assert 'id="worldBarMem"' in HTML and 'id="memSheet"' in HTML and 'id="memTabs"' in HTML and 'id="memBody"' in HTML
    assert "'/webapp/api/world/story'" in HTML and "{ method: 'DELETE' }" in HTML
    assert "data-pmem=\"1\"" in HTML and "openMem('ev')" in HTML
    for t in ('События', 'Персонажи', 'Главы', 'забег #', 'идёт сейчас', 'из чата', 'Выборы, кризисы и подкупы не удаляются'):
        assert t in HTML, t
    assert "if (!CHAT || !worldOn()) return;\n  MEM_TAB" in HTML      # only inside a world
    js = HTML[HTML.index('function memRender()'):HTML.index("document.getElementById('memClose')")]
    assert js.count('esc(e.text)') == 1 and 'esc(p.quote)' in js and 'esc(c.summary' in js   # chat text is escaped
    css = HTML[HTML.index('.memtabs {'):HTML.index('.memempty {')]
    assert 'pink' not in css and '#ff' not in css.lower() and 'var(--accent)' in css


# ── V3.116.46 hotfix: the hair pick and the world outfit survive the length cap ───────────────────────────────

def test_world_tags_are_split_into_their_own_lines():
    from services import seedream_prompt as sp
    one = ('SETTING: a city. Glamour. OUTFIT (fits this world): a trench coat. HAIRSTYLE (hair colour unchanged): '
           'an elegant low chignon. This is her one and only hairstyle in the frame. LOCATION: a café.')
    lines = sp.split_world_tags(one).split('\n')
    assert lines[0] == 'SETTING: a city. Glamour.'
    assert lines[1].startswith('OUTFIT (fits this world):')
    assert lines[2].startswith('HAIRSTYLE (hair colour unchanged): an elegant low chignon.')
    assert lines[3] == 'LOCATION: a café.'


def test_the_cap_never_trims_the_world_outfit_and_hair_lines():
    from services import private_photo_service as pps
    from services import seedream_prompt as sp
    tags = sp.split_world_tags('SETTING: x. OUTFIT (fits this world): a trench coat. '
                               'HAIRSTYLE (hair colour unchanged): an elegant low chignon. This is her one and only '
                               'hairstyle in the frame.')
    long = '\n'.join(f'FILLER {i}: ' + ' '.join(f'Sentence {j} of this long line goes here.' for j in range(25))
                     for i in range(9))
    assert len(long) > pps.SPICYAPI_PROMPT_MAX
    fitted = pps._fit_spicy_prompt(long + '\n' + tags)
    assert len(fitted) <= pps.SPICYAPI_PROMPT_MAX
    assert 'OUTFIT (fits this world): a trench coat.' in fitted
    assert ('HAIRSTYLE (hair colour unchanged): an elegant low chignon. This is her one and only hairstyle '
            'in the frame.') in fitted


def test_mirra_hair_pick_reaches_a_long_life_world_photo(monkeypatch):
    """Owner: «причёски на Мирру не подставляются в режиме Life» — the pick was cut off the tail of the world line."""
    import contextvars
    import config
    from services import hair_pick as hp
    from services import photo_service as ps
    from services import private_photo_service as pps
    from services import seedream_prompt as sp
    from services.user_service import ensure_user
    tg = _tg()
    monkeypatch.setattr(config, 'ADMIN_TELEGRAM_IDS', {tg})
    ensure_user(tg)
    assert hp.set_pick(tg, 'mirra_01', 'chignon').get('ok')
    assert mw.set_world(tg, ['mirra_01'], 'life')

    def build():
        assert mw.activate(tg, 'mirra_01')
        r = ps._resolve_request(tg, ps.PhotoRequest(scene='selfie'), character_id='mirra_01')
        p = ps._build_prompt(r, 0, seedream=True, relationship_level=5, character_id='mirra_01')
        p = sp.finalize(p[0] if isinstance(p, tuple) else p)
        return p, pps._fit_spicy_prompt(p)
    full, fitted = contextvars.copy_context().run(build)
    assert len(full) > pps.SPICYAPI_PROMPT_MAX   # the real case: a long world prompt that must be trimmed
    assert '\nHAIRSTYLE (hair colour unchanged): an elegant low chignon.' in fitted
    assert '\nOUTFIT (fits this world): ' in fitted
    assert '\nLOCATION: ' in full

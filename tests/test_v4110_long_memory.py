"""V3.111.0: long memory about him — per girl, world filter, events burn, 20 max, Arli only when free."""
import asyncio
import pathlib
from datetime import datetime, timedelta

from services import long_memory as lm

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _db():
    from models.waifu_models import Base
    from services.db import engine
    Base.metadata.create_all(engine)


def test_isolation_between_heroines_and_upsert_without_duplicates():
    _db()
    lm.clear(701, 'snezhana_01'); lm.clear(701, 'holly_01')
    lm.apply(701, 'snezhana_01', {'upsert': [
        {'category': 'life', 'fact_key': 'car', 'fact_text': 'водит чёрную BMW', 'importance': 2},
        {'category': 'life', 'fact_key': 'pet', 'fact_text': 'у него пёс Рэй', 'importance': 2}]})
    lm.apply(701, 'snezhana_01', {'upsert': [{'category': 'life', 'fact_key': 'car', 'fact_text': 'пересел на Audi A6'}]})
    rows = lm.facts(701, 'snezhana_01')
    assert sorted(r.fact_key for r in rows) == ['car', 'pet']
    assert [r.fact_text for r in rows if r.fact_key == 'car'] == ['пересел на Audi A6']
    assert lm.facts(701, 'holly_01') == [] and lm.block(701, 'holly_01') == ''
    lm.apply(701, 'snezhana_01', {'upsert': [], 'delete_keys': ['pet']})
    assert [r.fact_key for r in lm.facts(701, 'snezhana_01')] == ['car']


def test_world_saves_only_preferences():
    _db()
    lm.clear(702, 'ottoman_girl')
    res = lm.apply(702, 'ottoman_girl', {'upsert': [
        {'category': 'profile', 'fact_key': 'title', 'fact_text': 'он султан'},
        {'category': 'life', 'fact_key': 'harem', 'fact_text': 'у него гарем'},
        {'category': 'event', 'fact_key': 'barricade', 'fact_text': 'чинит баррикаду'},
        {'category': 'preference', 'fact_key': 'dom', 'fact_text': 'заводится, когда она командует', 'importance': 3}],
        'delete_keys': ['job']}, in_world=True)
    assert res['upserted'] == 1 and [r.category for r in lm.facts(702, 'ottoman_girl')] == ['preference']


def test_events_burn_and_ttl_is_clamped():
    _db()
    lm.clear(703, 'x')
    now = lm._now().replace(microsecond=0)
    lm.apply(703, 'x', {'upsert': [{'category': 'event', 'fact_key': 'service', 'fact_text': 'завтра везёт машину в сервис',
                                    'ttl_days': 30}]}, now=now)
    row = lm.facts(703, 'x')
    assert row and row[0].expires_at == now + timedelta(days=7)
    lm.apply(703, 'x', {'upsert': [{'category': 'event', 'fact_key': 'cold', 'fact_text': 'болеет'}]},
             now=now + timedelta(days=8))
    # facts() reads at the real clock — the burnt row was deleted by the later write
    from services.db import SessionLocal
    from models.app_models import UserMemory
    with SessionLocal() as s:
        keys = [r.fact_key for r in s.query(UserMemory).filter_by(user_id=703).all()]
    assert keys == ['cold']


def test_twenty_facts_max_weakest_go():
    _db()
    lm.clear(704, 'x')
    lm.apply(704, 'x', {'upsert': [{'category': 'profile', 'fact_key': 'job', 'fact_text': 'работает прорабом', 'importance': 3}]})
    for i in range(5):
        lm.apply(704, 'x', {'upsert': [{'category': 'life', 'fact_key': f'k{i}_{j}', 'fact_text': f'факт номер {i}-{j}',
                                        'importance': 1} for j in range(5)]})
    rows = lm.facts(704, 'x')
    assert len(rows) == lm.MAX_FACTS and 'job' in {r.fact_key for r in rows}


def test_block_rules_and_injection_after_system():
    _db()
    lm.clear(705, 'x')
    lm.apply(705, 'x', {'upsert': [{'category': 'event', 'fact_key': 'service', 'fact_text': 'в среду везёт BMW в сервис'},
                                   {'category': 'preference', 'fact_key': 'tone', 'fact_text': 'любит дерзкий тон'}]})
    b = lm.block(705, 'x')
    assert b.startswith(lm.HEAD) and '[event, сегодня] в среду везёт BMW в сервис' in b
    assert 'every 6–10' in b and 'STRICTLY FORBIDDEN' in b and 'THIS REPLY' in b
    assert lm.block(705, 'x', in_world=True).count('\n- ') == 1
    msgs = [{'role': 'system', 'content': 'S'}, {'role': 'user', 'content': 'u'}]
    out = lm.inject(lm.inject(msgs, b), b)
    assert out[1]['content'] == b and sum(m['content'].startswith(lm.HEAD) for m in out) == 1
    assert 'сервис' in lm.for_push(705, 'x')
    lm.note_mentioned(705, 'x', 'ну что, забрал свою BMW из сервиса?')
    assert [r for r in lm.facts(705, 'x') if r.fact_key == 'service'][0].last_mentioned_at


def test_extractor_uses_arli_only_and_skips_when_the_slot_is_busy(monkeypatch):
    from services import arliai_route as ar
    from services import llm_provider_service
    calls = []

    async def fake_complete(messages, **kw):
        calls.append(messages)
        return '{"upsert":[{"category":"profile","fact_key":"job","fact_text":"работает в банке"}],"delete_keys":[]}', True, {}

    async def no_minimax(*a, **k):
        raise AssertionError('MiniMax must not be called')
    monkeypatch.setattr(ar, 'api_key', lambda: 'k')
    monkeypatch.setattr(ar, 'complete', fake_complete)
    monkeypatch.setattr(llm_provider_service, 'generate_text', no_minimax)
    assert asyncio.run(lm._call_llm([{'role': 'user', 'content': 'x'}])).startswith('{"upsert"')
    monkeypatch.setattr(lm, 'BUSY_TRIES', 2)
    monkeypatch.setattr(lm, 'BUSY_WAIT', 0.0)

    async def busy():
        await ar._lock.acquire()
        try:
            return await lm._call_llm([{'role': 'user', 'content': 'x'}])
        finally:
            ar._lock.release()
    if ar.CONCURRENCY == 1:
        assert asyncio.run(busy()) == '' and len(calls) == 1
    src = (ROOT / 'services/long_memory.py').read_text(encoding='utf-8')
    assert 'generate_text' not in src


def test_wired_into_chat_proactive_and_admin():
    cs = (ROOT / 'services/chat_service.py').read_text(encoding='utf-8')
    assert cs.index('_ltm.inject(messages') > cs.index('_dsp.rebuild(messages')
    assert "_ltm.extract(db_user_id, user_id, character_id, user_text)" in cs and '_ltm.for_push(db_user_id' in cs
    main = (ROOT / 'main.py').read_text(encoding='utf-8')
    seg = main[main.index("@dp.message(Command('memory'))"):][:1600]
    assert 'not in ADMIN_TELEGRAM_IDS' in seg and "_ltm.clear" in seg and '_ltm.admin_text' in seg

"""V3.116.68: missing anime cards are drawn by the hourly job once NanoGPT's quota allows."""
import asyncio
import os

os.environ.setdefault('TELEGRAM_TOKEN', '123:test')

from services import anime_art, nanogpt_route  # noqa: E402


def _setup(monkeypatch, have, official, fail=None):
    calls = []

    async def fake_build(cid):
        calls.append(cid)
        if fail and cid in fail:
            raise RuntimeError(fail[cid])
        return True

    monkeypatch.setattr(nanogpt_route, 'api_key', lambda: 'k')
    monkeypatch.setattr(anime_art, 'ready_ids', lambda: set(have))
    monkeypatch.setattr(anime_art, 'official_ids', lambda: list(official))
    monkeypatch.setattr(anime_art, 'build_one', fake_build)
    return calls


def test_draws_only_missing_and_at_most_the_limit(monkeypatch):
    calls = _setup(monkeypatch, {'a', 'b'}, ['a', 'nicole_01', 'b', 'adel_01', 'c'])
    assert asyncio.run(anime_art.backfill()) == ['nicole_01', 'adel_01']   # default 2 an hour, never redraws
    assert calls == ['nicole_01', 'adel_01']


def test_stops_at_the_first_quota_error(monkeypatch):
    err = 'qwen: 429 {"code":"quota_exceeded","error":"Daily included image quota reached"}'
    calls = _setup(monkeypatch, set(), ['nicole_01', 'adel_01'], fail={'nicole_01': err})
    assert asyncio.run(anime_art.backfill(limit=5)) == []
    assert calls == ['nicole_01']


def test_other_errors_move_on(monkeypatch):
    calls = _setup(monkeypatch, set(), ['x', 'adel_01'], fail={'x': 'no card photo to draw from'})
    assert asyncio.run(anime_art.backfill()) == ['adel_01'] and calls == ['x', 'adel_01']


def test_off_without_key_or_flag(monkeypatch):
    calls = _setup(monkeypatch, set(), ['adel_01'])
    monkeypatch.setattr(nanogpt_route, 'api_key', lambda: '')
    assert asyncio.run(anime_art.backfill()) == [] and calls == []
    import config
    monkeypatch.setattr(nanogpt_route, 'api_key', lambda: 'k')
    monkeypatch.setattr(config, 'ANIME_BACKFILL_ENABLED', False)
    assert asyncio.run(anime_art.backfill()) == [] and calls == []


def test_hourly_job_is_registered():
    src = open('services/scheduler_service.py', encoding='utf-8').read()
    assert "scheduler.add_job(_anime_backfill,'interval',hours=1" in src
    assert 'anime_art.backfill()' in src and 'ADMIN_TELEGRAM_IDS' in src.split('async def _anime_backfill', 1)[1][:400]

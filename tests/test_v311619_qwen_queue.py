"""V3.116.19: Qwen (Arli) runs one request at a time — the others wait while the wait is short, overflow at once
when it is long, and the owner sees today's numbers in /testmode."""
import asyncio
import time

import pytest

from services import arliai_route as ar


class _Resp:
    class _C:
        finish_reason = 'stop'

        class message:
            content = 'ок'
    choices = [_C()]


@pytest.fixture()
def fresh(monkeypatch):
    monkeypatch.setattr(ar, '_inflight', {})
    monkeypatch.setattr(ar, '_queue', [0])
    monkeypatch.setattr(ar, '_avg', [ar.AVG_INIT])
    monkeypatch.setattr(ar, 'STATS', {'day': ''})
    monkeypatch.setattr(ar, 'api_key', lambda: 'k')
    monkeypatch.setattr(ar, 'ARLI_DUO', False)
    monkeypatch.setattr(ar, 'CONCURRENCY', 1)
    return monkeypatch


def _client(state, delay=0.05, fail=None):
    class _Comp:
        async def create(self, **kw):
            state['now'] = state.get('now', 0) + 1
            state['max'] = max(state.get('max', 0), state['now'])
            await asyncio.sleep(delay)
            state['now'] -= 1
            if fail:
                raise fail
            return _Resp()

    class _Client:
        chat = type('c', (), {'completions': _Comp()})()
    return lambda key: _Client()


def test_expected_wait_counts_replies_in_flight_and_in_queue(fresh):
    now = 1000.0
    assert ar.expected_wait(now) == 0.0
    ar._inflight[1] = now - 3.0            # 3 s into a ~9 s reply
    assert ar.expected_wait(now) == 6.0
    ar._queue[0] = 1                        # one more turn ahead of us
    assert ar.expected_wait(now) == 15.0
    fresh.setattr(ar, 'CONCURRENCY', 2)     # Arli Pro: a second slot is free
    ar._queue[0] = 0
    assert ar.expected_wait(now) == 0.0
    ar._inflight[2] = now - 8.5             # nearly done: never below 1 s
    assert ar.expected_wait(now) == 1.0
    ar.note_latency(100)
    assert ar._avg[0] == 30.0                # a stuck 100 s reply never pushes the estimate past 30 s


def test_the_second_turn_waits_for_qwen_instead_of_minimax(fresh):
    state = {}
    fresh.setattr(ar, '_client', _client(state))
    fresh.setattr(ar, '_lock', asyncio.Semaphore(1))

    async def both():
        return await asyncio.gather(ar.complete([{'role': 'user', 'content': 'a'}]),
                                    ar.complete([{'role': 'user', 'content': 'b'}]))
    out = asyncio.run(both())
    assert [o[0] for o in out] == ['ок', 'ок'] and state['max'] == 1
    assert ar.STATS['ok'] == 2 and ar.STATS['busy'] == 0
    assert ar._inflight == {} and ar._queue == [0] and ar._avg[0] < ar.AVG_INIT


def test_a_long_queue_overflows_at_once(fresh):
    fresh.setattr(ar, '_lock', asyncio.Semaphore(1))
    ar._avg[0] = 20.0
    ar._inflight[1] = time.monotonic()      # a 20 s reply just started: waiting would be > 12 s
    t0 = time.monotonic()
    with pytest.raises(ar.ArliBusy, match='queue ~20s'):
        asyncio.run(ar.complete([{'role': 'user', 'content': 'c'}]))
    assert time.monotonic() - t0 < 0.5 and ar.STATS['busy'] == 1 and ar._queue == [0]


def test_errors_free_the_slot_and_are_counted(fresh):
    fresh.setattr(ar, '_client', _client({}, fail=TimeoutError('slow')))
    lock = asyncio.Semaphore(1)
    fresh.setattr(ar, '_lock', lock)
    with pytest.raises(TimeoutError):
        asyncio.run(ar.complete([{'role': 'user', 'content': 'd'}]))
    assert ar.STATS['error'] == 1 and ar._inflight == {} and lock._value == 1


def test_owner_sees_the_queue_in_testmode(fresh):
    fresh.setattr(ar, 'prod_on', lambda: True)
    ar._stat('ok')
    ar._stat('busy')
    text = ar.status_text()
    assert 'ждут Qwen, если очередь до 12 с' in text and 'Сегодня: Qwen ответил 1 раз' in text
    assert 'очередь 1' in text and ar.MAX_WAIT == 12.0

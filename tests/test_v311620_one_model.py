"""V3.116.20: «новый персонаж милфа, общение дипсик, остальное убери» — Жанна + every text call on NanoGPT."""
import asyncio
import contextvars
import json
import os
from types import SimpleNamespace

import pytest

import config
from services import arliai_route as ar
from services import nanogpt_route as ng


def _settings(monkeypatch, values: dict):
    monkeypatch.setattr(ar, '_get', lambda key: values.get(key))
    monkeypatch.setattr(ar, '_set', lambda key, value: values.__setitem__(key, value))


@pytest.fixture(autouse=True)
def _clean_limiter():
    ng._inflight[0] = 0
    ng._starts.clear()
    ng._clients.clear()
    yield
    ng._inflight[0] = 0
    ng._starts.clear()
    ng._clients.clear()


def _raw(text, finish='stop'):
    return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=text), finish_reason=finish)],
                           usage=SimpleNamespace(prompt_tokens=100, completion_tokens=20))


def _fake_client(monkeypatch, answers):
    """answers: list of (callable(model, messages) -> raw | raises). Returns the list of calls made."""
    calls = []

    async def _create(**kw):
        calls.append(kw)
        res = answers[min(len(calls) - 1, len(answers) - 1)](kw['model'], kw['messages'])
        if isinstance(res, Exception):
            raise res
        return res

    client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=_create)))
    monkeypatch.setattr(ng, '_client', lambda key: client)
    monkeypatch.setattr(ng, 'api_key', lambda: 'k')
    return calls


def _run(coro):
    return contextvars.copy_context().run(lambda: asyncio.run(coro))


# ── engine switch ────────────────────────────────────────────────────────────

def test_engine_names_map_to_nanogpt(monkeypatch):
    vals = {}
    _settings(monkeypatch, vals)
    monkeypatch.setattr(ar, 'DIALOGUE_ENGINE', 'arli')
    assert 'nanogpt' in ar.ENGINES
    for name in ('nanogpt', 'nano', 'deepseek', 'дипсик', 'нано'):
        assert ar.set_engine(name) == 'nanogpt'
        assert ar.engine() == 'nanogpt' and not ar.calls_arli()
    assert ar.set_engine('arli') == 'arli'
    monkeypatch.setattr(ar, 'DIALOGUE_ENGINE', 'nanogpt')
    assert ar.set_engine('reset') == 'nanogpt'


def test_active_needs_the_key_and_the_engine(monkeypatch):
    vals = {}
    _settings(monkeypatch, vals)
    monkeypatch.setattr(ar, 'DIALOGUE_ENGINE', 'nanogpt')
    monkeypatch.setattr(ng, 'NANOGPT_API_KEY', '')
    assert not ng.active()                       # no key -> the old chain keeps answering
    monkeypatch.setattr(ng, 'NANOGPT_API_KEY', 'env-key')
    assert ng.active() and ng.api_key() == 'env-key'
    vals[ng.KEY_SETTING] = 'db-key'
    assert ng.api_key() == 'db-key'              # a key saved in the DB beats the env
    monkeypatch.setattr(ar, 'DIALOGUE_ENGINE', 'arli')
    assert not ng.active()


def test_everyone_gets_the_short_prompt_on_nanogpt(monkeypatch):
    _settings(monkeypatch, {})
    monkeypatch.setattr(ng, 'active', lambda: True)
    assert ar.enabled_for(123456789) is True
    monkeypatch.setattr(ng, 'active', lambda: False)
    monkeypatch.setattr(ar, 'api_key', lambda: '')
    assert not ar.enabled_for(123456789)


def test_config_defaults():
    assert config.NANOGPT_MODEL == 'deepseek/deepseek-v4.1-flash-1214-uncensored' or os.getenv('NANOGPT_MODEL')
    assert config.NANOGPT_CONCURRENCY == 16 or os.getenv('NANOGPT_CONCURRENCY')
    assert config.NANOGPT_RPM == 60 or os.getenv('NANOGPT_RPM')
    assert config.NANOGPT_BASE_URL.startswith('https://')
    assert config.NANOGPT_USD_PER_M_INPUT == 0 or os.getenv('NANOGPT_USD_PER_M_INPUT')


# ── routing in generate_text ────────────────────────────────────────────────

def _route(monkeypatch, purpose, *, fail=False, prod_fallback=False):
    from services import llm_provider_service as lps
    seen = {'nano': [], 'arli': 0, 'mm': 0}

    async def _complete(messages, *, purpose, **kw):
        seen['nano'].append(purpose)
        if fail:
            raise RuntimeError('NanoGPT: 502')
        return 'ответ', True, None, ng.MODEL

    async def _arli(*a, **k):
        seen['arli'] += 1
        return 'arli', True, None

    async def _mm(**k):
        seen['mm'] += 1
        raise RuntimeError('stub')

    monkeypatch.setattr(ng, 'active', lambda: True)
    monkeypatch.setattr(ng, 'complete', _complete)
    monkeypatch.setattr(ng, 'record', lambda *a, **k: None)
    monkeypatch.setattr(ng, 'PROD_FALLBACK', prod_fallback)
    monkeypatch.setattr(ar, 'complete', _arli)
    monkeypatch.setattr(lps, '_minimax', SimpleNamespace(chat=SimpleNamespace(
        completions=SimpleNamespace(create=_mm))))
    content = 'привет'
    if purpose in lps.VISION_PURPOSES:
        content = [{'type': 'text', 'text': 'что на фото'},
                   {'type': 'image_url', 'image_url': {'url': 'data:image/jpeg;base64,AAAA'}}]

    async def _go():
        return await lps.generate_text([{'role': 'user', 'content': content}], max_tokens=200, purpose=purpose)

    try:
        res = _run(_go())
    except Exception as exc:
        res = exc
    return seen, res


@pytest.mark.parametrize('purpose', ['dialogue', 'memory_extraction', 'scene_summary', 'relationship_pulse',
                                     'photo_reaction', 'evening_photo_qc', 'proactive', 'rewrite'])
def test_every_purpose_goes_to_nanogpt(monkeypatch, purpose):
    seen, res = _route(monkeypatch, purpose)
    assert seen['nano'] == [purpose]
    assert seen['arli'] == 0 and seen['mm'] == 0
    assert res.provider == 'nanogpt' and res.text == 'ответ'


def test_failure_without_prod_fallback_stays_silent(monkeypatch):
    seen, res = _route(monkeypatch, 'dialogue', fail=True)
    assert isinstance(res, RuntimeError) and 'LLM unavailable' in str(res)
    assert seen['arli'] == 0 and seen['mm'] == 0          # «остальное убери»: nobody else answers


def test_vision_failure_returns_empty_not_raise(monkeypatch):
    seen, res = _route(monkeypatch, 'photo_reaction', fail=True)
    assert res.text == '' and res.provider == 'nanogpt' and seen['mm'] == 0


def test_prod_fallback_lets_the_old_chain_answer(monkeypatch):
    seen, res = _route(monkeypatch, 'memory_extraction', fail=True, prod_fallback=True)
    assert seen['nano'] == ['memory_extraction'] and seen['mm'] >= 1


# ── the route itself ────────────────────────────────────────────────────────

def test_dialogue_falls_back_to_the_second_model(monkeypatch):
    calls = _fake_client(monkeypatch, [lambda m, msgs: RuntimeError('502 Bad Gateway'),
                                       lambda m, msgs: _raw('Привет, сосед.')])
    text, done, raw, model = _run(ng.complete([{'role': 'user', 'content': 'привет'}], purpose='dialogue'))
    assert text == 'Привет, сосед.' and model == ng.FALLBACK_MODEL
    assert [c['model'] for c in calls] == [ng.MODEL, ng.FALLBACK_MODEL]
    assert calls[0]['extra_body'] == {'reasoning': {'enabled': False}}
    assert calls[0]['temperature'] == ng.DIALOGUE_PARAMS['temperature']
    assert ng._inflight[0] == 0                       # slots released


def test_vision_never_uses_the_fallback_model(monkeypatch):
    calls = _fake_client(monkeypatch, [lambda m, msgs: RuntimeError('502')])
    with pytest.raises(RuntimeError):
        _run(ng.complete([{'role': 'user', 'content': 'x'}], purpose='photo_reaction'))
    assert [c['model'] for c in calls] == [ng.MODEL]


def test_helpers_use_the_main_model_only(monkeypatch):
    calls = _fake_client(monkeypatch, [lambda m, msgs: RuntimeError('502')])
    with pytest.raises(RuntimeError):
        _run(ng.complete([{'role': 'user', 'content': 'x'}], purpose='memory_extraction', max_tokens=200))
    assert [c['model'] for c in calls] == [ng.MODEL]


def test_chinese_answer_is_retried_in_russian(monkeypatch):
    calls = _fake_client(monkeypatch, [lambda m, msgs: _raw('长着深棕色长发的女子'),
                                       lambda m, msgs: _raw('Девушка в бежевом платье.')])
    text, *_ = _run(ng.complete([{'role': 'user', 'content': 'Опиши фото'}], purpose='photo_reaction'))
    assert text == 'Девушка в бежевом платье.'
    assert calls[1]['messages'][0] == ng.LANG_NOTE and calls[1]['model'] == ng.MODEL


def test_chinese_twice_is_cut_out(monkeypatch):
    _fake_client(monkeypatch, [lambda m, msgs: _raw('Ого 好看 платье!')])
    text, *_ = _run(ng.complete([{'role': 'user', 'content': 'Опиши'}], purpose='memory_extraction'))
    assert not ng._CJK.search(text) and 'платье' in text


def test_empty_answer_raises(monkeypatch):
    _fake_client(monkeypatch, [lambda m, msgs: _raw('')])
    with pytest.raises(RuntimeError):
        _run(ng.complete([{'role': 'user', 'content': 'x'}], purpose='memory_extraction'))


def test_helpers_leave_slots_for_her_reply(monkeypatch):
    monkeypatch.setattr(ng, 'AUX_QUEUE_WAIT', 0.0)
    ng._inflight[0] = ng.CONCURRENCY - ng.RESERVE

    async def _helper():
        await ng._acquire(False, 0.0)

    with pytest.raises(ng.NanoBusy):
        _run(_helper())

    async def _priority():
        await ng._acquire(True, 0.0)

    _run(_priority())                                   # her reply still gets a slot
    assert ng._inflight[0] == ng.CONCURRENCY - ng.RESERVE + 1


def test_requests_a_minute_are_capped(monkeypatch):
    import time
    now = time.monotonic()
    ng._starts.extend([now] * ng.RPM)

    async def _priority():
        await ng._acquire(True, 0.0)

    with pytest.raises(ng.NanoBusy):
        _run(_priority())


def test_subscription_spend_is_recorded_at_zero(monkeypatch):
    from services import spend_service
    rows = []
    monkeypatch.setattr(spend_service, 'record_llm_usage', lambda *a, **k: rows.append((a, k)))
    ng.record('dialogue', ng.MODEL, _raw('x'))
    assert rows and rows[0][0][1] == 'nanogpt' and rows[0][1]['cost_usd'] == 0


def test_direct_arli_callers_go_to_nanogpt(monkeypatch):
    seen = []

    async def _complete(messages, *, purpose, **kw):
        seen.append(purpose)
        return 'ok', True, None, ng.MODEL

    monkeypatch.setattr(ng, 'active', lambda: True)
    monkeypatch.setattr(ng, 'complete', _complete)
    monkeypatch.setattr(ng, 'record', lambda *a, **k: None)
    monkeypatch.setattr(ar, 'api_key', lambda: '')       # Arli is never asked
    text, done, raw = _run(ar.complete([{'role': 'user', 'content': 'x'}], max_tokens=100))
    assert text == 'ok' and seen == ['arli_direct']


def test_testmode_engine_mentions_nanogpt():
    src = open('main.py', encoding='utf-8').read()
    i = src.index("if _sub in ('engine', 'движок'):")
    block = src[i:i + 3000]
    assert '/testmode engine nanogpt | minimax | arli' in block
    assert "saved == 'nanogpt'" in block and 'status_line()' in block


def test_status_line_is_readable():
    line = ng.status_line()
    assert 'NanoGPT' in line and f'/{ng.CONCURRENCY}' in line and f'/{ng.RPM}' in line


# ── Жанна ───────────────────────────────────────────────────────────────────

def test_zhanna_card_and_json():
    from services import character_card_service as ccs
    cards = getattr(ccs, 'DEFAULT_CARDS')
    assert 'zhanna_01' in cards
    data = json.load(open('data/characters/zhanna_01.json', encoding='utf-8'))
    assert data.get('name') == 'Жанна'
    age = int(data.get('age') or 0)
    assert 25 <= age and age == 35          # V3.116.21: 40 looked too old (owner)
    blob = json.dumps(data, ensure_ascii=False).lower()
    for bad in ('студент', 'ученик', 'школ', 'дочь моя', 'сестра'):
        assert bad not in blob


def test_zhanna_refs_are_real_pngs():
    for name in ('00_zhanna_canonical_face.png', '01_zhanna_canonical_look.png'):
        p = os.path.join('data', 'references', 'zhanna', name)
        with open(p, 'rb') as f:
            assert f.read(8) == b'\x89PNG\r\n\x1a\n'
        assert os.path.getsize(p) > 100_000


def test_zhanna_wired_everywhere():
    from services import voice_service
    assert 'zhanna_01' in voice_service.GROK_ARA_CHARACTERS
    assert 'zhanna_01' in config.NEW_HEROINE_IDS or os.getenv('NEW_HEROINE_IDS')
    for path in ('services/photo_service.py', 'services/voice_service.py', 'services/storylines_data.py',
                 'services/webapp_service.py', 'services/voice_samples.py'):
        assert 'zhanna_01' in open(path, encoding='utf-8').read(), path

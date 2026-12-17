"""V3.116.16: «пусть общается минимакс м4» — the dialogue engine switch and the M4 pick from the environment."""
import asyncio
import contextvars

import config
from services import arliai_route as ar
from services import minimax_style as mms


def _settings(monkeypatch, values: dict):
    monkeypatch.setattr(ar, '_get', lambda key: values.get(key))
    monkeypatch.setattr(ar, '_set', lambda key, value: values.__setitem__(key, value))


def test_engine_defaults_to_the_environment(monkeypatch):
    _settings(monkeypatch, {})
    monkeypatch.setattr(ar, 'DIALOGUE_ENGINE', 'arli')
    assert ar.engine() == 'arli' and ar.calls_arli()
    monkeypatch.setattr(ar, 'DIALOGUE_ENGINE', 'minimax')
    assert ar.engine() == 'minimax' and not ar.calls_arli()


def test_testmode_engine_beats_the_environment(monkeypatch):
    vals = {}
    _settings(monkeypatch, vals)
    monkeypatch.setattr(ar, 'DIALOGUE_ENGINE', 'arli')
    assert ar.set_engine('mm') == 'minimax'
    assert vals[ar.ENGINE_SETTING] == 'minimax' and not ar.calls_arli()
    assert ar.set_engine('arli') == 'arli' and ar.calls_arli()
    monkeypatch.setattr(ar, 'DIALOGUE_ENGINE', 'minimax')
    assert ar.set_engine('reset') == 'minimax' and vals[ar.ENGINE_SETTING] == ''


def test_unknown_engine_is_refused(monkeypatch):
    _settings(monkeypatch, {})
    try:
        ar.set_engine('gpt')
    except ValueError:
        return
    raise AssertionError('unknown engine saved')


def test_preferred_model_from_env_only_when_never_picked(monkeypatch):
    vals = {}
    _settings(monkeypatch, vals)
    monkeypatch.setattr(config, 'MINIMAX_DIALOGUE_PREFERRED', 'MiniMax-M4')
    assert mms.dialogue_model() == 'MiniMax-M4'
    vals[mms.MODEL_SETTING] = 'm3'             # /testmode mm m3 wins
    assert mms.dialogue_model() == 'MiniMax-M3'
    vals[mms.MODEL_SETTING] = ''               # /testmode mm reset = the config model, not the env pick
    assert mms.dialogue_model() == ''
    monkeypatch.setattr(config, 'MINIMAX_DIALOGUE_PREFERRED', 'nonsense')
    vals.pop(mms.MODEL_SETTING)
    assert mms.dialogue_model() == ''


def _route(monkeypatch, *, calls_arli: bool):
    """Routed user; returns (arli call counter, MiniMax models asked) after one dialogue turn."""
    from services import llm_provider_service as lps

    called = {'arli': 0}
    models: list[str] = []

    async def _arli(*a, **k):
        called['arli'] += 1
        return 'arli text', True, None

    async def _create(*a, **k):
        models.append(k.get('model'))
        raise RuntimeError('stub')

    class _Completions:
        create = staticmethod(_create)

    class _Chat:
        completions = _Completions()

    class _Client:
        chat = _Chat()

    monkeypatch.setattr(ar, 'enabled_for', lambda tid: True)
    monkeypatch.setattr(ar, 'calls_arli', lambda: calls_arli)
    monkeypatch.setattr(ar, 'complete', _arli)
    monkeypatch.setattr(ar, 'note', lambda *a, **k: None)
    monkeypatch.setattr(lps, '_minimax', _Client())
    monkeypatch.setattr(mms, '_setting', lambda key: None)
    monkeypatch.setattr(config, 'MINIMAX_DIALOGUE_PREFERRED', 'MiniMax-M4')
    monkeypatch.setattr(lps, 'MINIMAX_DIALOGUE_MODEL', 'MiniMax-M3')

    def _run():
        try:
            return asyncio.run(lps.generate_text([{'role': 'user', 'content': 'привет'}],
                                                 max_tokens=300, purpose='dialogue'))
        except Exception as exc:   # both stub attempts fail -> RuntimeError; only the routing matters
            return exc

    res = contextvars.copy_context().run(_run)
    return called['arli'], models, res


def test_minimax_engine_skips_the_arli_call_and_asks_m4_then_m3(monkeypatch):
    arli, models, _ = _route(monkeypatch, calls_arli=False)
    assert arli == 0
    assert models[:1] == ['MiniMax-M4']
    assert 'MiniMax-M3' in models          # the retry falls back to the config model


def test_arli_engine_still_answers_from_arli(monkeypatch):
    arli, models, res = _route(monkeypatch, calls_arli=True)
    assert arli == 1 and models == []
    assert getattr(res, 'provider', None) == 'arliai'


def test_testmode_engine_command_is_wired():
    src = open('main.py', encoding='utf-8').read()
    i_engine = src.index("if _sub in ('engine', 'движок'):")
    i_key = src.index('await asyncio.to_thread(_ar.save_key, arg)')
    assert i_engine < i_key   # never saved as an Arli key
    assert 'calls_arli()' in open('services/llm_provider_service.py', encoding='utf-8').read()

"""V3.77.9: Arli AI (DeepSeek) test route for the owner only — /testmode, <think> clean-up, one request at a time."""
import asyncio
from pathlib import Path

import pytest

from services import arliai_route as ar
from services import llm_provider_service as llm
from services import spend_service

ROOT = Path(__file__).resolve().parent.parent
MAIN = (ROOT / 'main.py').read_text(encoding='utf-8')
CHAT = (ROOT / 'services/chat_service.py').read_text(encoding='utf-8')
ADMIN, USER = 7700101, 7700202


@pytest.fixture
def db(monkeypatch):
    from models.waifu_models import Base
    from services.db import engine
    Base.metadata.create_all(engine)
    ar._cache.clear()
    monkeypatch.setattr(ar, 'ADMIN_TELEGRAM_IDS', {ADMIN})
    monkeypatch.setattr(ar, 'ARLIAI_API_KEY', '')
    yield
    ar._cache.clear()


def test_testmode_key_is_saved_and_only_the_admin_is_routed(db):
    ar._set(ar.KEY_SETTING, '')
    ar._set(ar.FLAG_SETTING, '0')
    ar._set(ar.PROD_SETTING, '0')    # V3.93.0: prod users have their own switch (/testmode prod)
    assert not ar.enabled_for(ADMIN)
    ar.save_key('  test-key-123  ')
    ar._cache.clear()   # read back from the DB, as after a redeploy
    assert ar.api_key() == 'test-key-123' and ar.enabled()
    assert ar.enabled_for(ADMIN) and not ar.enabled_for(USER) and not ar.enabled_for(0)
    assert ar.toggle() is False and not ar.enabled_for(ADMIN)
    assert 'выключен' in ar.status_text()
    assert ar.toggle() is True and ar.model() in ar.status_text()   # V3.113.0: the duo model of the turn


def test_env_key_turns_it_on_by_default(db, monkeypatch):
    monkeypatch.setattr(ar, '_get', lambda k: None)
    monkeypatch.setattr(ar, 'ARLIAI_API_KEY', 'env-key')
    assert ar.enabled_for(ADMIN) and ar.enabled_for(USER)   # V3.93.0: every user on Arli by default


def test_generate_text_routes_admin_to_arli_and_users_to_prod(monkeypatch):
    calls = []

    async def fake_complete(messages, *, max_tokens=1000, stop=None):
        calls.append(max_tokens)
        return 'привет, я тут', True, None
    monkeypatch.setattr(ar, 'complete', fake_complete)
    monkeypatch.setattr(ar, 'enabled_for', lambda tid: tid == ADMIN)
    spend_service.set_spend_user(ADMIN)
    r = asyncio.run(llm.generate_text([{'role': 'user', 'content': 'хай'}], max_tokens=300))
    assert r.provider == 'arliai' and r.text == 'привет, я тут' and calls == [300]
    monkeypatch.setattr(llm, '_minimax', None)
    spend_service.set_spend_user(USER)
    with pytest.raises(RuntimeError):
        asyncio.run(llm.generate_text([{'role': 'user', 'content': 'хай'}], max_tokens=300))
    assert calls == [300]   # the ordinary user never touched Arli
    assert 'scene_summary' not in ar.PURPOSES and 'dialogue' in ar.PURPOSES   # aux helpers stay on prod
    spend_service.set_spend_user(0)


def test_arli_failure_falls_back_to_prod(monkeypatch):
    async def boom(*a, **k):
        raise RuntimeError('down')
    monkeypatch.setattr(ar, 'complete', boom)
    monkeypatch.setattr(ar, 'enabled_for', lambda tid: True)
    monkeypatch.setattr(llm, '_minimax', None)
    spend_service.set_spend_user(ADMIN)
    with pytest.raises(RuntimeError) as e:
        asyncio.run(llm.generate_text([{'role': 'user', 'content': 'хай'}], max_tokens=100))
    assert 'Arli AI' in str(e.value)
    spend_service.set_spend_user(0)


def test_think_blocks_are_cut_before_chat_and_tts():
    assert ar.strip_think('<think>план\nответа</think>Иди ко мне') == 'Иди ко мне'
    assert ar.strip_think('Ну привет <think>обрыв без конца') == 'Ну привет'
    assert ar.strip_think('рассуждаю…</think>да') == 'да'
    from services.live_psyche import voice_clean
    assert voice_clean('<think>x</think>*улыбаюсь* иди сюда') == 'улыбаюсь иди сюда'


class _Busy(Exception):
    status_code = 429


def test_one_request_at_a_time_and_429_overflows(monkeypatch):
    state = {'now': 0, 'max': 0, 'fails': 0, 'sent': None}

    class _Resp:
        class _C:
            finish_reason = 'stop'

            class message:
                content = '<think>hmm</think>ок'
        choices = [_C()]

    class _Comp:
        async def create(self, **kw):
            state['sent'] = kw
            state['now'] += 1
            state['max'] = max(state['max'], state['now'])
            await asyncio.sleep(0.01)
            state['now'] -= 1
            if state['fails']:
                state['fails'] -= 1
                raise _Busy()
            return _Resp()

    class _Client:
        chat = type('c', (), {'completions': _Comp()})()
    monkeypatch.setattr(ar, '_client', lambda key: _Client())
    monkeypatch.setattr(ar, 'api_key', lambda: 'k')
    monkeypatch.setattr(ar, 'RETRY_PAUSE', 0)
    monkeypatch.setattr(ar, '_lock', asyncio.Semaphore(1))
    monkeypatch.setattr(ar, 'ARLI_DUO', False)   # V3.113.0: the single-model set (duo: tests/test_v4130_qwen_duo.py)

    async def both():
        return await asyncio.gather(ar.complete([{'role': 'user', 'content': 'a'}]),
                                    ar.complete([{'role': 'user', 'content': 'b'}]))
    out = asyncio.run(both())
    assert [o[0] for o in out] == ['ок', 'ок'] and state['max'] == 1
    kw = state['sent']
    assert kw['max_tokens'] == 550 and kw['temperature'] == 0.85 and kw['top_p'] == 0.92 and kw['frequency_penalty'] == 0.25 and kw['presence_penalty'] == 0.15
    assert kw['model'] == 'GLM-4.6-Derestricted-v5' and 'provider' not in kw
    assert kw['extra_body'] == {'chat_template_kwargs': {'enable_thinking': False, 'thinking': False}}
    state['fails'] = 1     # V3.93.0: a 429 goes to the fallback at once, no retry inside the slot
    with pytest.raises(ar.ArliBusy):
        asyncio.run(ar.complete([{'role': 'user', 'content': 'c'}]))


def test_testmode_command_is_owner_only_and_hides_the_key():
    body = MAIN[MAIN.index("@dp.message(Command('testmode'))"):MAIN.index("@dp.message(Command('grant'))")]
    assert 'not in ADMIN_TELEGRAM_IDS' in body and 'message.delete()' in body and '_ar.save_key' in body
    assert 'Ключ Arli AI сохранён, тестовый режим' in body and '_ar.toggle' in body


def test_the_same_chat_pipeline_rides_on_arli():
    # memory 40 / 9000, scene digest, passive background vs active scene, live speech, TTS clean-up
    assert "os.getenv('LLM_HISTORY_TAIL_MESSAGES', '16')" in CHAT and "os.getenv('LLM_HISTORY_TAIL_CHARS', '3500')" in CHAT   # V3.112.0
    for marker in ('scene_memory.block(', '_lp.active_scene(', 'RU_SPEECH_BLOCK', 'voice_clean(', 'strip_emoji',
                   'draft_service.trigger_directive('):
        assert marker in CHAT, marker
    assert 'generate_text' in CHAT


def test_status_and_ping_report_the_real_result(monkeypatch):
    ar.LAST.clear()
    assert 'ещё не было' in ar.last_text()
    ar.note(False, 'NotFoundError: model not found', 'dialogue')
    assert 'ОШИБКА' in ar.last_text() and 'model not found' in ar.last_text() and 'MiniMax' in ar.last_text()
    monkeypatch.setattr(ar, 'api_key', lambda: 'k')

    async def bad(*a, **k):
        raise RuntimeError('401 invalid key')
    monkeypatch.setattr(ar, 'complete', bad)
    assert '401 invalid key' in asyncio.run(ar.ping())

    async def good(*a, **k):
        return 'привет', True, None
    monkeypatch.setattr(ar, 'complete', good)
    assert '«привет»' in asyncio.run(ar.ping()) and ar.LAST['ok']
    body = MAIN[MAIN.index("@dp.message(Command('testmode'))"):MAIN.index("@dp.message(Command('grant'))")]
    assert "'status'" in body and "'ping'" in body and '_ar.last_text()' in body


def test_testmode_model_switches_and_survives_a_redeploy(db, monkeypatch):
    monkeypatch.setattr(ar, 'ARLI_DUO', False)   # V3.113.0: /testmode model rules the single-model route
    ar._set(ar.MODEL_SETTING, '')
    assert ar.model() == 'GLM-4.6-Derestricted-v5'
    assert ar.set_model('deepseek-v4.1-flash-1017') == 'DeepSeek-V4.1-Flash-1017'
    ar._cache.clear()
    assert ar.model() == 'DeepSeek-V4.1-Flash-1017'
    ar.save_key('k')
    assert 'DeepSeek-V4.1-Flash-1017' in ar.status_text()
    ar.set_model('GLM-4.6-Derestricted-v5')
    assert ar.model() == 'GLM-4.6-Derestricted-v5'
    assert ar.EXTRA_BODY['chat_template_kwargs'] == {'enable_thinking': False, 'thinking': False}
    assert ar.MAX_TOKENS == 550 and ar.MAX_TOKENS_CAP == 650
    src = open('main.py', encoding='utf-8').read()
    assert "/testmode model <имя>" in src and '_ar.set_model' in src

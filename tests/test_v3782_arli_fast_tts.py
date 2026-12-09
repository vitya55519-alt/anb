"""V3.78.2: thinking off inside chat_template_kwargs only, text before the voice note on the owner's
test route, /testmode tts, split LLM / TTS timing in /testmode status and ping."""
import asyncio
from pathlib import Path
from types import SimpleNamespace

from services import arliai_route as ar

ROOT = Path(__file__).resolve().parents[1]
MAIN = (ROOT / 'main.py').read_text(encoding='utf-8')
INDEX = (ROOT / 'webapp' / 'index.html').read_text(encoding='utf-8')
ADMIN = 6237849550


def test_thinking_switch_lives_only_in_chat_template_kwargs():
    assert ar.EXTRA_BODY == {'chat_template_kwargs': {'enable_thinking': False, 'thinking': False}}
    assert 'enable_thinking' not in ar.EXTRA_BODY


def test_timing_line_splits_llm_and_tts(monkeypatch):
    monkeypatch.setattr(ar, 'tts_on', lambda: True)
    raw = SimpleNamespace(usage=SimpleNamespace(prompt_tokens=1650, completion_tokens=74))
    ar.note(True, 'dialogue, 120 знаков', 'dialogue', seconds=1.84, raw=raw)
    assert ar.timing_line() == 'LLM: 1.8 сек (tokens: 1650/74) | TTS: —'
    ar.note_tts(3.06)
    assert ar.timing_line() == 'LLM: 1.8 сек (tokens: 1650/74) | TTS: 3.1 сек'
    assert 'LLM: 1.8 сек' in ar.last_text()
    monkeypatch.setattr(ar, 'tts_on', lambda: False)
    assert ar.timing_line().endswith('TTS: выключен')


def test_ping_reports_tokens(monkeypatch):
    async def fake(messages, *, max_tokens=350, stop=None, thinking_off=True):
        return 'привет', True, SimpleNamespace(usage=SimpleNamespace(prompt_tokens=12, completion_tokens=3))
    monkeypatch.setattr(ar, 'complete', fake)
    monkeypatch.setattr(ar, 'api_key', lambda: 'k')
    monkeypatch.setattr(ar, 'tts_on', lambda: True)
    out = asyncio.run(ar.ping())
    assert '(tokens: 12/3, скрытые размышления: 0)' in out and 'TTS: включён' in out


def test_tts_toggle_mutes_only_the_owner_on_the_test_route(monkeypatch):
    store = {}
    monkeypatch.setattr(ar, '_get', lambda k: store.get(k))
    monkeypatch.setattr(ar, '_set', lambda k, v: store.__setitem__(k, v))
    monkeypatch.setattr(ar, 'enabled_for', lambda t: True)
    monkeypatch.setattr(ar, 'ADMIN_TELEGRAM_IDS', {ADMIN})
    assert ar.tts_on() and ar.tts_allowed_for(ADMIN)
    assert ar.toggle_tts() is False
    assert not ar.tts_allowed_for(ADMIN) and ar.tts_allowed_for(111)
    assert ar.toggle_tts() is True and ar.tts_allowed_for(ADMIN)


def test_testmode_tts_command_and_voice_after_text_wiring():
    body = MAIN[MAIN.index("@dp.message(Command('testmode'))"):MAIN.index("@dp.message(Command('grant'))")]
    assert "'tts'" in body and '_ar.toggle_tts' in body
    send = MAIN[MAIN.index("elif await asyncio.to_thread(_voice_after_text, telegram_id):"):]
    send = send[:send.index("payload.update(extra or {})")]
    assert "payload['voice_pending'] = True" in send and 'asyncio.create_task(_deferred_reply_voice(' in send
    assert "add_get('/webapp/api/chat/voice-wait', _webapp_api_chat_voice_wait)" in MAIN
    assert 'tts_allowed_for' in MAIN[MAIN.index('async def _webapp_reply_voice_url'):][:2500]
    assert 'followReplyVoice(j.message_id, chatId)' in INDEX and '/webapp/api/chat/voice-wait' in INDEX


def test_late_voice_joins_only_its_own_reply():
    from models.waifu_models import Base
    from services.db import engine
    Base.metadata.create_all(engine)
    from services import webapp_service as ws
    from services.memory_service import save_message
    from services.user_service import ensure_user
    uid = ensure_user(882001, 'A', language_code='ru')
    other = ensure_user(882002, 'B', language_code='ru')
    mid = save_message(uid, 'anna_01', 'assistant', 'ну привет')
    assert ws.reply_voice_url(uid, mid) is None
    assert not ws.attach_reply_voice(other, 'anna_01', mid, '/webapp/media/x.ogg')
    assert ws.attach_reply_voice(uid, 'anna_01', mid, '/webapp/media/a.ogg')
    assert ws.reply_voice_url(uid, mid) == '/webapp/media/a.ogg'
    assert ws.reply_voice_url(other, mid) is None


def test_timeout_is_short_and_ping_compares_with_and_without_the_switch(monkeypatch):
    assert ar.TIMEOUT_SECONDS <= 30
    sent = []

    async def fake(messages, *, max_tokens=350, stop=None, thinking_off=True):
        sent.append(thinking_off)
        if thinking_off:
            raise TimeoutError('Request timed out.')
        return 'привет', True, SimpleNamespace(usage=SimpleNamespace(prompt_tokens=9, completion_tokens=2),
                                               choices=[SimpleNamespace(message=SimpleNamespace(content='привет'))])
    monkeypatch.setattr(ar, 'complete', fake)
    monkeypatch.setattr(ar, 'api_key', lambda: 'k')
    monkeypatch.setattr(ar, 'tts_on', lambda: True)
    out = asyncio.run(ar.ping())
    assert sent == [True, False]
    assert '[thinking выключен] нет ответа' in out and '[без флага thinking] LLM:' in out


def test_reasoning_tokens_are_read_from_usage():
    raw = SimpleNamespace(usage=SimpleNamespace(prompt_tokens=1, completion_tokens=300,
                                                completion_tokens_details=SimpleNamespace(reasoning_tokens=280)))
    assert ar.reasoning_of(raw) == 280


def test_voice_wait_reports_done_when_task_ended_without_voice():
    import main as m
    m._DEFERRED_VOICE_STATE.clear()
    assert m._deferred_voice_done(777) is False
    m._DEFERRED_VOICE_STATE[777] = 'pending'
    assert m._deferred_voice_done(777) is False
    m._DEFERRED_VOICE_STATE[777] = 'none'
    assert m._deferred_voice_done(777) is True
    src = open('webapp/index.html', encoding='utf-8').read()
    assert 'if (j && j.done) return;' in src

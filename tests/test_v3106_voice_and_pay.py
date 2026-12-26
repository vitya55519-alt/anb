"""V3.106.0 — a human voice, free voice taste, Stars first abroad, «без автопродления»."""
import ast
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

from models.app_models import Base, ProductEvent, User
from services import voice_humanize as vh
from services import voice_taste as vt
from services.db import SessionLocal, engine

ROOT = Path(__file__).resolve().parents[1]
MAIN = (ROOT / 'main.py').read_text(encoding='utf-8')
HTML = (ROOT / 'webapp' / 'index.html').read_text(encoding='utf-8')
VOICE = (ROOT / 'services' / 'voice_service.py').read_text(encoding='utf-8')


def test_laughs_sighs_and_soft_lines():
    s = vh.to_speech('ахаха, ну ты даёшь))) я тебя жду 😘', 'anna_01')
    assert s.startswith('[laugh]') and '[giggle]' in s and '😘' not in s and ')' not in s
    s = vh.to_speech('ммм… я так скучаю по тебе 🥺', 'anna_01')
    assert s.startswith('<soft>') and '[breath] ммм' in s and '[sigh]' in s
    assert vh.to_speech('*шепчу на ушко* иди ко мне', 'eva_01') == '<whisper>иди ко мне</whisper>'
    assert vh.to_speech('посмотри https://x.y и @bot', 'eva_01') == 'посмотри и'


def test_at_most_three_tags_and_clean_fallback():
    s = vh.to_speech('хаха))) 😂 😏 🥺 ммм… ну…', 'eva_01')
    assert s.count('[') <= vh.MAX_TAGS
    assert '[' not in vh.strip_tags(s) and '<' not in vh.strip_tags(s)
    assert vh.strip_tags('[laugh], ну ты даёшь [giggle] я жду') == 'ну ты даёшь я жду'


def test_tags_only_for_grok(monkeypatch):
    synth = next(n for n in ast.parse(VOICE).body
                 if isinstance(n, ast.AsyncFunctionDef) and n.name == 'synthesize_bytes')
    source = ast.get_source_segment(VOICE, synth)
    assert 'spoken = voice_humanize.to_speech(text, character_id)' in source
    assert '_tts_grok(spoken or text, character_id)' in source and 'text = plain' in source
    functions = {n.name: n for n in ast.parse(MAIN).body
                 if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    # The three automatic-voice paths still clean text before synthesis.
    for name in ('_send_voice_note', '_webapp_reply_voice_url', '_webapp_media_voice'):
        body = ast.get_source_segment(MAIN, functions[name])
        assert body.index('clean = _tts_text(text)') < body.index('synthesize_bytes(clean,')
    # Tap-to-speak now selects/cleans the stored MESSAGE on the server, rather
    # than passing arbitrary client text through a fourth _tts_text call.
    tap = ast.get_source_segment(MAIN, functions['_webapp_api_chat_speak'])
    assert 'voices.reserve, telegram_id, character_id, message_id, part=part' in tap
    assert "reservation['text'], reservation['voice_style']" in tap
    scope = {}
    exec(compile(ast.Module(body=[functions['_tts_text']], type_ignores=[]),
                 str(ROOT / 'main.py'), 'exec'), scope)
    from services import message_voice_service as voices
    visible = 'ахаха))) я жду \U0001f618'
    message = SimpleNamespace(content='THOUGHT: private\nMESSAGE: ' + visible,
                              character_id='anna_01')
    for enabled, expected in ((True, visible), (False, 'ахаха))) я жду')):
        monkeypatch.setattr(vh, 'ENABLED', enabled)
        assert scope['_tts_text'](visible).strip() == expected
        text, speaker = voices._source_part(123456789, message, 0)
        assert text.strip() == expected and speaker == 'anna_01'
        assert 'private' not in text and 'THOUGHT:' not in text


def _user():
    Base.metadata.create_all(engine)
    with SessionLocal() as s:
        u = User(telegram_id=str(int(datetime.now().timestamp() * 1e6) % 10 ** 12), name='t')
        s.add(u); s.commit()
        return u.id, int(u.telegram_id)


def test_voice_taste_two_free_then_one_offer_a_day():
    uid, tg = _user()
    line = 'привет, я так рада, что ты написал мне сегодня'
    assert vt.decide(tg, line, 1) == ''  # not on his very first message
    assert vt.decide(tg, 'ок', 3) == ''  # too short to be worth a voice
    assert vt.decide(tg, line, 2) == 'voice'
    vt.mark_sent(tg, 'anna_01')
    assert vt.decide(tg, line, 3) == 'voice'
    vt.mark_sent(tg, 'anna_01')
    assert vt.decide(tg, line, 4) == 'offer'
    assert vt.decide(tg, line, 5) == ''  # once a day
    with SessionLocal() as s:
        assert s.query(ProductEvent).filter(ProductEvent.user_id == uid,
                                            ProductEvent.event_name == vt.SENT).count() == 2


def test_wiring_app_and_pay_sheet():
    assert 'voice_taste.decide(telegram_id, text, mine)' in MAIN and "payload['voice_offer'] = True" in MAIN
    assert 'j.voice_offer' in HTML and "quickBuy('voice')" in HTML
    assert "if (LANG !== 'ru') {\n    rows.push(starsRow);" in HTML
    assert 'Apple Pay / Google Pay' in HTML
    assert 'Разовый платёж · без автопродления' in HTML and 'One-time payment · no auto-renewal' in HTML
    assert 'id="payNote"' in HTML
    assert 'разовый платёж, без автопродления' in MAIN


def test_free_text_has_an_account_ceiling():
    # V3.166.2 (owner): the free tier is capped again — one number for the whole
    # account, in both modes and on both platforms, and the legal text prints the
    # same one the wall enforces (the old «с 4-го дня — 10» second tier is gone).
    from config import CHAT_MSGS_PER_DAY, FREE_MESSAGES_PER_DAY
    from services.access_service import can_send_message
    assert FREE_MESSAGES_PER_DAY == CHAT_MSGS_PER_DAY and CHAT_MSGS_PER_DAY > 0
    assert can_send_message(123456789)
    from services import legal_service
    src = (ROOT / 'services' / 'legal_service.py').read_text(encoding='utf-8') if 'ROOT' in globals() else ''
    assert 'FREE_MESSAGES_PER_DAY_LATE' not in (src or open(legal_service.__file__, encoding='utf-8').read())


def test_gemini38_is_first_voice_with_its_own_tags():
    from services import voice_humanize as vh
    t, style = vh.for_gemini(vh.to_speech('ахаха, ну ты даёшь))) я тебя жду 😘'))
    assert '<laugh>' in t and '[' not in t and style == 'vocal_smile'
    t, style = vh.for_gemini(vh.to_speech('*шепчу* иди ко мне…'))
    assert style == 'whisper' and '<whisper>' not in t and '<short pause>' in t
    t, style = vh.for_gemini('<soft>я скучала [sigh] очень</soft>')
    assert t == 'я скучала <sigh> очень' and style == 'empathetic'
    src = open(vh.__file__.replace('voice_humanize', 'voice_service'), encoding='utf-8').read()
    assert src.index('_tts_spicy_gemini(spoken or text') < src.index('_tts_grok(spoken or text')
    # V3.116.18: her own voice unless he picked a «🎭 Роль» (services/role_voice.py)
    assert "voice_id = gemini_voice_for(character_id)" in src and "'voice_id': voice_id" in src and 'tempo=1.0' in src
    from config import SPICY_GEMINI_TTS_MODEL
    assert SPICY_GEMINI_TTS_MODEL == 'google/gemini-3.8-flash-tts/text-to-speech'


def test_gemini38_request_shape(monkeypatch):
    import asyncio
    from services import spend_service, spicy_jobs
    from services import voice_service as vs
    sent = []

    async def fake_run(model, block, *, timeout, first_wait=3.0):
        sent.append((model, dict(block)))
        return b'RIFFwav', 'audio/wav', 0.0016

    async def fake_opus(wav, tempo=None):
        assert tempo == 1.0
        return b'OggS' + wav

    monkeypatch.setattr(vs, 'SPICY_GEMINI_TTS_ENABLED', True)
    monkeypatch.setattr(vs, 'SPICYAPI_KEY', 'k')
    monkeypatch.setattr(spicy_jobs, 'run', fake_run)
    monkeypatch.setattr(vs, '_convert_wav_to_opus', fake_opus)
    monkeypatch.setattr(spend_service, 'record_image_spend', lambda *a, **k: None)
    out = asyncio.run(vs.synthesize_bytes('ахах, ну ты даёшь))) я тебя жду', character_id='anna_01'))
    assert out == b'OggSRIFFwav'
    model, block = sent[0]
    assert model == 'google/gemini-3.8-flash-tts/text-to-speech'
    assert block['voice_id'] == 'Leda' and '<laugh>' in block['text'] and block['style'] == 'vocal_smile'
    # V3.116.90: the model read free-text directions aloud — none are sent any more
    assert set(block) == {'text', 'voice_id', 'style'}

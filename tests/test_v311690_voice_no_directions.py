"""V3.116.90: «в начале озвучен промпт» — Gemini TTS read the delivery notes aloud.
Only her words go to the model: a voice and a fixed `style`, never free text."""
import asyncio
import contextvars
import struct

import services.role_voice as rv
import services.voice_service as vs
from services import spend_service, spicy_jobs

ALLOWED = {'text', 'voice_id', 'style'}
STYLES = {'whisper', 'empathetic', 'vocal_smile'}


def _say(monkeypatch, line, character_id='anna_01', mood=None, role=''):
    seen = {}

    async def fake_run(model, block, timeout, first_wait):
        seen.update(block)
        return b'RIFF', 'audio/wav', 0.0

    async def fake_opus(wav, tempo=None):
        return b'OGG'
    monkeypatch.setattr(spicy_jobs, 'run', fake_run)
    monkeypatch.setattr(vs, '_convert_wav_to_opus', fake_opus)
    monkeypatch.setattr(spend_service, 'record_image_spend', lambda *a, **k: None)

    def go():
        rv.FORCE.set(role)
        return asyncio.run(vs._tts_spicy_gemini(line, character_id, mood=mood))
    assert contextvars.copy_context().run(go) == b'OGG'
    return seen


def test_only_her_words_reach_the_model(monkeypatch):
    for line, kw in (('Привет, как прошёл твой день?', {}),
                     ('Я уже в постели', {'mood': 'evening'}),
                     ('Доброе утро', {'mood': 'morning'}),
                     ('Иди ко мне', {'role': 'magnet'}),
                     ('Hola, te echo de menos', {})):
        block = _say(monkeypatch, line, **kw)
        assert set(block) <= ALLOWED, block
        assert block['text'] == line
        assert block.get('style', 'whisper') in STYLES


def test_style_comes_from_line_then_mood_then_role(monkeypatch):
    assert 'style' not in _say(monkeypatch, 'Привет')
    assert _say(monkeypatch, 'Привет', mood='evening')['style'] == 'empathetic'
    assert _say(monkeypatch, 'Привет', role='magnet')['style'] == 'vocal_smile'
    assert _say(monkeypatch, 'Привет', role='slave')['style'] == 'whisper'
    assert _say(monkeypatch, '<whisper>Привет</whisper>', mood='evening', role='magnet')['style'] == 'whisper'
    assert 'style' not in _say(monkeypatch, 'Привет', role='boss')


def test_wav_seconds_for_the_log():
    pcm = b'\x00\x00' * 24000 * 3
    head = b'RIFF' + struct.pack('<I', 36 + len(pcm)) + b'WAVEfmt ' + struct.pack(
        '<IHHIIHH', 16, 1, 1, 24000, 48000, 2, 16) + b'data' + struct.pack('<I', len(pcm))
    assert vs._wav_seconds(head + pcm) == 3.0
    assert vs._wav_seconds(b'junk') == 0.0

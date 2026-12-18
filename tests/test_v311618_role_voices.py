"""V3.116.18: «🎭 Роль» — fifteen new characters and a soft SpicyAPI voice for every character."""
import asyncio
import contextvars
import pathlib

from services import char_voice as cv, personality_engine as pe, role_voice as rv, voice_service as vs

ROOT = pathlib.Path(__file__).resolve().parent.parent
MAIN = (ROOT / 'main.py').read_text(encoding='utf-8')
HTML = (ROOT / 'webapp' / 'index.html').read_text(encoding='utf-8')
NEW = ['maid', 'taxi', 'sergeant', 'security', 'realtor', 'tattoo', 'still_waters', 'real', 'housewife50', 'cosplay',
       'moody', 'voyeur', 'admirer']
NEW_VULGAR = ['feet', 'anal']


def test_fifteen_new_characters():
    for vid in NEW:
        assert vid in cv.SEXY and '«Без цензуры»' in cv.VOICES[vid][3]
    for vid in NEW_VULGAR:
        assert vid in cv.VULGAR and 'мат' in cv.VOICES[vid][3].split('«Без цензуры»')[1]
    titles = {cv.VOICES[v][1] for v in NEW + NEW_VULGAR}
    assert {'Горничная', 'Таксистка', 'Королева ножек', 'Любительница анала', 'Тайная поклонница'} <= titles
    assert len(cv.options()) == 78   # V3.116.35: +«Все к ней пристают»


def test_new_characters_stay_adult_and_consensual():
    for vid in NEW + NEW_VULGAR:
        card = cv.VOICES[vid][3].lower()
        for bad in ('школ', 'студент', 'несовершен', 'подрост', 'дочь', 'сестр'):
            assert bad not in card, (vid, bad)
    for vid in ('sergeant', 'security', 'voyeur', 'anal'):
        assert 'соглас' in cv.VOICES[vid][3]


def test_every_character_has_an_archetype_and_a_soft_voice():
    soft = {'Achernar', 'Despina', 'Sulafat', 'Vindemiatrix', 'Gacrux', 'Aoede', 'Callirrhoe', 'Kore', 'Laomedeia',
            'Leda'}
    assert {v for v, _m in rv.FAMILIES.values()} <= set(vs.GEMINI_FEMALE_VOICES) | {'Gacrux', 'Vindemiatrix'}
    assert {v for v, _m in rv.FAMILIES.values()} == soft
    for vid in cv.VOICES:
        assert vid in pe.VOICE_ARCH, vid
        assert rv.family(vid) in rv.FAMILIES, vid
        voice, manner = rv.profile(vid)
        assert voice in soft and manner
    assert set(rv.VOICE_FAMILY) == set(cv.VOICES)
    assert rv.profile('nope') is None and rv.family('') == ''
    for _v, manner in rv.FAMILIES.values():
        assert 'shout' not in manner.replace('never shouting', '')


def test_picked_role_drives_her_voice_note():
    assert rv.picked_for(0, 'anna_01') == ''
    from services.db import SessionLocal
    from services.user_service import ensure_user
    from models.relationship_models import UserCharacterRelationship as R
    tg = 99011818
    uid = ensure_user(tg, '')
    with SessionLocal() as s:
        s.add(R(user_id=uid, character_id='anna_01', path_axis=0.0, persona_style='v_maid'))
        s.commit()
    assert rv.picked_for(tg, 'anna_01') == 'maid'
    assert rv.picked_for(tg, 'alena_01') == ''

    def turn():
        from services import spend_service
        spend_service.set_spend_user(tg)
        return rv.current('anna_01'), rv.current('alena_01')
    assert contextvars.copy_context().run(turn) == ('maid', '')

    def forced():
        rv.FORCE.set('dom')
        return rv.current('anna_01')
    assert contextvars.copy_context().run(forced) == 'dom'


def test_tts_block_uses_the_role_voice(monkeypatch):
    seen = {}

    async def fake_run(model, block, timeout, first_wait):
        seen.update(block)
        return b'RIFF', 'audio/wav', 0.0

    async def fake_opus(wav, tempo=None):
        return b'OGG'
    from services import spicy_jobs
    monkeypatch.setattr(spicy_jobs, 'run', fake_run)
    monkeypatch.setattr(vs, '_convert_wav_to_opus', fake_opus)

    def go(force):
        rv.FORCE.set(force)
        return asyncio.run(vs._tts_spicy_gemini('Привет, иди ко мне', 'anna_01'))
    assert contextvars.copy_context().run(go, 'stepmom') == b'OGG'
    assert seen['voice_id'] == 'Gacrux' and 'mature woman' in seen['instructions']
    seen.clear()
    contextvars.copy_context().run(go, '')
    assert seen['voice_id'] == vs.gemini_voice_for('anna_01')


def test_sample_is_cached_per_family(monkeypatch):
    calls = []

    async def fake_synth(text, voice=None, character_id=None, mood=None):
        calls.append(rv.FORCE.get())
        return b'OGG-' + rv.FORCE.get().encode()
    monkeypatch.setattr(vs, 'synthesize_bytes', fake_synth)
    rv._SAMPLES.clear()

    async def go():
        a = await rv.sample('maid', 'ru')          # whisper
        b = await rv.sample('masseuse', 'ru')      # whisper too: cached
        c = await rv.sample('dom', 'ru')           # command
        return a, b, c
    a, b, c = asyncio.run(go())
    assert a == b == b'OGG-maid' and c == b'OGG-dom' and calls == ['maid', 'dom']
    assert rv.FORCE.get() == ''
    rv._SAMPLES.clear()


def test_sample_endpoint_and_picker_button():
    assert "add_get('/webapp/api/chat/voice_sample', _webapp_api_chat_voice_sample)" in MAIN
    assert "content_type='audio/ogg'" in MAIN and '_ROLE_SAMPLE_LOCK' in MAIN
    assert 'class="vsmp"' in HTML and '/webapp/api/chat/voice_sample?init_data=' in HTML
    assert 'ev.stopPropagation()' in HTML

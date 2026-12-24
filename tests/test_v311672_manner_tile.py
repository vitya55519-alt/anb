"""V3.116.72 (owner): «Галерею убрать, а добавить туда характер общения — из роли перенести в отдельную кнопку».

The heroine card's 2×2 tiles: «🎭 Роль · 100 🍑», «📖 Миры и сюжеты», «💋 Её нрав» (was «🖼️ Галерея»), «❤️ Близость».
«💋 Её нрав» opens its own sheet with the manner list (#charVoice, 🔊 samples); «🎭 Роль» keeps the status, the
завязки, the third person and the arc. The photo gallery is still in «Профиль».
"""
import json
import re
from pathlib import Path

HTML = (Path(__file__).resolve().parents[1] / 'webapp' / 'index.html').read_text(encoding='utf-8')


def _block(el_id: str) -> str:
    """The one-line card block with this id (they are written on a single line)."""
    i = HTML.index(f'id="{el_id}"')
    return HTML[HTML.rindex('<div', 0, i):HTML.index('\n', i)]


def _fn(name: str) -> str:
    i = HTML.index(f'function {name}(')
    return HTML[i:HTML.index('\n}\n', i)]


def test_the_gallery_tile_gave_its_place_to_the_manner_tile():
    tiles = HTML[HTML.index('id="charTiles"'):HTML.index('</div>', HTML.index('id="charTiles"'))]
    assert re.findall(r'id="(tile\w+)"', tiles) == ['tileRole', 'tileStory', 'tileManner', 'tileIntim']
    assert 'tileGallery' not in HTML and "'🖼️ Галерея'" not in HTML   # only the comments remember it
    assert "set('tileManner', ru ? '💋 Её нрав' : tx('💋 Her vibe'))" in HTML
    assert "getElementById('tileManner').addEventListener('click', openMannerSheet)" in HTML


def test_the_gallery_is_still_in_the_profile():
    assert 'id="menuGal"' in HTML and "mg.addEventListener('click', openGallery)" in HTML
    assert 'function openGallery()' in HTML


def test_the_manner_list_left_the_role_block_for_its_own_sheet():
    marital = _block('charMarital')
    assert 'charVoice' not in marital and 'Характер в общении' not in marital
    for i in ('charMaritalChips', 'charSubs', 'charNpc', 'charArc'):   # the role keeps the rest
        assert f'id="{i}"' in marital, i
    assert 'id="charVoice"' in _block('charManner')
    assert HTML.count('id="charVoice"') == 1
    assert "mannerSlot: ['charManner']" in HTML
    sheet = HTML[HTML.index('id="mannerSheet"'):HTML.index('</div></div>', HTML.index('id="mannerSheet"'))]
    for i in ('mannerTitle', 'mannerSub', 'mannerSlot', 'mannerClose'):
        assert f'id="{i}"' in sheet, i
    # loadVoice() still fills it and keeps the 🔊 samples and the price
    lv = _fn('loadVoice')
    assert "getElementById('charVoice')" in lv and 'voice_sample' in lv and "shopGate('peaches')" in lv


def test_the_sheets_texts():
    ms = _fn('openMannerSheet')
    assert "'💋 Её нрав' : tx('💋 Her vibe')" in ms
    assert 'Смена — 100 🍑, вернуть её собственный — бесплатно' in ms and '🔊' in ms
    assert "cardSheet('mannerSheet', true)" in ms
    rs = _fn('openRoleSheet')
    assert 'Характер общения' not in rs and 'Смена характера' not in rs
    assert 'Семейное положение, табу-сценарий и участие третьего лица' in rs
    assert "['roleSheet', 'mannerSheet', 'storySheet', 'intimSheet'].forEach" in HTML
    assert "getElementById('mannerClose').addEventListener('click', () => cardSheet('mannerSheet', false))" in HTML


def test_the_price_on_the_sheet_is_the_real_one():
    from config import ROLE_CHANGE_PEACHES
    assert f'Смена — {ROLE_CHANGE_PEACHES} 🍑' in _fn('openMannerSheet')


def test_new_english_lines_read_in_every_language():
    i = HTML.index('const TXK = ')
    keys = json.loads(HTML[i + 12:HTML.index(';\n', i)])
    j = HTML.index('const TXV = ')
    vals = json.loads(HTML[j + 12:HTML.index(';\n', j)])
    assert set(vals) == {'es', 'it', 'fr', 'zh', 'ja', 'bn'}
    used = [k for k in ('💋 Her vibe', 'her card in the catalogue → «💋 Her vibe»')
            ] + [m for m in re.findall(r"tx\('((?:[^'\\]|\\.)*)'\)", _fn('openMannerSheet') + _fn('openRoleSheet'))]
    for k in used:
        assert k in keys, k
        n = keys.index(k)
        for lang, arr in vals.items():
            assert len(arr) == len(keys) and arr[n] and not re.search('[А-Яа-яЁё]', arr[n]), (lang, k)
    for gone in ('🖼️ Gallery', 'her card in the catalogue → «🎭 Role» → «🎭 Manner»'):
        assert gone not in keys


# ── the manner handler no longer swallows the Mini App voice messages ─────────────────────────────────────────

MAIN = (Path(__file__).resolve().parents[1] / 'main.py').read_text(encoding='utf-8')


def test_one_name_one_handler_voice_messages_and_manner_apart():
    # V3.103.0 named the manner handler _webapp_api_chat_voice — the name of the V3.57 voice message handler —
    # so the later def replaced it: a mic message got no answer and reset the manner he paid for.
    assert MAIN.count('async def _webapp_api_chat_voice(') == 1
    assert MAIN.count('async def _webapp_api_chat_manner(') == 1
    voice = MAIN[MAIN.index('async def _webapp_api_chat_voice('):MAIN.index('async def _webapp_api_chat_voice(') + 3000]
    assert 'transcribe(' in voice and '_webapp_chat_gate' in voice
    assert "if not audio_b64 and 'voice' in body:" in voice      # a pick from an app opened before the update
    assert MAIN.count("app.router.add_post('/webapp/api/chat/voice',") == 1
    assert "app.router.add_post('/webapp/api/chat/voice', _webapp_api_chat_voice)" in MAIN
    for r in ("app.router.add_get('/webapp/api/chat/manner', _webapp_api_chat_manner)",
              "app.router.add_post('/webapp/api/chat/manner', _webapp_api_chat_manner)",
              "app.router.add_get('/webapp/api/chat/voice', _webapp_api_chat_manner)"):
        assert r in MAIN, r
    # the app: the manner list/pick on its own path, the mic still posts the recording to /chat/voice
    assert "'/webapp/api/chat/manner?init_data='" in _fn('loadVoice')
    assert "'/webapp/api/chat/voice?init_data='" in HTML and 'audio: b64' in HTML


def test_manner_names_read_in_every_language():
    from services import char_voice as cv, content_i18n as ci
    assert "'/webapp/api/chat/manner'" in MAIN[MAIN.index('_I18N_EXACT = '):MAIN.index('_I18N_PREFIX = ')]
    payload = {'ok': True, 'options': cv.options(), 'current': 'v_ice', 'own': 'v_ice', 'price': 100}
    for lang in ('en', 'es', 'it', 'fr', 'zh', 'ja', 'bn'):
        out, misses = ci.translate_payload(payload, lang)
        assert not misses, (lang, misses[:3])
        assert out['current'] == 'v_ice' and [o['id'] for o in out['options']] == [o['id'] for o in payload['options']]
        for o in out['options']:
            assert o['title'] and not re.search('[А-Яа-яЁё]', o['title']), (lang, o)

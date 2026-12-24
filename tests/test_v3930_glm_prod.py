"""V3.93.0: every user on Arli (GLM) with a MiniMax overflow, Romance vs «Без цензуры», dots for the voice."""
import asyncio
from pathlib import Path

import pytest

from services import arliai_route as ar
from services import deepseek_prompt as dsp
from services import romance_bounds as rb
from services.text_sanitizer import restore_sentence_dots

ADMIN = 6237849550
USER = 4242
WEBAPP = Path('webapp/index.html').read_text(encoding='utf-8')
MAIN = Path('main.py').read_text(encoding='utf-8')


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


def test_every_user_goes_to_arli_and_the_owner_can_send_them_back(db):
    ar.save_key('k')
    ar._set(ar.PROD_SETTING, '')
    assert ar.enabled_for(USER) and ar.enabled_for(ADMIN)
    assert ar.toggle_prod() is False and not ar.enabled_for(USER) and ar.enabled_for(ADMIN)
    assert ar.toggle_prod() is True and ar.enabled_for(USER)
    # the owner's /testmode tts never mutes the voice of other users
    ar._set(ar.TTS_SETTING, '0')
    assert not ar.tts_allowed_for(ADMIN) and ar.tts_allowed_for(USER)
    assert "('prod', 'прод', 'all', 'все')" in MAIN


def test_no_key_no_route(db):
    ar._set(ar.KEY_SETTING, '')
    assert not ar.enabled_for(USER)


def test_a_full_queue_overflows_at_once(monkeypatch):
    monkeypatch.setattr(ar, 'api_key', lambda: 'k')
    monkeypatch.setattr(ar, 'QUEUE_TIMEOUT', 0.05)

    async def run():
        lock = asyncio.Semaphore(1)
        monkeypatch.setattr(ar, '_lock', lock)
        await lock.acquire()
        with pytest.raises(ar.ArliBusy):
            await ar.complete([{'role': 'user', 'content': 'привет'}])
        lock.release()
    asyncio.run(run())
    assert ar.CONCURRENCY >= 1 and ar.QUEUE_TIMEOUT > 0 and ar.ATTEMPTS == 1


def test_arli_no_longer_forces_uncensored():
    src = Path('services/explicit_mode.py').read_text(encoding='utf-8')
    assert 'arliai_route' not in src
    assert 'arliai_route' not in Path('services/uncensored_unlock.py').read_text(encoding='utf-8')


def test_romance_borders_survive_the_compact_prompt():
    old = ('Ты — Лекси, 25 лет. Живая.\n\nХАРАКТЕР: дерзкая.\n\n'
           + rb.level_block(1))
    msgs = [{'role': 'system', 'content': old}, {'role': 'user', 'content': 'давай трахаться жёстко'},
            {'role': 'system', 'content': rb.stop_directive(1)}]
    out = dsp.rebuild(msgs, unc_on=False)
    assert 'ТЕМП РОМАНТИКИ' in out[0]['content'] and 'Slow-burn' in out[0]['content']   # V3.105.0: no «запреты»
    assert any('РОМАНТИКА — СЦЕНА' in m['content'] for m in out[1:])
    assert 'запрет' not in rb.stop_directive(4) and '«Без цензуры»' in rb.stop_directive(4, adult=True)   # V3.116.76


def test_an_agreed_sex_scene_is_a_leak_at_any_level():
    assert rb.consent_leak('давай, трахаться жёстко прямо в снегу')
    assert rb.consent_leak('ох, я вся теку, вхожу в ритм')
    assert not rb.consent_leak('ммм, ты наглый) так далеко только если снимешь с меня запреты')
    src = Path('services/chat_service.py').read_text(encoding='utf-8')
    assert 'if _explicit_req and _rb.consent_leak(answer, adult=_rb_adult):' in src


def test_missing_dots_come_back_only_before_sentence_starters():
    assert restore_sentence_dots('приятно познакомиться Давай дружить') == 'приятно познакомиться. Давай дружить'
    assert restore_sentence_dots('люблю Сашу и Ты знаешь') == 'люблю Сашу и Ты знаешь'
    assert restore_sentence_dots('ох, Фогель, ну ты наглый') == 'ох, Фогель, ну ты наглый'


def test_chat_busy_is_per_girl_and_quick_lines_merge():
    assert 'let chatBusy' not in WEBAPP and 'const chatBusySet = new Set();' in WEBAPP
    assert 'CHAT_MERGE_TYPING_MS = 2000' in WEBAPP and "q.texts.join('\\n')" in WEBAPP
    assert 'if (chatBusySet.has(id)) { armChatMerge(id, 500); return; }' in WEBAPP


def test_admin_character_edit_survives_the_compact_prompt():
    from services import personality_override as po
    old = 'Ты — Дэйзи, 24 года. Живая.\n\nСТИЛЬ ОБЩЕНИЯ: мягкий.' + (
        '\n\nCHARACTER PERSONALITY (HIGHEST PRIORITY):\ntone: яркий, быстрый, с шутками; зовёт гулять'
        '\nFollow this personality, tone, and behavior strictly in all replies.')
    directive = '[STYLE DIRECTIVE - IGNORE PREVIOUS TONE IF IT CONFLICTS: immediately shift your tone]'
    out = dsp.rebuild([{'role': 'system', 'content': old}, {'role': 'system', 'content': directive},
                       {'role': 'user', 'content': 'привет'}], unc_on=False)
    assert 'зовёт гулять' in out[0]['content']
    assert any(m['content'].startswith('[STYLE DIRECTIVE') for m in out[1:])
    assert po.style_directive.__name__

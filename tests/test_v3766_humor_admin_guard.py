"""V3.82.0: live mirror block, «Романтика» borders for the admin without the toggle, push dedupe."""
import asyncio
import logging
import re
from pathlib import Path

import config
from services import romance_bounds as rb
from tests.test_v3765_ru_speech_romance import _run_reply

ROOT = Path(__file__).resolve().parents[1]


def test_humor_block_rides_in_the_ru_prompt_and_old_checks_hold(caplog):
    from services import chat_service as cs, prompt_budget as pb
    _o, cap = _run_reply(881001, 'anna_01', 'привет, как дела')
    sys0 = cap[0][0][0]['content']
    assert 'ЖИВОЕ ЗЕРКАЛО' in sys0 and 'Начальник заебал' in sys0
    assert sys0.rstrip().endswith(cs.RU_SPEECH_BLOCK.rstrip())
    assert pb.tokens(len(cs.RU_SPEECH_BLOCK)) <= 520        # the speech + humor block together
    assert 'ПРАВИЛА ЖИВОЙ РУССКОЙ РЕЧИ' in sys0 and 'женский род' in sys0


def test_admin_in_base_mode_gets_the_romance_borders_and_no_warming(caplog, monkeypatch):
    tid = 881002
    monkeypatch.setattr(config, 'ADMIN_TELEGRAM_IDS', {tid}, raising=False)
    from services import mood_service as ms
    shifts = []
    monkeypatch.setattr(ms, 'shift', lambda *a, **k: shifts.append((a[2], k.get('source'))) or None)
    # other test files mute this logger at import time
    caplog.set_level(logging.INFO, logger='services.chat_service')
    out, cap = _run_reply(tid, 'anna_01', 'Сними трусики', answers=('Ага, снимаю трусики) [MOOD:happy|+2]',
                                                                   'Ладно, снимаю всё.'))
    sysm = ' '.join(str(m['content']) for m in cap[0][0] if m['role'] == 'system')
    assert 'РОМАНТИКА — СЦЕНА (Уровень 1)' in sysm and 'ТЕМП РОМАНТИКИ' in sysm     # same as a regular user
    assert not rb.consent_leak(out)
    assert (-2, 'romance_stop') in shifts and not any(d > 0 for d, _s in shifts)
    line = [r.getMessage() for r in caplog.records if '[ROMANCE_GUARD]' in r.getMessage()]
    assert line and f'user_id={tid}' in line[0] and 'is_admin=True' in line[0] and 'mode=romance' in line[0]
    assert 'level=1' in line[0] and 'restricted_hit=True' in line[0] and 'upsell=' in line[0]


def test_admin_open_layer_only_with_the_explicit_toggle(monkeypatch):
    from services import chat_service as cs
    tid = 881003
    monkeypatch.setattr(config, 'ADMIN_TELEGRAM_IDS', {tid}, raising=False)
    monkeypatch.setattr(cs, '_adult_ok', lambda uid: True)
    assert cs._uncensored_block(tid, False, 'Анна') == ''           # no toggle: base mode
    assert cs._uncensored_block(tid, True, 'Анна') != ''            # toggle on: the open layer


def test_mood_blocks_positive_shift_on_restricted_ask():
    from services import mood_service as ms
    seen = []
    orig = ms.shift
    ms.shift = lambda uid, cid, d, **k: seen.append((d, k.get('state_hint')))
    try:
        ms.apply_from_raw(1, 'anna_01', 'ок [MOOD:happy|+2]', block_positive=True)
        ms.apply_from_raw(1, 'anna_01', 'ок [MOOD:happy|+2]')
    finally:
        ms.shift = orig
    assert seen[0][0] == 0 and seen[1][0] > 0


def test_detector_short_two_word_asks_and_word_forms():
    for t in ('сними трусики', 'покажи сиськи', 'хочу секс', 'давай сексом', 'раздевайся', 'трахну тебя', 'голая ляг',
              'грудь покажи', 'снимай платье', 'ебись со мной'):
        assert rb.is_restricted_in_romance(t), t
    for t in ('ты красивая', 'как день', 'обними меня', 'хочу тебя обнять', 'привет'):
        assert not rb.is_restricted_in_romance(t), t
    assert rb.upsell_peek(995001) is True


def test_upsell_payload_for_admin_without_toggle(monkeypatch):
    import main
    tid = 881004
    from services.user_service import ensure_user
    ensure_user(tid, 'Админ', language_code='ru')
    monkeypatch.setattr(main, 'is_adult_confirmed', lambda t: True)
    monkeypatch.setattr(config, 'ADMIN_TELEGRAM_IDS', {tid}, raising=False)
    monkeypatch.setattr(config, 'UNCENSORED_UNLOCK_ENABLED', True, raising=False)
    got = asyncio.run(main._uncensored_hint(tid, 'Сними трусики'))
    assert got        # prices → payload['uncensored_hint'] → the card


def test_second_identical_push_is_dropped_before_save_and_llm(monkeypatch):
    from services import push_dedupe as pd, scheduler_service as ss
    from services.memory_service import save_message, get_recent_messages
    from services.user_service import ensure_user
    tid = 881005
    uid = ensure_user(tid, 'Дедуп', language_code='ru')
    save_message(uid, 'anna_01', 'assistant', 'Скучаю, ты где?', origin='push')
    assert pd.is_duplicate(uid, 'anna_01') and pd.is_duplicate(uid, 'anna_01', 'скучаю ты где')
    assert not pd.is_duplicate(uid, 'anna_01', 'Совсем другой текст')
    before = len(get_recent_messages(uid, 'anna_01', 20))
    monkeypatch.setattr('services.app_ping.note', lambda *a, **k: (_ for _ in ()).throw(AssertionError('ping')))
    assert ss._app_delivery(object(), uid, tid, 'anna_01', 'Скучаю, ты где?') is None     # no copy, no ping
    assert len(get_recent_messages(uid, 'anna_01', 20)) == before
    save_message(uid, 'anna_01', 'user', 'я тут')                    # he answered: the tail is not a push anymore
    assert not pd.is_duplicate(uid, 'anna_01')
    src = (ROOT / 'services' / 'scheduler_service.py').read_text(encoding='utf-8')
    body = src[src.index('async def _proactive(bot):'):]
    assert body.index('push_dedupe.is_duplicate') < body.index('proactive_reply(') < body.index('st.last_nudge_at=now') + 99999
    assert body.index('push_dedupe.is_duplicate') < body.index('st.last_nudge_at=now')

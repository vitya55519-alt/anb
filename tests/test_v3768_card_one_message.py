"""V3.84.0: the «Без цензуры» card for the admin, one message per Romance turn, topic and laughter rules."""
import asyncio

import config
from services import live_talk
from tests.test_v3765_ru_speech_romance import _run_reply


def test_admin_gets_the_unlock_card_not_the_after_midnight_banner(monkeypatch):
    import main
    from services import uncensored_unlock as uu
    from services.user_service import ensure_user
    tid = 883001
    ensure_user(tid, 'Админ', language_code='ru')
    monkeypatch.setattr(main, 'is_adult_confirmed', lambda t: True)
    monkeypatch.setattr(config, 'ADMIN_TELEGRAM_IDS', {tid}, raising=False)
    monkeypatch.setattr(main, 'ADMIN_TELEGRAM_IDS', {tid}, raising=False)
    monkeypatch.setattr(config, 'UNCENSORED_UNLOCK_ENABLED', True, raising=False)
    monkeypatch.setattr(uu, 'entitled_for', lambda t: True)          # even an entitled admin
    assert asyncio.run(main._uncensored_hint(tid, 'Раздевайся'))      # → payload['uncensored_hint'] = the card
    assert asyncio.run(main._entitled_mode_off_hint(tid, 'Раздевайся')) is False   # no banner for him
    # a regular entitled user with the mode off keeps the switch hint (nothing to buy)
    other = 883002
    ensure_user(other, 'Юзер', language_code='ru')
    assert asyncio.run(main._uncensored_hint(other, 'Раздевайся')) is None
    assert asyncio.run(main._entitled_mode_off_hint(other, 'Раздевайся')) is True


def test_one_message_joins_bubbles_and_caps_length():
    assert live_talk.one_message('ну привет\n\nкак дела') == 'ну привет как дела'
    assert live_talk.one_message('одно') == 'одно'
    long = '\n\n'.join(['а' * 200, 'б' * 200, 'в' * 200])
    got = live_talk.one_message(long)
    assert '\n\n' not in got and len(got) <= live_talk.ONE_MESSAGE_MAX and got.startswith('а')


def test_romance_turn_is_short_messages_one_llm_call():
    # V3.116.76 (owner: «общение как с живым человеком»): her ||| stay short messages, three at most
    out, cap = _run_reply(883003, 'anna_01', 'привет, как дела',
                          answers=('ой, привет ||| да нормально ||| а ты как ||| чего молчишь',))
    assert len(cap) == 1                       # one model call, so at most one voice note downstream
    assert out.count('\n\n') == 2 and '|' not in out
    assert 'ой, привет' in out.lower() and 'чего молчишь' in out.lower()


def test_topic_and_laughter_rules_are_in_the_ru_block():
    from services import chat_service as cs
    b = cs.RU_SPEECH_BLOCK
    assert 'Не обрывай тему' in b and 'родителей' in b
    assert '«ахах», «лол»' in b and 'вот теперь смешно' in b

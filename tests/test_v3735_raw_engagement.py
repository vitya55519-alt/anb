"""V3.73.5: raw 18+ engagement block, temperature, anatomy, per-character history, hard limits."""
from pathlib import Path

import pytest

from services import chat_service as cs
from services import character_service
from services import photo_service as ps
from services import uncensored_unlock as uu

ROOT = Path(__file__).resolve().parent.parent
CH = {'name': 'Анна', 'age': 26, 'personality': {}}


def test_block_is_parametrised_and_has_every_section():
    for name in ('Кэнди', 'Милана'):
        p = uu.prompt_block(name)
        assert f'You are {name}.' in p and '{character_name}' not in p
    p = uu.prompt_block('Анна')
    for key in ('CORE OBJECTIVE', 'EXPLICIT RUSSIAN VOCABULARY', 'strictly in the masculine gender',
                'OPEN LOOPS', 'MANDATORY OPEN ENDING', 'HARD BANS', 'FEW-SHOT', 'strictly 1–3 short',
                'NO emojis in hot replies', 'КАДР:', 'СЦЕНА:'):
        assert key in p, key
    assert 'Кэнди' not in p


def test_block_keeps_the_platform_limits_for_everyone(monkeypatch):
    p = uu.prompt_block('Анна')
    assert 'PLATFORM LIMITS' in p and 'minors' in p and 'animals' in p
    assert 'do not lecture' in p and 'in character' in p
    monkeypatch.setattr(cs, '_adult_ok', lambda uid: True)
    monkeypatch.setattr('config.ADMIN_TELEGRAM_IDS', {1}, raising=False)
    assert 'PLATFORM LIMITS' in cs._uncensored_block(1, True, 'Анна')   # admin included


def test_old_conflicting_pieces_are_dropped_when_uncensored():
    plain = character_service.build_system_prompt(CH, 'rel', [], user_name='И', explicit_mode=True)
    raw = character_service.build_system_prompt(CH, 'rel', [], user_name='И', explicit_mode=True,
                                                uncensored_block=uu.prompt_block('Анна'))
    assert 'маленькая деталь из твоего дня' in plain
    assert 'маленькая деталь из твоего дня' not in raw
    assert 'You are Анна.' in raw and 'You are Анна.' not in plain


def test_dialogue_temperature_is_held_in_the_minimax_range():
    assert 0.8 <= cs.DIALOGUE_TEMPERATURE <= 0.85
    assert 0.8 <= cs.DIALOGUE_TEMPERATURE_RETRY <= 0.85


def test_sanitizer_still_guards_chat_and_tts():
    from services.output_sanitizer import sanitize_for_output
    assert cs._clean('КАДР: где=спальня') == ''
    assert sanitize_for_output('СЦЕНА: ночь') == ''
    assert sanitize_for_output('хочу тебя\nКАДР: где=спальня') == 'хочу тебя'


def test_history_is_kept_per_user_and_character_and_duo_bridge():
    from tests.test_v3728_emotions_gifts_admin import _uid
    from services.memory_service import get_recent_messages, save_message
    uid = _uid(990400)
    save_message(uid, 'candy_t', 'user', 'привет, Кэнди')
    save_message(uid, 'candy_t', 'assistant', 'привет, родной')
    save_message(uid, 'milana_t', 'user', 'привет, Милана')
    assert [m.content for m in get_recent_messages(uid, 'candy_t', 10)] == ['привет, Кэнди', 'привет, родной']
    assert [m.content for m in get_recent_messages(uid, 'milana_t', 10)] == ['привет, Милана']
    xc = cs.cross_context_line(uid, 'milana_t', 'candy_t')
    assert 'привет, родной' in xc and 'привет, Милана' in xc and len(xc) < 500
    assert cs.cross_context_line(uid, 'milana_t', None) == ''


def test_no_false_offence_for_dirty_talk_when_uncensored():
    from services import mood_service as mood
    from tests.test_v3728_emotions_gifts_admin import _uid
    uid = _uid(990401)
    mood.set_score(uid, 'ep_30', 0)
    mood.apply_from_raw(uid, 'ep_30', '[MOOD:angry|-5] ты грязная шлюха', uncensored=True)
    assert mood.get(uid, 'ep_30')['state'] not in ('offended', 'angry')


def test_two_arms_rule_and_negatives_in_the_studio_prompt():
    for w in ('extra limbs', 'extra hands', 'extra arms', 'three arms', 'three hands', 'extra fingers',
              'mutated hands', 'deformed anatomy', 'fused fingers'):
        assert w in ps.NEGATIVE_BLOCK, w
    assert 'two arms only, two hands total' in ps.ANATOMY_RULE
    assert 'left hand' in ps.ANATOMY_RULE and 'right hand' in ps.ANATOMY_RULE
    body = ps._build_prompt(ps.PhotoRequest(scene='cafe'), 0, seedream=True)
    assert 'two arms only, two hands total' in body and 'three arms' in body


def test_two_arms_rule_in_the_private_prompt():
    from services import private_photo_service as pps
    req = pps.PrivatePhotoRequest(category='fetish', type_id='custom', location_id='', mood_id='',
                                  character_id='anna_01', color=None, theme='bed game')
    prompt = pps.build_private_photo_prompt(req, 'x')
    assert 'two arms only, two hands total' in prompt
    for w in ('extra arms', 'three hands', 'mutated hands', 'fused fingers'):
        assert w in prompt

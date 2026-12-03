"""V3.73.4: uncensored prompt, КАДР:/СЦЕНА: exit sanitizer, no false offence in a sex scene."""
import asyncio
from pathlib import Path

import pytest

from services import chat_service as cs
from services import mood_service as mood
from services import output_sanitizer as san
from services import uncensored_unlock as uu

ROOT = Path(__file__).resolve().parent.parent


def test_prompt_is_parametrised_by_character_name():
    for name in ('Кэнди', 'Анна', 'Рита'):
        p = uu.prompt_block(name)
        assert p.startswith(f'Ты — {name} (персонаж из карточки)')
        assert '{character_name}' not in p
    assert 'героиня' in uu.prompt_block('')            # no name on the card, no crash
    assert 'Кэнди' not in uu.prompt_block('Анна')      # nothing hard-coded


def test_prompt_pace_male_and_tags_rules():
    p = uu.prompt_block('Анна')
    assert 'ТЕМП СОБЕСЕДНИКА' in p and 'сразу подхватывай его градус' in p and 'наращивай откровенность' in p
    assert 'строго мужчина' in p and 'в мужском роде' in p and 'я тебе / ты мне' in p
    assert 'анкетные вопросы' in p.lower() or 'Запрещены анкетные вопросы' in p
    assert '2–4 плотных предложения' in p
    assert 'КАДР:' in p and 'СЦЕНА:' in p
    assert 'только взрослые' in p.lower()               # platform hard limits stay
    assert 'в характере переведи фокус' in p            # no lecture, in-character redirect
    assert 'две героини' in uu.prompt_block('Анна', duo=True) and 'две героини' not in p


def test_block_is_injected_for_adult_with_mode_on(monkeypatch):
    monkeypatch.setattr(cs, '_adult_ok', lambda uid: True)
    assert cs._uncensored_block(1, True, 'Мила').startswith('Ты — Мила')
    assert 'две героини' in cs._uncensored_block(1, True, 'Мила', True)
    assert cs._uncensored_block(1, False, 'Мила') == ''
    monkeypatch.setattr(cs, '_adult_ok', lambda uid: False)
    assert cs._uncensored_block(1, True, 'Мила') == ''
    src = (ROOT / 'services' / 'chat_service.py').read_text()
    assert "str(character.get('name') or '')" in src     # the name comes from the card


@pytest.mark.parametrize('raw,expected', [
    ('Иди ко мне.\nКАДР: где=спальня | рядом=нет | сцена=bed', 'Иди ко мне.'),
    ('СЦЕНА: спальня, ночь\nХочу тебя.', 'Хочу тебя.'),
    ('  > *кадр:* где=диван\nМмм.', 'Ммм.'),
    ('Хочу тебя. КАДР: где=спальня | рядом=нет', 'Хочу тебя.'),
    ('Первая.\n\nКАДР: где=ванная\n\nВторая.', 'Первая.\n\nВторая.'),
])
def test_sanitizer_cuts_service_tags(raw, expected):
    assert san.strip_service_tags(raw) == expected


def test_sanitizer_keeps_normal_words():
    assert san.strip_service_tags('это моя любимая сцена: ты и я') == 'это моя любимая сцена: ты и я'
    assert san.strip_service_tags('в кадре только мы') == 'в кадре только мы'


def test_clean_drops_a_tag_only_bubble_and_keeps_the_rest():
    assert cs._clean('КАДР: где=спальня | рядом=нет') == ''
    assert cs._clean('СЦЕНА: ночь\n\n...') == ''            # nothing but punctuation is left
    assert cs._clean('Иди сюда.\n\nКАДР: где=спальня') == 'Иди сюда.'
    assert cs._clean('...') == '...'                         # her own sigh is not a tag leak


def test_empty_remainder_is_not_spoken(monkeypatch):
    assert san.sanitize_for_output('КАДР: где=спальня') == ''
    assert san.sanitize_for_output('СЦЕНА: ночь\n  ...  ') == ''
    assert san.sanitize_for_output('Скучал.\nСЦЕНА: ночь') == 'Скучал.'
    import main
    assert main._tts_text('КАДР: где=спальня') == ''
    assert main._tts_text('Иди ко мне. СЦЕНА: ночь') == 'Иди ко мне.'
    from services import voice_service
    with pytest.raises(ValueError):
        asyncio.run(voice_service.synthesize_bytes('КАДР: где=спальня', None, character_id='anna_01'))


def test_stored_message_voice_source_is_sanitized(monkeypatch):
    from services import message_voice_service as mv

    class M:
        content = 'КАДР: где=спальня'
        character_id = 'anna_01'
    assert mv._source_part(1, M, 0) is None
    M.content = 'Хочу тебя.\nКАДР: где=спальня'
    got = mv._source_part(1, M, 0)
    assert got and 'КАДР' not in got[0] and 'Хочу' in got[0]


def _state(uid, cid):
    return mood.get(uid, cid)['state']


def test_dirty_talk_in_uncensored_never_offends(monkeypatch):
    from tests.test_v3728_emotions_gifts_admin import _uid
    uid = _uid(990300)
    mood.set_score(uid, 'ep_20', 0)
    for _ in range(3):
        mood.apply_from_raw(uid, 'ep_20', '[MOOD:angry|-5] ты грязная', uncensored=True)
    assert _state(uid, 'ep_20') not in ('offended', 'angry')
    assert mood.pop_change(uid, 'ep_20') is None or mood.pop_change(uid, 'ep_20') is None


def test_aroused_is_not_cooled_by_a_rough_line():
    from tests.test_v3728_emotions_gifts_admin import _uid
    uid = _uid(990301)
    mood.set_score(uid, 'ep_21', 8)
    mood.apply_from_raw(uid, 'ep_21', '[MOOD:offended|-4] шлюха')
    assert _state(uid, 'ep_21') == 'aroused'


def test_without_the_mode_a_real_insult_still_hurts():
    from tests.test_v3728_emotions_gifts_admin import _uid
    uid = _uid(990302)
    mood.set_score(uid, 'ep_22', 0)
    mood.apply_from_raw(uid, 'ep_22', '[MOOD:angry|-5] ты дура')
    assert _state(uid, 'ep_22') in ('offended', 'angry')


def test_call_site_passes_the_mode_and_header_syncs_with_plates():
    src = (ROOT / 'services' / 'chat_service.py').read_text()
    assert 'uncensored=bool(mode_on and _adult_ok(user_id))' in src
    html = (ROOT / 'webapp' / 'index.html').read_text()
    assert 'MOOD_SEEN' in html and "'💔 Она обиделась на твои слова'" in html

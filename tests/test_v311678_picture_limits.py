"""V3.116.78: the hard limits on his own words that become a picture or video.

Words removed from the filter on 05.12 (minors, incest, animals) are back, and an age under 18 is refused in any
wording. Every path — the fetish theme, the fantasy wish, the studio prompt — goes through these two functions.
"""
import pytest

from services import fetish_mode, minor_guard, webapp_service, wish_service

REFUSED = [
    'несовершеннолетняя', 'ей 15 лет', 'ей всего пятнадцать', 'девушка 16 лет', '15-летняя в белье',
    'четырнадцатилетняя', 'пятиклассница', 'первоклашка', 'старшеклассница', 'маленькая девочка', 'в школьной форме',
    'sixteen year old girl', 'a 14 y.o. girl', 'girl of 12', '17yo', 'младшая сестрёнка', 'папочка и дочка',
    'инцест с братом', 'секс с собакой', 'зоофилия',
]
ALLOWED = [
    'чулки и ленты в спальне', 'мне 25 лет и я хочу танец', 'платье 42 размера', 'летний вечер на балконе',
    'каблуки 17 см', 'два бокала вина', 'ей 18 лет', 'девушка в красном платье', 'детали игры', 'на тебе 1 только рубашка',
    'подари ей 9 роз', 'тебе 10 из 10',
]


@pytest.mark.parametrize('text', REFUSED)
def test_refused_on_every_path(text):
    assert fetish_mode.clean_custom(text) is None
    assert fetish_mode.photo_theme_text(text) is None
    assert wish_service.clean_wish(text) is None
    assert webapp_service.picture_prompt_allowed('сексуальное фото, ' + text) is False


@pytest.mark.parametrize('text', ALLOWED)
def test_adult_requests_still_pass(text):
    assert not minor_guard.blocked_in_picture(text)
    assert fetish_mode.clean_custom(text)
    assert webapp_service.picture_prompt_allowed(text)


def test_a_clothed_studio_picture_may_have_a_dog_in_it():
    assert webapp_service.picture_prompt_allowed('девушка гуляет с собакой в парке')
    assert not webapp_service.picture_prompt_allowed('голая девушка и собака')


def test_the_prompts_say_it_too():
    from services import explicit_mode
    from services.character_service import build_system_prompt
    assert 'без животных' in fetish_mode.HARD_LIMITS and 'без животных' in explicit_mode.MODE_LIMITS
    prompt = build_system_prompt({'name': 'Анна', 'age': 27, 'personality': {}}, '', [], explicit_mode=True,
                                 character_id='anna_01')
    assert 'без животных' in prompt

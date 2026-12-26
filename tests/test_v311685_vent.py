"""V3.116.85 (owner: «романтика — поддержка как от реального человека»): he vents, she takes his side."""
import pytest

from services import care_followup as cf
from services import deepseek_prompt, deepseek_style


@pytest.mark.parametrize('text', [
    'на работе заебали', 'начальник опять наорал при всех из-за своего же косяка',
    'клиент сегодня весь мозг вынес, пиздец просто', 'хочу уволиться нахрен', 'как же всё достало',
    'я так заебался', 'меня все задолбали', 'на меня свалили чужую работу, бесит', 'на работе пиздец',
    'my boss yelled at me again', 'worst day ever',
])
def test_he_vents(text):
    assert cf.venting(text)


@pytest.mark.parametrize('text', [
    'привет', 'ты меня заебала', 'хочу тебя, пиздец как, после работы', 'пиздец какая ты красивая',
    'скучаю по тебе, на работе жопа', 'на работе всё отлично, начальник молодец', 'я наорал на начальника',
    'после работы свалил на дачу', 'достал телефон на работе', 'заебись денёк на работе',
    'на работе заебали, не хочу жить',
])
def test_not_venting(text):
    assert not cf.venting(text)


@pytest.mark.parametrize('note', [cf.CARE_DIRECTIVE, cf.CRISIS_DIRECTIVE, cf.VENT_DIRECTIVE])
def test_the_short_prompt_keeps_his_mood_note(note):
    """The NanoGPT route folds the prompt: these notes used to be dropped before the model saw them."""
    out = deepseek_prompt.rebuild([
        {'role': 'system', 'content': 'Ты — Анна, 26 лет.'},
        {'role': 'system', 'content': note},
        {'role': 'user', 'content': 'на работе заебали'},
    ], unc_on=False, adult=True)
    assert any(m['content'].startswith(note[:40]) for m in out if m['role'] == 'system')


@pytest.mark.parametrize('mode', ['talk', 'romance'])
def test_no_flirt_heat_while_he_vents(mode):
    deepseek_style.set_turn_extras(adult=True, warm=True, vent=True)
    try:
        block = deepseek_style.block(mode, 'sassy', said='начальник наорал')
    finally:
        deepseek_style.set_turn_extras()
    assert deepseek_style.VENT_NOTE.split(':')[0] in block and 'злится или вымотан' in block
    assert 'Твой характер в флирте' not in block and 'Образцы манеры' not in block


def test_uncensored_stays_as_it_was():
    deepseek_style.set_turn_extras(adult=True, vent=True)
    try:
        block = deepseek_style.block('hot', 'sassy', said='начальник наорал')
    finally:
        deepseek_style.set_turn_extras()
    assert 'злится или вымотан' not in block and 'Твой характер в флирте' in block

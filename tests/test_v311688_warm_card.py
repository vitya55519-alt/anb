"""V3.116.88 (owner: «поставь ту модель которую считаешь нужной, мне главное результат»): a plain «Романтика» chat
is written by DeepSeek V4 Pro from a short card; everything else keeps the usual model and prompt."""
import asyncio
import contextvars
from pathlib import Path
from types import SimpleNamespace

import pytest

from services import arliai_route as ar
from services import deepseek_prompt as dp
from services import deepseek_style as ds
from services import nanogpt_route as ng
from services import warm_card

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def _settings(monkeypatch):
    values: dict = {}
    monkeypatch.setattr(ar, '_get', lambda key: values.get(key))
    monkeypatch.setattr(ar, '_set', lambda key, value: values.__setitem__(key, value))
    monkeypatch.setattr(warm_card, 'MODEL', 'deepseek/deepseek-v4-pro-0813')
    ng._inflight[0] = 0
    ng._starts.clear()
    yield values
    ng._inflight[0] = 0
    ng._starts.clear()


SYSTEM = '\n\n'.join((
    'Ты — Карина, 26 лет. Живая девушка, которая переписывается с парнем.',
    'ХАРАКТЕР\nвесёлая, открытая и прямая',
    'ПАМЯТЬ\nОн водитель, любит шашлыки.',
    'ТЕМП РОМАНТИКИ\nОдин шаг сцены за ответ.',
    'CHARACTER PERSONALITY (кто ты)\nПацанка.\n- Voice examples: «изи», «го на спор».\n- Флирт толчком плеча.',
    '[АКТИВНАЯ СЦЕНА] Весь фокус ответа здесь. Вопросы по одному.',
))


def _msgs(system=SYSTEM, last='привет) ты как?'):
    return [{'role': 'system', 'content': system}, {'role': 'user', 'content': last}]


def _card():
    return dp.rebuild(_msgs(), unc_on=False, adult=True, card=True)


def test_the_card_is_short_and_has_one_positive_sheet():
    card = _card()[0]['content']
    old = dp.rebuild(_msgs(), unc_on=False, adult=True)[0]['content']
    assert warm_card.MARK in card and warm_card.MARK not in old
    assert warm_card._ADULT in card and dp._MINOR_RULE in card
    assert dp.RULES not in card and dp.RULES_WARM not in card
    assert 'ТЕМП РОМАНТИКИ' not in card and '[АКТИВНАЯ СЦЕНА]' not in card
    assert 'Voice examples' not in card and 'Флирт толчком плеча' in card     # her manner stays, the samples go
    assert 'Он водитель' in card                                              # what she knows about him stays
    assert len(card) < len(old)
    tease = dp.rebuild(_msgs(), unc_on=False, adult=False, card=True)[0]['content']
    assert warm_card._TEASE in tease and warm_card._ADULT not in tease


def test_pro_model_only_for_a_text_card(_settings):
    assert warm_card.model_for(_card()) == 'deepseek/deepseek-v4-pro-0813'
    assert warm_card.model_for(_msgs()) is None                               # the usual prompt
    photo = _card()
    photo[-1] = {'role': 'user', 'content': [{'type': 'text', 'text': 'смотри'},
                                              {'type': 'image_url', 'image_url': {'url': 'data:x'}}]}
    assert warm_card.model_for(photo) is None                                 # Pro cannot see photos
    assert warm_card.toggle() is False and _settings[warm_card.SETTING] == '0'
    assert warm_card.model_for(_card()) is None and not warm_card.enabled()
    assert warm_card.toggle() is True


@pytest.mark.parametrize('value', ['', 'off', '0', 'none'])
def test_env_switches_the_card_off(value, monkeypatch):
    monkeypatch.setattr(warm_card, 'MODEL', value)
    assert not warm_card.enabled()


def test_live_voice_block_is_only_turn_notes_on_a_card():
    out = contextvars.copy_context().run(lambda: ds.apply(_card(), 'romance', arch='playful'))
    note = next(m['content'] for m in out if str(m['content']).startswith(ds.HEAD))
    assert 'Пиши как живой человек' not in note and 'Примеры' not in note
    assert ds.MANNER['playful'][1]['romance'] not in note
    old = contextvars.copy_context().run(
        lambda: ds.apply(dp.rebuild(_msgs(), unc_on=False, adult=True), 'romance', arch='playful'))
    full = next(m['content'] for m in old if str(m['content']).startswith(ds.HEAD))
    assert len(note) < len(full)


# ── the route ───────────────────────────────────────────────────────────────

def _fake(monkeypatch, answers):
    calls = []

    async def _create(**kw):
        calls.append(kw['model'])
        res = answers[min(len(calls) - 1, len(answers) - 1)]
        if isinstance(res, Exception):
            raise res
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=res), finish_reason='stop')],
                               usage=SimpleNamespace(prompt_tokens=1, completion_tokens=1))

    monkeypatch.setattr(ng, '_client', lambda key: SimpleNamespace(
        chat=SimpleNamespace(completions=SimpleNamespace(create=_create))))
    monkeypatch.setattr(ng, 'api_key', lambda: 'k')
    return calls


def _run(coro):
    return contextvars.copy_context().run(lambda: asyncio.run(coro))


def test_pro_first_and_the_usual_model_backs_it_up(monkeypatch):
    calls = _fake(monkeypatch, [RuntimeError('502'), 'Привет.'])
    text, _done, _raw, model = _run(ng.complete([{'role': 'user', 'content': 'привет'}], purpose='dialogue',
                                                model='deepseek/deepseek-v4-pro-0813'))
    assert text == 'Привет.' and model == ng.MODEL
    assert calls == ['deepseek/deepseek-v4-pro-0813', ng.MODEL]


def test_generate_text_sends_a_card_to_pro(monkeypatch):
    from services import llm_provider_service as lps
    seen = []

    async def _complete(messages, *, purpose, **kw):
        seen.append(kw.get('model'))
        return 'ответ', True, None, kw.get('model') or ng.MODEL

    monkeypatch.setattr(ng, 'active', lambda: True)
    monkeypatch.setattr(ng, 'complete', _complete)
    monkeypatch.setattr(ng, 'record', lambda *a, **k: None)
    for messages in (_card(), _msgs()):
        _run(lps.generate_text(messages, max_tokens=200, purpose='dialogue'))
    assert seen == ['deepseek/deepseek-v4-pro-0813', None]


def test_a_plain_romance_turn_reaches_the_model_as_a_short_card(monkeypatch):
    from services import npc_lines, prompt_budget as pb
    from tests.test_v3765_ru_speech_romance import _run_reply
    monkeypatch.setattr(ar, 'enabled_for', lambda t: True)
    _out, cap = _run_reply(880881, 'anna_01', 'привет, как дела',
                           answers=('ну привет. Кадр: где=спальня рядом=нет кто= сцена=спальня',))
    msgs = cap[0][0]
    system = msgs[0]['content']
    assert warm_card.is_card(msgs) and dp.RULES not in system
    assert npc_lines.RULE not in system                                   # nobody else is in the chat
    assert pb.breakdown(msgs)['total_tokens'] < 4300
    joined = '\n'.join(str(m['content']) for m in msgs)
    assert 'АНКЕТА КАДРА' not in joined and 'КАДР: где=' not in joined   # no frame rule
    assert 'где=' not in str(getattr(_out, 'text', _out))
    assert 'мужиком' in system and 'Фото не предлагаешь' in system
    assert warm_card.model_for(msgs) == 'deepseek/deepseek-v4-pro-0813'


def test_chat_service_turns_the_card_on_only_for_plain_romance():
    src = (ROOT / 'services' / 'chat_service.py').read_text(encoding='utf-8')
    gate = src[src.index('    _card = False\n'):src.index('messages = _dsp.rebuild(')]
    assert '_romance' in gate and 'warm_card.enabled()' in gate
    for off in ('foreign', '_world_on', '_scene_turn', '_wife_turn', '_shock_on', 'guest_reminder', "'crisis'",
                "'task'"):
        assert off in gate, off
    assert 'card=_card)' in src
    assert "warm_card as _wc" in (ROOT / 'main.py').read_text(encoding='utf-8')

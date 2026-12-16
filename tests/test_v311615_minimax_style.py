"""V3.116.15 (owner ТЗ): «Подтянуть стиль MiniMax под ArliAI… выжми максимум из минимакса» + «может и новая
модель минимакса будет лучше?».

* the [STYLE ANCHOR] (Arli-manner rules, anti-канцелярит, 3 rotated examples per mode) rides right before his
  last message on the MiniMax branch only — Arli's own replies never get it;
* husband-nearby examples only when she has one, nothing modern inside a fantasy world;
* stock assistant sentences are cut from a MiniMax reply;
* /testmode mm picks M3 / M4 / M4-Highspeed / M3.1-Flash / DeepSeek-Flash, each with the fields it accepts,
  and a failed pick retries on the config model; /testmode compare runs the owner's last prompt through all.
"""
import asyncio
import logging
import random
import re
from types import SimpleNamespace

import pytest

import services.llm_provider_service as llm
from services import minimax_style as ms

logging.getLogger('services.llm_provider_service').setLevel(logging.CRITICAL)

MSGS = [{'role': 'system', 'content': 'Ты — Алина, 27 лет.'},
        {'role': 'assistant', 'content': 'Привет 😊'},
        {'role': 'user', 'content': 'как дела?'}]


def _resp(text, finish='stop'):
    return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=text), finish_reason=finish)],
                           usage=SimpleNamespace(prompt_tokens=100, completion_tokens=20,
                                                 completion_tokens_details=None))


class _Fake:
    def __init__(self, outcomes):
        self.outcomes = list(outcomes)
        self.calls = []

    async def create(self, **kw):
        self.calls.append(kw)
        out = self.outcomes[min(len(self.calls) - 1, len(self.outcomes) - 1)]
        if isinstance(out, BaseException):
            raise out
        return out

    @property
    def chat(self):
        return SimpleNamespace(completions=self)


@pytest.fixture
def mm(monkeypatch):
    def make(outcomes, *, model='', style=True):
        fake = _Fake(outcomes)
        monkeypatch.setattr(llm, '_minimax', fake)
        monkeypatch.setattr(llm, '_gemini', None)
        monkeypatch.setattr(llm, 'LLM_RETRY_PAUSE_SECONDS', 0.0)
        monkeypatch.setattr(llm, 'MINIMAX_DIALOGUE_MODEL', 'MiniMax-M3')
        monkeypatch.setattr(ms, 'dialogue_model', lambda: model)
        monkeypatch.setattr(ms, 'enabled', lambda: style)
        from services import arliai_route
        monkeypatch.setattr(arliai_route, 'enabled_for', lambda tid: False)
        return fake
    return make


def _run(coro_fn):
    """Run in a fresh context so the turn's ContextVar never leaks between tests."""
    import contextvars
    return contextvars.copy_context().run(lambda: asyncio.run(coro_fn()))


# ── the anchor ───────────────────────────────────────────────────────────
def test_block_has_rules_banned_words_and_three_examples():
    b = ms.block('talk', random.Random(1))
    assert b.startswith(ms.HEAD)
    assert 'NEVER copy' in b and '«Я понимаю…»' in b and '«Давай обсудим»' in b and '«в целом»' in b
    assert b.count('\nОн: ') == 3 and b.count('\nОна: ') == 3
    assert ms.block('nope') == ''


def test_examples_rotate_between_turns():
    seen = {ms.block('romance', random.Random(i)) for i in range(12)}
    assert len(seen) > 3


def test_every_example_is_short_and_free_of_the_banned_voice():
    banned = re.compile(r'Я понимаю|Конечно!|Безусловно|давай обсудим|чем могу помочь|в целом|является', re.I)
    for mode, rows in ms.EXAMPLES.items():
        assert len(rows) >= 6, mode
        for he, she, tag in rows:
            assert tag in ('', 'modern', 'taboo')
            assert len(she) <= 260 and not banned.search(she), she
            assert len(re.findall(r'[.!?…]+', she)) <= 5, she


def test_hot_examples_carry_no_emoji_and_quote_her_voice():
    emoji = re.compile('[\U0001F000-\U0001FAFF\u2600-\u27BF]')
    for he, she, tag in ms.EXAMPLES['hot']:
        assert not emoji.search(she), she
    assert sum('«' in she for _, she, _ in ms.EXAMPLES['hot']) >= 4


def test_husband_lines_only_when_she_has_one_and_nothing_modern_in_a_world():
    free = ms.pool('romance', taboo=False)
    assert not any('муж' in he for he, _ in free)
    assert any('муж' in he for he, _ in ms.pool('romance', taboo=True))
    world = ms.pool('talk', world=True) + ms.pool('romance', world=True, taboo=True) + ms.pool('hot', world=True)
    assert world and not any(w in she for _, she in world for w in ('Кофемашин', 'фото', 'ужастик', 'отделом', 'футбол'))
    assert ms.WORLD_NOTE in ms.block('talk', random.Random(2), world=True)
    for mode in ms.MODES:
        assert len(ms.pool(mode, world=True)) >= ms.EXAMPLES_PER_TURN


def test_apply_goes_right_before_his_last_message_and_replaces_the_old_one():
    out = ms.apply(MSGS, 'talk', rng=random.Random(3))
    assert out[-1] == MSGS[-1] and out[-2]['role'] == 'system' and out[-2]['content'].startswith(ms.HEAD)
    again = ms.apply(out, 'hot', rng=random.Random(3))
    assert sum(str(m['content']).startswith(ms.HEAD) for m in again) == 1
    assert ms.apply(MSGS, '') == MSGS and ms.apply([], 'talk') == []


def test_style_switch_off_keeps_the_prompt(monkeypatch):
    monkeypatch.setattr(ms, 'enabled', lambda: False)
    assert ms.apply(MSGS, 'talk') == MSGS
    assert ms.apply(MSGS, 'talk', force=True) != MSGS


# ── the cleaner ──────────────────────────────────────────────────────────
@pytest.mark.parametrize('raw,want', [
    ('Конечно! Иду к тебе, жди 😏', 'Иду к тебе, жди 😏'),
    ('Ой, ты такой милый 🙈 Спасибо, что поделился. Иди сюда.', 'Ой, ты такой милый 🙈 Иди сюда.'),
    ('Мне жаль, что так вышло. Твои чувства важны. Обнимаю тебя крепко.', 'Мне жаль, что так вышло. Обнимаю тебя крепко.'),
    ('Скучала весь день! Чем ещё могу помочь?', 'Скучала весь день!'),
])
def test_clean_cuts_stock_sentences(raw, want):
    assert ms.clean(raw) == want


def test_clean_never_empties_and_never_touches_tags():
    assert ms.clean('Чем могу помочь?') == 'Чем могу помочь?'
    tagged = '[NPC: Муж] Конечно, дорогая.\nКонечно! Сейчас приду.'
    assert ms.clean(tagged).split('\n')[0] == '[NPC: Муж] Конечно, дорогая.'
    assert ms.clean('Конечно') == 'Конечно'
    assert ms.clean('') == ''


# ── the provider hook ────────────────────────────────────────────────────
def test_minimax_dialogue_gets_the_anchor_and_a_clean_reply(mm):
    fake = mm([_resp('Конечно! Валяюсь с книжкой, а ты? 😏')])

    async def go():
        ms.set_turn('talk')
        return await llm.generate_text(list(MSGS), max_tokens=80, purpose='dialogue')
    out = _run(go)
    sent = fake.calls[0]['messages']
    assert sent[-2]['content'].startswith(ms.HEAD) and sent[-1]['content'] == 'как дела?'
    assert out.text == 'Валяюсь с книжкой, а ты? 😏'
    assert fake.calls[0]['model'] == 'MiniMax-M3'


def test_style_off_keeps_minimax_raw(mm):
    fake = mm([_resp('Конечно! Валяюсь с книжкой')], style=False)

    async def go():
        ms.set_turn('talk')
        return await llm.generate_text(list(MSGS), max_tokens=80, purpose='dialogue')
    out = _run(go)
    assert all(not str(m['content']).startswith(ms.HEAD) for m in fake.calls[0]['messages'])
    assert out.text == 'Конечно! Валяюсь с книжкой'


def test_probe_sends_what_production_sends(mm):
    fake = mm([_resp('ok')])
    asyncio.run(llm.minimax_probe(MSGS, 'MiniMax-M3', max_tokens=100, stop=['Дима:']))
    asyncio.run(llm.minimax_probe(MSGS, 'DeepSeek-Flash', max_tokens=100))
    m3, ds = fake.calls
    assert m3['top_p'] == 0.92 and m3['frequency_penalty'] == llm.DIALOGUE_FREQUENCY_PENALTY
    assert m3['extra_body'] == {'thinking': {'type': 'disabled'}} and m3['stop'] == ['Дима:'] and m3['max_tokens'] == 100
    assert 'top_p' not in ds and 'frequency_penalty' not in ds and ds['extra_body'] == {'thinking': {'type': 'disabled'}}


def test_no_turn_mode_no_anchor_and_other_purposes_untouched(mm):
    fake = mm([_resp('Конечно! ок')])

    async def go():
        a = await llm.generate_text(list(MSGS), max_tokens=80, purpose='dialogue')
        ms.set_turn('talk')
        b = await llm.generate_text(list(MSGS), max_tokens=80, purpose='rewrite')
        return a, b
    a, b = _run(go)
    assert all(not str(m['content']).startswith(ms.HEAD) for c in fake.calls for m in c['messages'])
    assert a.text == 'Конечно! ок' and b.text == 'Конечно! ок'


def test_arli_replies_never_get_the_anchor(monkeypatch, mm):
    fake = mm([_resp('не дойдёт')])
    from services import arliai_route
    seen = {}

    async def _complete(messages, **kw):
        seen['messages'] = messages
        return 'Привет от Arli 😏', True, None
    monkeypatch.setattr(arliai_route, 'enabled_for', lambda tid: True)
    monkeypatch.setattr(arliai_route, 'complete', _complete)
    monkeypatch.setattr(arliai_route, 'note', lambda *a, **k: None)

    async def go():
        ms.set_turn('hot')
        return await llm.generate_text(list(MSGS), max_tokens=80, purpose='dialogue')
    out = _run(go)
    assert out.provider == 'arliai' and not fake.calls
    assert all(not str(m['content']).startswith(ms.HEAD) for m in seen['messages'])


@pytest.mark.parametrize('model,thinking_off,effort,top_p', [
    ('MiniMax-M3', True, False, True),
    ('DeepSeek-Flash', True, False, False),
    ('MiniMax-M4', False, True, False),
    ('MiniMax-M4-Highspeed', False, True, False),
    ('MiniMax-M3.1-Flash', False, True, True),
])
def test_each_model_gets_only_the_fields_it_takes(mm, model, thinking_off, effort, top_p):
    fake = mm([_resp('живой ответ')], model=model)

    async def go():
        ms.set_turn('talk')
        return await llm.generate_text(list(MSGS), max_tokens=80, purpose='dialogue')
    out = _run(go)
    call = fake.calls[0]
    assert call['model'] == model and out.model == model
    assert (call.get('extra_body') == {'thinking': {'type': 'disabled'}}) is thinking_off
    assert ('reasoning_effort' in call) is effort
    assert ('top_p' in call) is top_p
    if not top_p:
        assert 'frequency_penalty' not in call
    assert call['max_tokens'] == (80 if thinking_off else 80 + llm._MINIMAX_HEADROOM_BY_PURPOSE['dialogue'])


def test_a_failed_pick_retries_on_the_config_model(mm):
    fake = mm([RuntimeError('400 model not available for this plan'), _resp('я тут 😊')], model='MiniMax-M4')

    async def go():
        ms.set_turn('talk')
        return await llm.generate_text(list(MSGS), max_tokens=80, purpose='dialogue')
    out = _run(go)
    assert [c['model'] for c in fake.calls] == ['MiniMax-M4', 'MiniMax-M3']
    assert fake.calls[1]['extra_body'] == {'thinking': {'type': 'disabled'}} and 'frequency_penalty' not in fake.calls[1]
    assert out.text == 'я тут 😊' and out.model == 'MiniMax-M3'


def test_the_pick_never_touches_background_calls(mm):
    fake = mm([_resp('момент')], model='MiniMax-M4')
    _run(lambda: llm.generate_text(list(MSGS), max_tokens=40, purpose='life_event'))
    assert fake.calls[0]['model'] != 'MiniMax-M4'


def test_model_names_and_aliases():
    assert ms.normalize_model('m4') == 'MiniMax-M4'
    assert ms.normalize_model('DEEPSEEK') == 'DeepSeek-Flash'
    assert ms.normalize_model('minimax-m3.1-flash') == 'MiniMax-M3.1-Flash'
    assert ms.normalize_model('gpt-5') == ''
    assert set(ms.KNOWN_MODELS) == set(ms.PRICES)
    assert llm._THINKING_OFF_MODELS == ms.THINKING_OFF and llm._EFFORT_MODELS == ms.EFFORT_MODELS


def test_set_dialogue_model_saves_known_and_rejects_unknown(monkeypatch):
    from services import arliai_route
    saved = {}
    monkeypatch.setattr(arliai_route, '_set', lambda k, v: saved.__setitem__(k, v))
    assert ms.set_dialogue_model('m4hs') == 'MiniMax-M4-Highspeed' and saved[ms.MODEL_SETTING] == 'MiniMax-M4-Highspeed'
    assert ms.set_dialogue_model('reset') == '' and saved[ms.MODEL_SETTING] == ''
    with pytest.raises(ValueError):
        ms.set_dialogue_model('llama')


# ── /testmode compare ───────────────────────────────────────────────────
def test_compare_runs_every_model_on_the_last_prompt(monkeypatch, mm):
    fake = mm([_resp('Конечно! Ответ модели')])
    from services import arliai_route
    monkeypatch.setattr(arliai_route, 'api_key', lambda: '')
    ms._LAST.clear()
    assert 'Нет свежего хода' in _run(lambda: ms.compare(1))[0]
    import contextvars

    def _remember():
        ms.set_turn('romance', taboo=False)
        ms.remember(1, MSGS, mode='romance', max_tokens=320, stop=['Дима:'])
    contextvars.copy_context().run(_remember)
    assert ms.turn() == ''          # nothing leaks out of the turn's context
    parts = _run(lambda: ms.compare(1))
    assert len(parts) == 1 + len(ms.COMPARE)
    assert [c['model'] for c in fake.calls] == [m for m, _, _ in ms.COMPARE]
    styled = [any(str(x['content']).startswith(ms.HEAD) for x in c['messages']) for c in fake.calls]
    assert styled == [st for _, st, _ in ms.COMPARE]
    assert 'как было' in parts[1] and 'Конечно!' in parts[1]       # the baseline stays raw
    assert 'Конечно!' not in parts[2] and 'Ответ модели' in parts[2]
    assert '«как дела?»' in parts[0] and all('⏱' in p for p in parts[1:])


def test_compare_shows_a_model_error_instead_of_failing(monkeypatch, mm):
    mm([RuntimeError('400 unknown model')])
    from services import arliai_route
    monkeypatch.setattr(arliai_route, 'api_key', lambda: '')
    ms.remember(2, MSGS, mode='talk', max_tokens=320, stop=[])
    parts = _run(lambda: ms.compare(2))
    assert all('❌' in p for p in parts[1:])


# ── wiring ──────────────────────────────────────────────────────────────
def test_chat_turn_sets_the_mode_and_the_owner_command_exists():
    src = open('services/chat_service.py', encoding='utf-8').read()
    i = src.index('_mms.set_turn(_mms_mode')
    assert i < src.index("r = await _gen(messages, max_tokens=token_budget")
    assert "_mms_mode = 'hot'" in src and "_mms.remember(user_id, messages" in src
    main = open('main.py', encoding='utf-8').read()
    j = main.index("if _sub in ('mm', 'minimax'")
    assert j < main.index("        await asyncio.to_thread(_ar.save_key, arg)"), 'the subcommands must not be saved as a key'
    assert "if _sub in ('compare'" in main and "if _sub in ('style'" in main

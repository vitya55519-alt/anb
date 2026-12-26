"""V3.116.27: «Дипсик общается сухо — подкрути на более живое и сексуальное, согласно характеру общения»."""
import asyncio
import contextvars
import random
import re
from pathlib import Path
from types import SimpleNamespace

import pytest

from services import arliai_route as ar
from services import deepseek_style as ds
from services import minimax_style as mms
from services import nanogpt_route as ng
from services import personality_engine as pe

ROOT = Path(__file__).resolve().parents[1]


def _src(rel):
    return (ROOT / rel).read_text(encoding='utf-8')


def _ctx(fn):
    return contextvars.copy_context().run(fn)


@pytest.fixture(autouse=True)
def _settings(monkeypatch):
    values = {}
    monkeypatch.setattr(ar, '_get', lambda key: values.get(key))
    monkeypatch.setattr(ar, '_set', lambda key, value: values.__setitem__(key, value))
    yield values


# ── the block ────────────────────────────────────────────────────────────────

def test_every_archetype_has_manner_and_examples_for_every_mode():
    assert set(ds.MANNER) == set(pe.ARCHETYPES) == set(ds.EXAMPLES)
    for arch in ds.MANNER:
        for mode in ds.MODES:
            assert ds.MANNER[arch][1][mode]
            assert len(ds.pool(arch, mode)) >= 2, (arch, mode)


@pytest.mark.parametrize('mode', ds.MODES)
def test_block_has_rules_heat_length_and_her_archetype(mode):
    blk = ds.block(mode, 'shy', random.Random(1))
    assert blk.startswith(ds.HEAD)
    # V3.116.29: no fixed «эмоция → действие → крючок» scheme — a rotated move of this turn instead
    # V3.116.77: an ordinary talk has no random move — she answers what he wrote
    assert 'не по одной схеме' in blk and ('ХОД ЭТОГО ОТВЕТА' in blk) == (mode != 'talk')
    assert ('НА ЕГО СООБЩЕНИЕ' in blk) == (mode == 'talk')
    assert ds.LENGTH[mode] in blk
    assert ds.MANNER['shy'][1][mode] in blk
    # V3.116.76: the flirt samples are shown as short messenger messages (|||)
    shy_lines = {x for _, she in ds.pool('shy', mode) for x in (she, ds._bubbled(she))}
    shown = re.findall(r'Она: (.+)', blk)
    if mode == 'talk':   # V3.116.77: an ordinary talk came back as the samples word for word — none there
        assert not shown and 'Образцы манеры' not in blk
    else:
        assert len(shown) == ds.EXAMPLES_PER_TURN and all(s in shy_lines for s in shown)
        assert 'НЕ копируй' in blk


def test_hot_is_explicit_without_emoji_and_talk_is_a_flirt():
    assert 'без эмодзи' in ds.block('hot', 'playful') and 'стоны' in ds.block('hot', 'playful')
    assert 'флирт' in ds.block('talk', 'playful') and 'намёком' in ds.block('talk', 'playful')


def test_taboo_line_only_with_a_husband_and_never_in_a_world():
    assert 'муж' in ds.block('romance', 'gentle', taboo=True)
    assert 'а муж дома?' not in ds.block('romance', 'gentle', taboo=False)
    assert 'а муж дома?' not in ds.block('romance', 'gentle', taboo=True, world=True)


def test_world_drops_modern_examples():
    modern = [she for she_tuple in ds.EXAMPLES['sassy']['talk'] for he, she, tag in [she_tuple] if tag == 'modern']
    assert modern
    for _ in range(10):
        blk = ds.block('talk', 'sassy', world=True)
        assert ds.WORLD_NOTE in blk and not any(m in blk for m in modern)


def test_unknown_mode_gives_nothing():
    assert ds.block('', 'shy') == '' and ds.block('task', 'shy') == ''


def test_archetype_follows_the_voice_of_the_turn():
    def go():
        ds.set_voice('boss')
        return ds.archetype()
    assert _ctx(go) == 'dominant'
    assert _ctx(lambda: ds.archetype()) == 'playful'          # no voice set → playful
    assert ds.archetype('shy') == 'shy' and ds.archetype('caring') == 'gentle'


def test_her_own_card_words_are_not_banned_as_dry():
    assert '«По пунктам»' in ds.dry_phrases('sunny') and '«Так.» в начале' in ds.dry_phrases('sunny')
    boss = ds.dry_phrases('boss')                                   # «так.», «по пунктам» are the boss's own words
    assert '«По пунктам»' not in boss and '«Так.» в начале' not in boss
    assert '«Сначала расскажи / скажи…»' in boss


def test_examples_are_clean():
    banned = re.compile(r'школ|студент|сестр|брат|дочь|сын|папа|мама|раб|кров[ьи]|изнасил|несовершен', re.I)
    emoji = re.compile('[\U0001F000-\U0001FAFF\u2600-\u27BF]')
    lines = [(m, she) for a in ds.EXAMPLES.values() for m, ex in a.items() for _, she, _ in ex]
    lines += [(m, she) for m, (_, she, _) in ds.TABOO_EXAMPLES.items()]
    for mode, she in lines:
        assert not banned.search(she), she
        assert len(she) <= 420, she
        if mode == 'hot':
            assert not emoji.search(she), she


# ── apply ────────────────────────────────────────────────────────────────────

def _msgs():
    return [{'role': 'system', 'content': 'Ты — Жанна.\n- 2–4 dense, emotional phrases, 1–2 emojis. One hook.'},
            {'role': 'user', 'content': 'привет'},
            {'role': 'assistant', 'content': 'Привет 😏'},
            {'role': 'system', 'content': 'БЕЗ ЦЕНЗУРЫ, ГЛАВНОЕ: … 2–4 плотные фразы, без эмодзи.'},
            {'role': 'user', 'content': 'иди ко мне'}]


def test_apply_puts_the_block_before_his_last_message_and_fixes_the_length():
    out = ds.apply(_msgs(), 'hot', arch='playful', rng=random.Random(2))
    assert out[-1]['content'] == 'иди ко мне' and out[-2]['content'].startswith(ds.HEAD)
    assert '3–5 live, emotional phrases, 1–2 emojis' in out[0]['content']   # V3.116.76: no «one paragraph»
    assert '2–4' not in out[0]['content'] and '6–12 живых откровенных фраз, без эмодзи' in out[3]['content']
    again = ds.apply(out, 'hot', arch='playful')
    assert sum(1 for m in again if str(m['content']).startswith(ds.HEAD)) == 1


def test_apply_reads_the_turn_set_by_chat_service():
    def go():
        mms.set_turn('romance', taboo=True, world=False)
        ds.set_voice('shy')
        return ds.apply(_msgs())
    out = _ctx(go)
    blk = next(m['content'] for m in out if str(m['content']).startswith(ds.HEAD))
    assert ds.MANNER['shy'][1]['romance'] in blk and 'а муж дома?' in blk


def test_apply_noop_without_a_mode_or_when_switched_off(_settings):
    base = _msgs()
    assert _ctx(lambda: ds.apply(base)) == base                      # no turn set (duo, scene, task…)
    assert ds.apply(base, '') == base
    assert ds.toggle() is False and _settings[ds.SETTING] == '0'
    assert ds.apply(base, 'talk') == base
    assert ds.apply(base, 'talk', force=True) != base
    assert ds.toggle() is True


# ── clean ────────────────────────────────────────────────────────────────────

def test_clean_cuts_a_dry_opener_but_not_the_boss_voice():
    txt = '[MOOD:calm|0] Так. Лежу в ванне с бокалом и думаю о тебе 😏'
    assert _ctx(lambda: ds.clean(txt)) == '[MOOD:calm|0] Лежу в ванне с бокалом и думаю о тебе 😏'

    def boss():
        ds.set_voice('boss')
        return ds.clean(txt)
    assert _ctx(boss) == txt
    assert ds.clean('По пунктам: ванна, вино, ты. Иди сюда 😏').startswith('Ванна, вино')


def test_clean_cuts_assistant_phrases_and_never_empties():
    assert 'Чем ещё могу помочь' not in ds.clean('Иди ко мне 😏 Чем ещё могу помочь?')
    assert ds.clean('Так.') == 'Так.'
    assert ds.clean('') == ''


# ── wiring ───────────────────────────────────────────────────────────────────

def _route(monkeypatch, purpose):
    from services import llm_provider_service as lps
    seen = []

    async def _complete(messages, *, purpose, **kw):
        seen.append(messages)
        return 'Так. Иди сюда, я жду 😏', True, None, ng.MODEL

    monkeypatch.setattr(ng, 'active', lambda: True)
    monkeypatch.setattr(ng, 'complete', _complete)
    monkeypatch.setattr(ng, 'record', lambda *a, **k: None)

    async def _go():
        mms.set_turn('talk')
        return await lps.generate_text([{'role': 'system', 'content': 'Ты — Жанна.'},
                                        {'role': 'user', 'content': 'привет'}], max_tokens=200, purpose=purpose)
    res = contextvars.copy_context().run(lambda: asyncio.run(_go()))
    return seen, res


def test_nanogpt_dialogue_gets_the_live_voice_and_the_clean(monkeypatch):
    seen, res = _route(monkeypatch, 'dialogue')
    assert any(str(m['content']).startswith(ds.HEAD) for m in seen[0])
    assert res.text == 'Иди сюда, я жду 😏'


def test_helpers_never_get_the_live_voice(monkeypatch):
    seen, res = _route(monkeypatch, 'memory_extraction')
    assert not any(str(m['content']).startswith(ds.HEAD) for m in seen[0])
    assert res.text.startswith('Так.')


def test_chat_service_sets_the_voice_and_keeps_the_hot_hook():
    chat = _src('services/chat_service.py')
    assert '_dss.set_voice(_voice_pick or _turn_vid)' in chat
    assert '_turn_vid = _cv.voice_id(persona_style, character_id, character)' in chat
    assert '_cap_bubbles(answer, limit=30, hard=1400)' in chat   # V3.116.76: bubbles kept apart; V3.116.94: room


def test_dialogue_sampling_and_owner_switch():
    assert ng.DIALOGUE_PARAMS['temperature'] == 0.9
    main = _src('main.py')
    assert "'живость'" in main and '_dss.toggle' in main

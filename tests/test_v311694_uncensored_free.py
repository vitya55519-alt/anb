"""V3.116.94 (owner: «пусть модель в без цензуры описывает секс свободно»).

In «Без цензуры» her answer was cut: a short «ещё» / «да» kept only her first message, the caps were 700 chars /
8 sentences, and the live-style block asked for «1–3 коротких сообщения… это переписка, а не роман» and 4–6 phrases.
"""
import random
from pathlib import Path

from services import deepseek_style as ds
from services import live_talk, nanogpt_route

CHAT = (Path(__file__).resolve().parents[1] / 'services' / 'chat_service.py').read_text(encoding='utf-8')
SHORT = ('1–3 коротких сообщения', 'это переписка, а не роман', 'Длина и тон — под его сообщение')


def _block(mode, **kw):
    kw.setdefault('shock', ())
    return ds.block(mode, 'playful', random.Random(3), adult=True, **kw)


def test_uncensored_has_no_messenger_short_rules():
    blk = _block('hot')
    assert not any(line in blk for line in SHORT)
    assert ds.OPEN_RULE in blk
    assert 'Длина: 6–12 фраз, пока идёт близость' in blk
    assert 'Вопрос — не в каждом ответе' in blk   # the rest of the live-talk rules stays


def test_talk_and_romance_keep_the_short_messages():
    for mode in ('talk', 'romance'):
        blk = _block(mode)
        assert all(line in blk for line in SHORT), mode
        assert ds.OPEN_RULE not in blk


def test_the_persuade_arc_keeps_its_own_rhythm():
    blk = _block('hot', shock=(2, 'oral'))
    assert ds.OPEN_RULE not in blk and all(line in blk for line in SHORT)


def test_nothing_cuts_her_description_in_uncensored():
    assert 'if not _scene_turn and not _unc_on:' in CHAT
    assert '_cap_bubbles(answer, limit=30, hard=1400)' in CHAT
    assert 'token_budget = max(token_budget, UNCENSORED_TOKENS)' in CHAT
    long = ' '.join(['Она рассказывает, что чувствует прямо сейчас.'] * 26)   # ~1200 chars
    assert live_talk.one_message(long, live_talk.ONE_MESSAGE_MAX_OPEN) == long


def test_the_route_gives_the_room():
    from services import chat_service
    assert chat_service.UNCENSORED_TOKENS <= nanogpt_route.DIALOGUE_MAX_TOKENS_CAP
    assert chat_service.UNCENSORED_TOKENS > nanogpt_route.DIALOGUE_MAX_TOKENS


def test_the_compact_prompt_stops_asking_for_a_short_hook():
    from services import deepseek_prompt
    def apply(mode, shock=()):
        ds.set_turn_extras(shock=shock, adult=True)
        msgs = [{'role': 'system', 'content': deepseek_prompt.RULES}, {'role': 'user', 'content': 'ещё'}]
        try:
            return ds.apply(msgs, mode, rng=random.Random(1), force=True)[0]['content']
        finally:
            ds.set_turn_extras()
    hot = apply('hot')
    assert '3–5 live' not in hot and 'One hook' not in hot and 'as long and detailed as the moment asks' in hot
    assert '3–5 live, emotional phrases' in apply('romance')
    assert '3–5 live, emotional phrases' in apply('hot', shock=(2, 'oral'))
    # the platform walls ride along untouched
    assert 'adults only; no minors' in deepseek_prompt.RULES_HOT and deepseek_prompt._MINOR_RULE in deepseek_prompt.RULES_HOT

"""V3.113.0: two Qwen3.8 models on Arli (Romance / «Без цензуры»), one slot, [ACTIVE PERSONALITY] engine."""
import asyncio

from services import arliai_route as ar, char_voice as cv, deepseek_prompt as dsp, personality_engine as pe
from services import npc_lines
from services.output_sanitizer import cap_emoji, strip_emoji


def _fake(monkeypatch, state, fail_model=None):
    class _Msg:
        content = '<think>план</think>[GIRL]Ну привет 😏 давно ждала 🔥 тебя 💋[/GIRL]'

    class _Ch:
        message = _Msg()
        finish_reason = 'stop'

    class _Resp:
        choices = [_Ch()]

    class _Comp:
        async def create(self, **kw):
            state['inflight'] += 1
            state['max'] = max(state['max'], state['inflight'])
            await asyncio.sleep(0.01)
            state['inflight'] -= 1
            state.setdefault('sent', []).append(kw)
            if fail_model and kw['model'] == fail_model:
                e = RuntimeError('model not found')
                e.status_code = 404
                raise e
            return _Resp()

    class _Client:
        chat = type('c', (), {'completions': _Comp()})()
    monkeypatch.setattr(ar, '_client', lambda key: _Client())
    monkeypatch.setattr(ar, 'api_key', lambda: 'k')
    monkeypatch.setattr(ar, '_lock', asyncio.Semaphore(1))
    monkeypatch.setattr(ar, 'ARLI_DUO', True)
    ar._bad_models.clear()


def test_romance_and_uncensored_pick_their_model_and_share_one_slot(monkeypatch):
    state = {'inflight': 0, 'max': 0}
    _fake(monkeypatch, state)

    async def turn(mode, text):
        ar.set_mode(mode)
        return await ar.complete([{'role': 'user', 'content': text}])

    async def both():
        return await asyncio.gather(turn('romance', 'a'), turn('uncensored', 'b'))
    out = asyncio.run(both())
    assert state['max'] == 1                                   # one Arli slot for both models
    sent = {kw['messages'][0]['content']: kw for kw in state['sent']}
    r, u = sent['a'], sent['b']
    assert r['model'] == 'Qwen3.8-27B-Dark-Scarlett-v2.0' and u['model'] == 'Qwen3.8-27B-DarkIdol-v1.1'
    assert (r['temperature'], r['top_p'], r['frequency_penalty'], r['presence_penalty']) == (0.80, 0.90, 0.08, 0.15)
    assert (u['temperature'], u['top_p'], u['frequency_penalty'], u['presence_penalty']) == (0.82, 0.90, 0.30, 0.15)   # V3.116.8
    assert r['max_tokens'] == 550 and r['extra_body']['chat_template_kwargs']['enable_thinking'] is False
    assert all('<think>' not in o[0] for o in out)           # think block cut before [GIRL] parsing
    her, npcs = npc_lines.split(out[0][0])
    assert her.startswith('Ну привет') and not npcs


def test_unknown_duo_model_falls_back_to_glm_in_the_same_turn(monkeypatch):
    state = {'inflight': 0, 'max': 0}
    _fake(monkeypatch, state, fail_model='Qwen3.8-27B-Dark-Scarlett-v2.0')
    ar.set_mode('romance')
    text, _done, _r = asyncio.run(ar.complete([{'role': 'user', 'content': 'x'}]))
    assert text and state['sent'][-1]['model'] == ar.ARLIAI_MODEL
    assert ar.model() == ar.ARLIAI_MODEL                       # remembered for BAD_MODEL_TTL
    ar._bad_models.clear()


def test_chat_service_marks_the_mode():
    src = open('services/chat_service.py', encoding='utf-8').read()
    assert "_arm.set_mode('uncensored' if _unc_on else 'romance')" in src
    assert 'cap_emoji(answer, 2)' in src


def test_personality_block_changes_with_the_character():
    old = lambda vid: 'Ты — Анна, 26 лет. Живая.\n\n' + cv.block(vid, 'Анна') + '\n\nСТИЛЬ ОБЩЕНИЯ\nобщий'
    shy = dsp.build_system(old('shy'), unc_on=False)
    dom = dsp.build_system(old('ice'), unc_on=True)
    assert '[ACTIVE PERSONALITY — STRICT OVERRIDE: Скромница — Shy / Bashful]' in shy
    assert 'я вся покраснела' in shy and 'Молчи и смотри на меня' not in shy
    assert 'Dominant / Queen' in dom and 'Молчи и смотри на меня' in dom and 'hard control' in dom
    assert pe.PRIORITY in shy and 'СТИЛЬ ОБЩЕНИЯ' not in shy and dsp.VOICE_EXAMPLES not in shy
    assert shy.index('[ACTIVE PERSONALITY') < shy.index('[ABSOLUTE IMMERSION')
    assert set(pe.VOICE_ARCH) == set(cv.VOICES)               # every voice has an archetype
    note = cv.pick_note('dom', 'Анна', unc_on=True)
    assert 'hard control' in note and 'Молчи и смотри на меня' in note and pe.PRIORITY in note


def test_emoji_capped_in_bubble_and_stripped_for_voice():
    bubble = cap_emoji('Привет 😏 ну 🔥 и что 💋👀', 2)
    assert bubble == 'Привет 😏 ну 🔥 и что'
    assert strip_emoji(bubble) == 'Привет ну и что'

import asyncio
import pathlib
import types

from services import fantasy_prompt as fp

MAIN = (pathlib.Path(__file__).resolve().parent.parent / 'main.py').read_text()
GOOD = ('PROMPT: naked except sheer black stockings, bent over a wooden table, rear view looking over shoulder, warm light\n'
        'NEG: clothes, bra, bad anatomy\nNSFW: yes')


def _patch(monkeypatch, text=None, exc=None):
    async def fake(messages, **kw):
        fake.kw, fake.msgs = kw, messages
        if exc:
            raise exc
        return types.SimpleNamespace(text=text)
    from services import llm_provider_service
    monkeypatch.setattr(llm_provider_service, 'generate_text', fake)
    return fake


def test_fewshot_shape_and_sampling(monkeypatch):
    f = _patch(monkeypatch, GOOD)
    d = asyncio.run(fp.enhance_fantasy_prompt('раком на столе в чулках', anchor='brunette, green eyes',
                                              world='medieval', chat=['ignored'], telegram_id=7))
    assert f.kw['temperature'] == 0.05 and f.kw['top_p'] == 0.5 and f.kw['max_tokens'] == 150
    roles = [m['role'] for m in f.msgs]
    assert roles == ['system'] + ['user', 'assistant'] * 5 + ['user']
    assert f.msgs[-1]['content'] == 'INPUT: раком на столе в чулках | WORLD: medieval'
    assert 'ignored' not in str(f.msgs)
    assert d['is_explicit'] and d['final_prompt'].startswith('brunette, green eyes, naked')
    assert fp.last_prompt(7) == d


def test_sanitizer_cleans_and_rejects():
    ok = fp.parse_reply('Sure!\nPROMPT: *smiles* "wearing a red dress" (laughs) standing in a bar, 红 medium shot, raw photo\nNEG: nude\nNSFW: no')
    assert ok and '*' not in ok['prompt_en'] and '"' not in ok['prompt_en'] and 'smiles' not in ok['prompt_en']
    assert not any(ord(c) > 127 for c in ok['prompt_en']) and not ok['is_explicit']
    assert fp.parse_reply('PROMPT: I want you so much, my love, come here\nNEG: x\nNSFW: yes') is None
    assert fp.parse_reply('PROMPT: too short') is None
    assert fp.parse_reply('PROMPT: ' + 'word ' * 80) is None
    assert fp.parse_reply('just chatting without format') is None
    assert fp.parse_reply('PROMPT: она сидит на диване и смотрит в окно') is None


def test_director_fallbacks(monkeypatch):
    _patch(monkeypatch, exc=asyncio.TimeoutError())
    assert asyncio.run(fp.enhance_fantasy_prompt('что угодно')) is None
    _patch(monkeypatch, 'hello darling, how was your day')
    assert asyncio.run(fp.enhance_fantasy_prompt('что угодно')) is None


def test_wired_before_qwen_with_old_route_fallback():
    i = MAIN.index('_fp.enhance_fantasy_prompt(')
    j = MAIN.index('if not _change:\n                    _change = await fantasy_service.translate_prompt', i)
    k = MAIN.index('_qwen_scene_photo(telegram_id, character_id, _change, frame_name)', j)
    assert i < j < k and "_d['final_prompt']" in MAIN[i:j]


def test_rules_keep_adult_limits():
    assert 'minor, animal, violence or force' in fp.SYSTEM

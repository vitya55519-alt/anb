import asyncio
import pathlib
import types

from services import fantasy_prompt as fp

MAIN = (pathlib.Path(__file__).resolve().parent.parent / 'main.py').read_text()


def _patch(monkeypatch, text=None, exc=None):
    async def fake(messages, **kw):
        assert kw['max_tokens'] == 320 and kw['temperature'] == 0.3
        fake.msgs = messages
        if exc:
            raise exc
        return types.SimpleNamespace(text=text)
    from services import llm_provider_service
    monkeypatch.setattr(llm_provider_service, 'generate_text', fake)
    return fake


def test_director_parses_json_and_builds_context(monkeypatch):
    f = _patch(monkeypatch, '{"prompt_en": "Rear view of her bent over a wooden table in black stockings, looking over her shoulder, warm light", '
                           '"negative_prompt_en": "dress, bra, extra limbs", "is_explicit": true, "has_custom_clothing": true}')
    d = asyncio.run(fp.enhance_fantasy_prompt('раком на столе в чулках, смотрит через плечо', anchor='brunette, green eyes',
                                              world='Medieval', chat=['she: hi'], telegram_id=7))
    assert d['is_explicit'] and 'stockings' in d['prompt_en']
    user = f.msgs[1]['content']
    assert 'ACTIVE WORLD: Medieval' in user and 'brunette' in user and 'she: hi' in user
    assert 'Do not show: dress, bra, extra limbs.' in fp.with_negative(d['prompt_en'], d['negative_prompt_en'])
    assert fp.last_prompt(7) == d


def test_director_fallbacks(monkeypatch):
    _patch(monkeypatch, exc=asyncio.TimeoutError())
    assert asyncio.run(fp.enhance_fantasy_prompt('что угодно')) is None
    _patch(monkeypatch, 'not json at all')
    assert asyncio.run(fp.enhance_fantasy_prompt('что угодно')) is None
    _patch(monkeypatch, '{"prompt_en": "на русском тоже плохо плохо", "negative_prompt_en": ""}')
    assert asyncio.run(fp.enhance_fantasy_prompt('что угодно')) is None


def test_director_wired_before_qwen_with_old_route_fallback():
    i = MAIN.index('_fp.enhance_fantasy_prompt(')
    j = MAIN.index('if not _change:\n                    _change = await fantasy_service.translate_prompt', i)
    k = MAIN.index('_qwen_scene_photo(telegram_id, character_id, _change, frame_name)', j)
    assert i < j < k


def test_rules_keep_adult_limits():
    assert 'minors, animals, force' in fp.SYSTEM and 'large natural bust' in fp.SYSTEM

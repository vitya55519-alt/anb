import asyncio
import pathlib

from services import my_world, my_world_wear as ww, personality_override as po, scene_extractor as se
from services.photo_service import PhotoRequest

ROOT = pathlib.Path(__file__).resolve().parent.parent
MAIN = (ROOT / 'main.py').read_text()
CHAT = (ROOT / 'services' / 'chat_service.py').read_text()
CHARS = (ROOT / 'services' / 'character_service.py').read_text()
HTML = (ROOT / 'webapp' / 'index.html').read_text()


def test_override_replaces_default_character_and_directive_rides_before_user_line(monkeypatch):
    monkeypatch.setattr(po, 'resolve', lambda cid, tg: {'text': 'Стерва с острым языком', 'scope': 'global'})
    d = po.style_directive('milana_01', 1)
    assert d.startswith('[STYLE DIRECTIVE - IGNORE PREVIOUS TONE') and 'Стерва с острым языком' in d
    assert 'personality_override' in CHARS and 'core_text = ' in CHARS
    assert CHAT.count('_build_prompt_for(user_id, character_id)(') == 4
    assert "{'role': 'system', 'content': _sd}" in CHAT
    assert CHAT.index("_sd = _style_directive") < CHAT.index("messages.append({\"role\": \"user\", \"content\": user_text})", CHAT.index("_sd = _style_directive"))


def test_override_prompt_has_no_default_style(monkeypatch):
    from services.character_service import build_system_prompt, get_character
    ch = get_character('milana_01')
    base = build_system_prompt(ch, '', [], character_id='milana_01')
    ov = build_system_prompt(ch, '', [], character_id='milana_01', personality_override=True)
    core = ', '.join((ch.get('personality') or {}).get('core', []))
    if core:
        assert core in base and core not in ov
    assert 'СТИЛЬ ОБЩЕНИЯ' in base and 'СТИЛЬ ОБЩЕНИЯ' not in ov and 'CHARACTER PERSONALITY' in ov


def test_presets_are_hard_instructions_and_ui_is_dark():
    assert all(len(t) > 250 for _, _, t in po.PRESETS)
    # V3.116.39: «Чёрное золото» — gold save button, warm-black field.
    assert 'linear-gradient(90deg,#a8823e,#c9a45c)' in HTML and 'background:#181512' in HTML


def test_twelve_outfits_per_world_and_last_four_skipped():
    for wid, tiers in ww.OUTFIT_TIERS.items():
        assert [len(t) for t in tiers] == [4, 4, 4] and len({o for t in tiers for o in t}) == 12, wid
        assert len(ww.WARDROBE[wid]) >= 8, wid
    key = ('rot4', 'c')
    ww._LAST_OUTFIT.pop(key, None)
    got = [ww.pick_tier_outfit('zombie', 5, key) for _ in range(4)]
    assert len(set(got)) == 4          # four picks in one tier: all four looks, no repeat
    nxt = ww.pick_tier_outfit('zombie', 5, key)
    assert nxt != got[-1]


def test_custom_world_takes_up_to_ten_outfits():
    cfg = my_world.parse_custom_config('{"custom_outfits_en": ' + str([f'o{i}' for i in range(12)]).replace("'", '"') + '}')
    assert len(cfg['custom_outfits_en']) == 10
    assert len(ww.CUSTOM_PRICES) >= 10


def test_scene_brief_fills_only_empty_fields():
    b = se.parse('noise {"location_en": "barricaded dark apartment by a broken window", "action_and_pose_en": "lying on the bed, '
                 'high angle", "clothing_en": "white men\'s shirt on bare skin", "expression_en": "teasing smile", "is_explicit": false} x')
    r = se.apply(PhotoRequest(scene='selfie'), b)
    assert r.location.startswith('barricaded') and 'white men' in r.clothing and r.customized and 'teasing smile' in r.angle
    kept = se.apply(PhotoRequest(scene='selfie', location='kitchen', clothing='red dress', angle='from behind'), b)
    assert (kept.location, kept.clothing, kept.angle) == ('kitchen', 'red dress', 'from behind')
    assert se.apply(PhotoRequest(scene='selfie'), {}) == PhotoRequest(scene='selfie')


def test_extractor_call_shape_and_failure_is_silent(monkeypatch):
    import services.llm_provider_service as L
    seen = {}

    class R:
        text = '{"location_en": "roof at sunset"}'

    async def fake(messages, **kw):
        seen.update(kw)
        return R()
    monkeypatch.setattr(L, 'generate_text', fake)
    out = asyncio.run(se.extract('скинь фото', ['a', 'b']))
    assert out['location_en'] == 'roof at sunset' and seen['temperature'] == 0.3 and seen['max_tokens'] == 200

    async def boom(messages, **kw):
        raise RuntimeError('x')
    monkeypatch.setattr(L, 'generate_text', boom)
    assert asyncio.run(se.extract('x', [])) == {}


def test_wiring_chat_flow_and_scene_button():
    assert 'scene_extractor.enrich(req, text, _recent)' in MAIN
    assert "(req.location or req.customized) and scene == 'selfie'" in MAIN
    assert 'id="sceneShot"' in HTML and 'Делаю фото по твоей сцене' in HTML

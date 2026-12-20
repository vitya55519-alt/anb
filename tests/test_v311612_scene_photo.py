"""V3.116.12: photo of the current chat scene — dynamic POV + anti-repeat."""
import asyncio
import json
import os
from pathlib import Path

os.environ.setdefault('TELEGRAM_TOKEN', '123:test')

from services import scene_photo, pov_photo  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
MAIN = (ROOT / 'main.py').read_text(encoding='utf-8')


def _run_in_ctx(fn):
    import contextvars
    return contextvars.copy_context().run(fn)


def test_seed_is_random_and_in_range():
    seeds = {scene_photo.new_seed() for _ in range(50)}
    assert len(seeds) > 45
    assert all(1 <= s <= 2_147_483_647 for s in seeds)


def test_seed_makes_spicy_idempotency_key_unique():
    from services import private_photo_service as pps
    block = {'prompt': 'same prompt', 'aspect_ratio': '3:4'}

    def plain():
        return pps._idempotency_key('m', dict(block))

    def seeded(s):
        def _f():
            scene_photo.start(s)
            return pps._idempotency_key('m', dict(block))
        return _f

    pps._spicy_pending_keys.clear()
    a, b = _run_in_ctx(plain), _run_in_ctx(plain)
    assert a == b                                    # an ordinary retry keeps its key
    k1, k2 = _run_in_ctx(seeded(111)), _run_in_ctx(seeded(222))
    assert len({a, k1, k2}) == 3                     # every live scene take is a new task
    assert _run_in_ctx(seeded(111)) == k1            # a retry of the same take reuses its key


def test_spicy_seed_field_only_behind_env(monkeypatch):
    monkeypatch.delenv('SPICYAPI_SEND_SEED', raising=False)
    assert not scene_photo.spicy_seed_enabled()
    monkeypatch.setenv('SPICYAPI_SEND_SEED', '1')
    assert scene_photo.spicy_seed_enabled()


def test_seedream_payload_gets_seed(monkeypatch):
    from services import photo_service as ps
    sent = {}

    class _Resp:
        status_code = 200
        text = '{}'

        def json(self):
            return {'images': [{'url': 'http://x/y.png'}]}

    class _Client:
        def __init__(self, *a, **k):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def post(self, url, json=None, headers=None, **k):
            sent['payload'] = json
            return _Resp()

    monkeypatch.setattr(ps, 'FAL_KEY', 'k')
    monkeypatch.setattr(ps.httpx, 'AsyncClient', _Client)

    async def go():
        scene_photo.start(4242)
        try:
            await ps._seedream_request('a woman', [], request_label='t')
        except Exception:
            pass
    asyncio.run(go())
    if 'payload' in sent:
        assert sent['payload'].get('seed') == 4242
    src = (ROOT / 'services' / 'photo_service.py').read_text(encoding='utf-8')
    assert "payload['seed'] = int(_scp.SCENE_SEED.get())" in src


def test_cache_and_pool_bypassed_for_live_scene():
    assert 'cached = None if (series or _live_scene or game_stage >= 0) else cache_get(prompt, character_id)' in MAIN
    assert '_live_scene or _hair_on or telegram_id in ADMIN_TELEGRAM_IDS) else pool_get(' in MAIN
    assert "or guest_id or _scp_pt.active()) else await asyncio.to_thread(" in MAIN
    assert not _run_in_ctx(scene_photo.active)
    assert _run_in_ctx(lambda: (scene_photo.start(), scene_photo.active())[1])


def test_pose_kneeling_oral():
    for t in ('*опускаюсь перед тобой на колени*', 'беру его в рот и смотрю на тебя', 'делаю тебе минет'):
        assert scene_photo.extract_pose(t) == 'kneel', t
    s = scene_photo.build_dynamic_scene_image_prompt(['хочу тебя', '*встаю на колени и смотрю снизу вверх*'])
    assert s['pose'] == scene_photo.POSE_KNEEL


def test_pose_on_top_and_behind_and_lying():
    assert scene_photo.extract_pose('*сажусь на тебя сверху*') == 'top'
    assert scene_photo.extract_pose('*оседлала тебя и наклонилась*') == 'top'
    assert scene_photo.extract_pose('*встаю на четвереньки и оглядываюсь*') == 'behind'
    assert scene_photo.extract_pose('возьми меня сзади') == 'behind'
    assert scene_photo.extract_pose('*ложусь на спину*') == 'lying'
    assert scene_photo.extract_pose('просто болтаем о погоде') == ''


def test_latest_message_wins():
    s = scene_photo.build_dynamic_scene_image_prompt(['*сажусь сверху*', 'ммм', '*теперь на колени*'])
    assert s['pose_key'] == 'kneel'


def test_world_location_background():
    world = {'world_id': 'new_world_colonies', 'location_key': 'captain_cabin'}
    s = scene_photo.build_dynamic_scene_image_prompt(['*сажусь сверху*'], world=world, uncensored=True)
    assert 'captain cabin' in s['place'] and 'SCENE PLACE' in s['lines']
    med = scene_photo.build_dynamic_scene_image_prompt(['*на коленях*'], world={'world_id': 'medieval',
                                                                                  'location_key': 'hayloft'})
    assert 'hay' in med['place'].lower()
    p = pov_photo.apply('OUTFIT: x\nCAMERA/POSE: standing', {'nude': True, 'mood': 'aroused', 'scene': s})
    assert scene_photo.POSE_TOP in p and 'captain cabin' in p and 'standing' not in p


def test_uncensored_nude_vs_named_clothing_vs_romance():
    assert scene_photo.build_dynamic_scene_image_prompt(['*на коленях*'], uncensored=True)['body'] == scene_photo.NUDE_TAGS
    c = scene_photo.build_dynamic_scene_image_prompt(['*задрала платье и села сверху*'], uncensored=True)
    assert c['body'] == 'lifted dress, exposed breasts, bare thighs'
    r = scene_photo.build_dynamic_scene_image_prompt(['*на коленях*'], uncensored=False)
    assert 'nude' not in r['body'] and 'no full nudity' in r['body']
    # nude is still gated by the private 18+ gate: a non-nude POV context keeps her dressed
    s = scene_photo.build_dynamic_scene_image_prompt(['*на коленях*'], uncensored=True)
    assert 'completely nude' not in pov_photo.apply('X', {'nude': False, 'scene': s})


def test_negative_has_no_second_person():
    for w in ('two people', 'man in frame', 'male body', 'extra hands', 'distorted face', 'missing neck'):
        assert w in scene_photo.NEGATIVE and w in pov_photo.POV_NEGATIVE


def test_llm_fallback_when_no_pose(monkeypatch):
    assert scene_photo.needs_llm(['гладит мои волосы'])

    class R:
        text = 'sitting on the edge of the bed, one hand in her hair, shy smile, shirt slipping off one shoulder ' * 3

    async def fake(*a, **k):
        assert k.get('purpose') == 'scene_pose'
        return R()
    import services.llm_provider_service as lps
    monkeypatch.setattr(lps, 'generate_text', fake)
    tags = asyncio.run(scene_photo.llm_pose('*сажусь на край кровати*'))
    assert 0 < len(tags.split()) <= 25
    s = scene_photo.build_dynamic_scene_image_prompt(['*гладит волосы*'], llm_tags=tags)
    assert s['pose'].startswith('first-person POV, sitting')


def test_trigger_only_in_uncensored():
    for t in ('покажи', '*целую тебя* покажи как ты это делаешь', 'скинь фото', 'хочу увидеть', 'сфоткай себя'):
        assert scene_photo.triggered(t, uncensored=True), t
        assert not scene_photo.triggered(t, uncensored=False), t
    assert not scene_photo.triggered('как прошёл день?', uncensored=True)
    assert "_scp0.triggered(text, uncensored=_unc_mode)" in MAIN
    assert "pov_ctx['scene'] = await _scp.prepare(" in MAIN


def test_prepare_uses_recent_messages_and_seed(monkeypatch):
    import services.memory_service as ms
    import services.scene_memory as sm
    import services.my_world as mw

    class M:
        def __init__(self, c):
            self.content = c
    monkeypatch.setattr(ms, 'get_recent_messages', lambda u, c, n: [M('привет'), M('*сажусь на тебя сверху*')])
    monkeypatch.setattr(sm, 'get_state', lambda u, c: 'в каюте, она без одежды')
    monkeypatch.setattr(mw, 'get_world', lambda t, c: {'world_id': 'new_world_colonies',
                                                       'location_key': 'governor_hacienda'})

    async def go():
        s = await scene_photo.prepare(1, 1, 'anna', 'покажи', uncensored=True, mood='aroused')
        return s, scene_photo.SCENE_SEED.get()
    s, seed = asyncio.run(go())
    assert s['pose_key'] == 'top' and 'hacienda' in s['place'] and seed > 0
    json.dumps(s)

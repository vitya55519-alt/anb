"""V3.116.61: the «🌸 Аниме» tab — the same heroines drawn as anime on NanoGPT; opening one from the tab draws
her photos as anime for this user (same chat and memory)."""
import asyncio
import base64
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
HTML = (ROOT / 'webapp' / 'index.html').read_text(encoding='utf-8')
MAIN = (ROOT / 'main.py').read_text(encoding='utf-8')


@pytest.fixture(autouse=True)
def _db(tmp_path, monkeypatch):
    from services import db as dbm
    from models.app_models import Base
    Base.metadata.create_all(dbm.engine)
    from services import anime_art
    monkeypatch.setattr(anime_art, 'CACHE_DIR', tmp_path / 'anime')
    anime_art._MODE.clear()
    anime_art._IDS = None
    yield


PNG = base64.b64decode(
    'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==')


def test_mode_is_per_user_and_heroine():
    from services import anime_art
    assert anime_art.is_on(11, 'vika_01') is False
    assert anime_art.set_mode(11, 'vika_01', True) is True
    anime_art._MODE.clear()
    assert anime_art.is_on(11, 'vika_01') is True
    assert anime_art.is_on(12, 'vika_01') is False
    assert anime_art.is_on(11, 'lexi_01') is False
    assert anime_art.on_ids(11) == {'vika_01'}
    anime_art.set_mode(11, 'vika_01', False)
    anime_art._MODE.clear()
    assert anime_art.is_on(11, 'vika_01') is False
    assert anime_art.on_ids(11) == set()


def test_photo_style_follows_his_choice(monkeypatch):
    from services import anime_art, photo_service, spend_service
    anime_art.set_mode(21, 'vika_01', True)
    spend_service.set_spend_user(22)
    assert photo_service.art_style('vika_01') != 'anime_v'
    spend_service.set_spend_user(21)
    try:
        assert photo_service.art_style('vika_01') == 'anime_v'
        out = photo_service.apply_art_style('photo of her in the kitchen', 'vika_01')
        assert out.startswith(photo_service.ANIME_VERSION_HEAD)
        assert 'adult woman' in photo_service.ANIME_VERSION_HEAD
    finally:
        spend_service.set_spend_user(0)


def test_build_all_draws_missing_and_restores_from_db(monkeypatch, tmp_path):
    from services import anime_art, nanogpt_route
    monkeypatch.setattr(nanogpt_route, 'api_key', lambda: 'k')
    monkeypatch.setattr(anime_art, '_source', lambda cid: (b'src', 'image/jpeg'))
    calls = []

    async def fake_draw(src, ctype, key, model):
        calls.append(model)
        return PNG

    monkeypatch.setattr(anime_art, '_draw', fake_draw)
    res = asyncio.run(anime_art.build_all(['a_01', 'b_01']))
    assert res == {'done': 2, 'failed': [], 'skipped': 0, 'errors': {}}
    assert anime_art.ready_ids() >= {'a_01', 'b_01'}
    res = asyncio.run(anime_art.build_all(['a_01', 'b_01']))
    assert res['skipped'] == 2 and len(calls) == 2
    # the disk is wiped on redeploy — the card comes back from PostgreSQL
    for f in (tmp_path / 'anime').glob('*'):
        f.unlink()
    p = anime_art.card_path('a_01')
    assert p and p.suffix == '.png' and p.read_bytes() == PNG
    assert anime_art.card_path('../x') is None


def test_subscription_model_first_then_fallback_and_reason(monkeypatch):
    from services import anime_art, nanogpt_route
    assert anime_art.models()[0] == 'qwen-image'  # in the NanoGPT subscription
    monkeypatch.setattr(anime_art, 'models', lambda: ['qwen-image', 'bytedance/seedream-v5.5/edit'])
    monkeypatch.setattr(nanogpt_route, 'api_key', lambda: 'k')
    monkeypatch.setattr(anime_art, '_source', lambda cid: (b'src', 'image/jpeg'))
    tried = []

    async def first_fails(src, ctype, key, model):
        tried.append(model)
        if model == 'qwen-image':
            raise RuntimeError('402 insufficient balance')
        return PNG

    monkeypatch.setattr(anime_art, '_draw', first_fails)
    res = asyncio.run(anime_art.build_all(['c_01']))
    assert res['done'] == 1 and tried == ['qwen-image', 'bytedance/seedream-v5.5/edit']

    async def all_fail(src, ctype, key, model):
        raise RuntimeError('402 insufficient balance')

    monkeypatch.setattr(anime_art, '_draw', all_fail)
    res = asyncio.run(anime_art.build_all(['d_01']))
    assert res['failed'] == ['d_01'] and '402 insufficient balance' in res['errors']['d_01']
    assert 'qwen-image' in res['errors']['d_01']


def test_prompt_keeps_her_an_adult():
    from services import anime_art
    assert 'adult woman' in anime_art.PROMPT and 'never childlike' in anime_art.PROMPT
    # owner's reference: glossy semi-realistic visual-novel anime, not flat cel-shading
    assert 'glossy semi-realistic anime' in anime_art.PROMPT and 'not flat cel-shading' in anime_art.PROMPT


def test_routes_and_admin_command():
    assert "add_get('/webapp/anime/{character_id}', _webapp_anime_card)" in MAIN
    assert "add_post('/webapp/api/anime_mode', _webapp_api_anime_mode)" in MAIN
    assert "Command('anime_build')" in MAIN
    i = MAIN.index('async def admin_anime_build')
    assert 'ADMIN_TELEGRAM_IDS' in MAIN[i:i + 600]
    j = MAIN.index('async def _webapp_api_anime_mode')
    assert "'not_ready'" in MAIN[j:j + 1500]
    k = MAIN.index('async def admin_anime_build')
    assert "res.get('errors')" in MAIN[k:k + 2500] and 'answer_photo' in MAIN[k:k + 2500]


def test_frontend_tab():
    assert 'id="segAnime"' in HTML
    assert HTML.count('seg_anime:') == 8 and HTML.count('anime_hint:') == 8
    assert "CHAR_SEG === 'anime'" in HTML
    assert '/webapp/api/anime_mode' in HTML
    assert 'shots = animeView ? [c.anime_card]' in HTML

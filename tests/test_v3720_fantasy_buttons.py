"""V3.72.0: «✨ Фантазия» — three paid buttons (photo 250 / video 5 s 400 / video 10 s 800),
bought peaches only, RU->EN prompt, LTX 2.3 Spicy 480p 9:16, refund on failure."""
import asyncio
import os
from pathlib import Path
from types import SimpleNamespace

os.environ.setdefault("TELEGRAM_TOKEN", "123456:test-fake-token-for-static-tests-only")
os.environ.setdefault("OPENAI_API_KEY", "sk-test-fake-for-static-tests-only")
os.environ["DATABASE_URL"] = "sqlite:///:memory:"

import pytest  # noqa: E402
from sqlalchemy import select  # noqa: E402
from models.waifu_models import Base  # noqa: E402
from services.db import engine, SessionLocal  # noqa: E402

Base.metadata.create_all(engine)

import config  # noqa: E402
from models.app_models import ImageSpend, User  # noqa: E402
from services import fantasy_service, spicy_video_service as svc  # noqa: E402
from services.cloud_video_service import CloudVideoError  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
MAIN = (ROOT / 'main.py').read_text(encoding='utf-8')
SPA = (ROOT / 'webapp' / 'index.html').read_text(encoding='utf-8')
WR = (ROOT / 'services' / 'weekly_report.py').read_text(encoding='utf-8')


def _user(tid, paid=0, bonus=0):
    with SessionLocal() as s:
        s.add(User(telegram_id=str(tid), photo_credits=paid, bonus_peaches=bonus))
        s.commit()


def _bal(tid):
    with SessionLocal() as s:
        u = s.scalar(select(User).where(User.telegram_id == str(tid)))
        return int(u.photo_credits or 0), int(u.bonus_peaches or 0)


def test_prices_are_constants():
    assert (config.FANTASY_PHOTO_PEACHES, config.FANTASY_VIDEO_5S_PEACHES,
            config.FANTASY_VIDEO_10S_PEACHES) == (250, 400, 800)
    assert fantasy_service.price('photo') == 250
    assert fantasy_service.price('video5') == 400 and fantasy_service.seconds('video5') == 5
    assert fantasy_service.price('video10') == 800 and fantasy_service.seconds('video10') == 10


@pytest.mark.parametrize('kind,amount', [('photo', 250), ('video5', 400), ('video10', 800)])
def test_charge_takes_paid_peaches_only(kind, amount):
    tid = 7200000 + amount
    _user(tid, paid=amount + 5, bonus=10_000)
    assert fantasy_service.charge(tid, kind) is True
    assert _bal(tid) == (5, 10_000)  # bonus wallet untouched


@pytest.mark.parametrize('kind', ['photo', 'video5', 'video10'])
def test_only_bonus_peaches_is_refused(kind):
    tid = 7201000 + len(kind)
    _user(tid, paid=0, bonus=100_000)
    assert fantasy_service.charge(tid, kind) is False
    assert _bal(tid) == (0, 100_000)


class _Res:
    def __init__(self, text):
        self.text = text


def _patch_spicy(monkeypatch, state='failed'):
    calls = []

    async def fake_call(method, path, **kw):
        calls.append((method, path, kw))
        if method == 'POST':
            return {'taskId': 't1'}
        return {'state': state, 'errorCode': 'boom'}

    async def no_sleep(*a, **k):
        return None

    import services.private_photo_service as pps
    monkeypatch.setattr(pps, '_spicyapi_call', fake_call)
    monkeypatch.setattr(svc, 'SPICYAPI_KEY', 'k')
    monkeypatch.setattr(svc, 'PUBLIC_BASE_URL', 'https://x.test')
    monkeypatch.setattr(asyncio, 'sleep', no_sleep)
    return calls


@pytest.mark.parametrize('kind,secs', [('video5', 5), ('video10', 10)])
def test_translation_precedes_ltx_call_480p_vertical(monkeypatch, kind, secs):
    calls = _patch_spicy(monkeypatch)
    import services.llm_provider_service as llm

    async def fake_gen(messages, **kw):
        assert 'Russian' in messages[0]['content']
        return _Res('she slowly takes off her red dress by the window')

    monkeypatch.setattr(llm, 'generate_text', fake_gen)
    frame = b'\x89PNG-reference-frame'
    with pytest.raises(CloudVideoError):
        asyncio.run(fantasy_service.render_video(
            frame, 'image/png', 'она медленно снимает красное платье у окна', '01_anna', kind, 7202000))
    create = next(c for c in calls if c[0] == 'POST')
    body = create[2]['json']
    assert body['model'] == config.SPICYAPI_FANTASY_VIDEO_MODEL
    inp = body['input']
    assert inp['resolution'] == '480p' and 'aspect_ratio' not in inp  # API: not a supported field
    assert inp['duration_seconds'] == secs
    assert 'red dress by the window' in inp['prompt']
    assert 'платье' not in inp['prompt']  # translated, not raw Russian
    assert 'Action:' in inp['prompt'] and 'same adult woman' in inp['prompt']  # appearance anchor first
    # the reference frame (heroine / card photo) is what SpicyAPI is handed
    token = inp['image_url'].rsplit('/', 1)[-1]
    assert svc.parked_frame(token)[0] == frame


def test_failed_render_is_logged_not_successful_and_refund_is_idempotent(monkeypatch):
    _patch_spicy(monkeypatch)
    tid = 7203000
    _user(tid, paid=800)
    assert fantasy_service.charge(tid, 'video10') is True
    assert _bal(tid)[0] == 0
    with pytest.raises(CloudVideoError):
        asyncio.run(fantasy_service.render_video(b'img', 'image/png', 'hello', '01_anna', 'video10', tid))
    with SessionLocal() as s:
        row = s.scalars(select(ImageSpend).where(ImageSpend.telegram_id == tid)).all()[-1]
    assert row.engine == 'spicyapi_video' and row.source == 'fantasy_video_10s'
    assert row.success is False and abs(row.cost_usd - 0.19) < 1e-6
    fantasy_service.refund(tid, 'video10', 'job-1')
    fantasy_service.refund(tid, 'video10', 'job-1')  # second call is a no-op
    assert _bal(tid) == (800, 0)  # back to the BOUGHT wallet, once


def test_five_second_spend_is_95_mills(monkeypatch):
    _patch_spicy(monkeypatch)
    tid = 7204000
    with pytest.raises(CloudVideoError):
        asyncio.run(fantasy_service.render_video(b'img', 'image/png', 'hi', '01_anna', 'video5', tid))
    with SessionLocal() as s:
        row = s.scalars(select(ImageSpend).where(ImageSpend.telegram_id == tid)).all()[-1]
    assert row.source == 'fantasy_video_5s' and abs(row.cost_usd - 0.095) < 1e-6


def test_endpoint_wiring():
    h = MAIN[MAIN.index('async def _webapp_api_chat_fantasy'):MAIN.index('async def _webapp_media(request')]
    assert "add_post('/webapp/api/chat/fantasy'" in MAIN
    # gates: age, consent, server-side character check, charge before render, refund on failure
    assert 'is_adult_confirmed(telegram_id)' in h and 'adult_required' in h
    assert 'has_accepted(telegram_id)' in h and 'get_card(character_id)' in h
    assert h.index('fantasy_service.charge') < h.index('_webapp_media_hot')
    assert 'fantasy_service.refund' in h and "await _fail(" in h
    # frame: the card's own photo first (owner-scoped), then the heroine's canonical portrait
    assert h.index('chat_media_file_path') < h.index('character_photo')
    # delivery to WebApp history and to the bot chat
    assert "media_kind=media_kind" in h and 'bot.send_video' in h and 'bot.send_photo' in h
    assert 'asyncio.shield' in h
    assert "'fantasy_video_delivered'" in h  # lands in the daily «видео X» line


def test_spa_card_buttons_and_wait_bubble():
    assert "grid-template-columns: 1fr 1fr; gap: 6px;" in SPA
    for label in ('📸 Фото · 250 🍑', '🎬 Живое видео · 400 🍑', '🎞 Длинное · 800 🍑',
                  '📸 Photo · 250 🍑', '🎬 Live video · 400 🍑', '🎞 Longer · 800 🍑'):
        assert label in SPA
    assert 'Я настраиваю кадр... 📸' in SPA and 'Ещё пара секунд — уже почти готово 😉' in SPA
    assert 'Setting up the shot... 📸' in SPA and 'Just a couple more seconds — almost ready 😉' in SPA
    assert '6000 + Math.floor(Math.random() * 2000)' in SPA  # 6-8 s rotation, client only
    assert "quickBuy('photo', () => fanRun(id, kind))" in SPA
    assert "/webapp/api/chat/fantasy" in SPA
    # the old unpriced video rows are gone from the 18+ sheet
    assert "['circle', L.hot_circle" not in SPA and "['video', L.hot_video" not in SPA


def test_weekly_report_has_fantasy_line():
    assert 'фантазия: фото' in WR and 'видео 5с' in WR and 'видео 10с' in WR
    assert 'fantasy_v5s_delivered' in WR and 'fantasy_v10s_delivered' in WR

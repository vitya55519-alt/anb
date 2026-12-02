"""V3.73.0: 📎 in «✨ Фантазия» — only HER photos of THIS chat, server-checked."""
import asyncio
import os
from pathlib import Path

os.environ.setdefault("TELEGRAM_TOKEN", "123456:test-fake-token-for-static-tests-only")
os.environ.setdefault("OPENAI_API_KEY", "sk-test-fake-for-static-tests-only")
os.environ["DATABASE_URL"] = "sqlite:///:memory:"

import pytest  # noqa: E402
from sqlalchemy import select  # noqa: E402
from models.waifu_models import Base  # noqa: E402
from services.db import engine, SessionLocal  # noqa: E402

Base.metadata.create_all(engine)

from models.app_models import Message, User  # noqa: E402
from services import fantasy_service, spicy_video_service as svc, webapp_service  # noqa: E402
from services.cloud_video_service import CloudVideoError  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SPA = (ROOT / 'webapp' / 'index.html').read_text(encoding='utf-8')
MAIN = (ROOT / 'main.py').read_text(encoding='utf-8')


def _setup(tid):
    with SessionLocal() as s:
        u = User(telegram_id=str(tid), photo_credits=0, bonus_peaches=0)
        s.add(u)
        s.commit()
        return u.id


def _photo(uid, cid, name, kind='photo', role='assistant'):
    with SessionLocal() as s:
        s.add(Message(user_id=uid, character_id=cid, role=role, content='x', media_kind=kind,
                      media_url=f'/webapp/media/{name}'))
        s.commit()


def test_gallery_is_filtered_by_user_and_character(monkeypatch):
    a = _setup(7210001)
    other = _setup(7210002)
    _photo(a, 'anna', 'anna1.jpg')
    _photo(a, 'anna', 'anna2.jpg')
    _photo(a, 'lana', 'lana1.jpg')
    _photo(a, 'agata', 'agata1.jpg')
    _photo(other, 'anna', 'foreign.jpg')
    monkeypatch.setattr(webapp_service, 'chat_media_file_path', lambda t, n: Path('/tmp') / n)
    got = fantasy_service.her_photos(7210001, 'anna')
    assert got == ['/webapp/media/anna2.jpg', '/webapp/media/anna1.jpg']  # newest first, only Anna
    assert fantasy_service.her_photos(7210001, 'lana') == ['/webapp/media/lana1.jpg']
    assert fantasy_service.her_photos(7210002, 'lana') == []


def test_gallery_is_capped_at_40(monkeypatch):
    uid = _setup(7210003)
    for i in range(55):
        _photo(uid, 'anna', f'p{i}.jpg')
    monkeypatch.setattr(webapp_service, 'chat_media_file_path', lambda t, n: Path('/tmp') / n)
    assert len(fantasy_service.her_photos(7210003, 'anna')) == 40


def test_foreign_or_other_heroine_frame_is_rejected():
    a = _setup(7210004)
    b = _setup(7210005)
    _photo(a, 'anna', 'mine.jpg')
    _photo(a, 'lana', 'lana.jpg')
    _photo(b, 'anna', 'theirs.jpg')
    assert fantasy_service.frame_is_hers(a, 'anna', 'mine.jpg') is True
    assert fantasy_service.frame_is_hers(a, 'anna', 'lana.jpg') is False     # another heroine
    assert fantasy_service.frame_is_hers(a, 'anna', 'theirs.jpg') is False   # another user's frame
    assert fantasy_service.frame_is_hers(a, 'anna', 'missing.jpg') is False
    # the endpoint refuses before charging anything
    h = MAIN[MAIN.index('async def _webapp_api_chat_fantasy'):MAIN.index('async def _webapp_api_fantasy_photos')]
    assert h.index('frame_is_hers') < h.index('fantasy_service.charge')
    assert "'error': 'bad_frame'" in h


@pytest.mark.parametrize('kind,secs', [('video5', 5), ('video10', 10)])
def test_ltx_runs_on_the_picked_photo_and_failure_refunds(monkeypatch, kind, secs):
    calls = []

    async def fake_call(method, path, **kw):
        calls.append((method, kw))
        return {'taskId': 't'} if method == 'POST' else {'state': 'failed', 'errorCode': 'x'}

    async def no_sleep(*a, **k):
        return None

    import services.private_photo_service as pps
    monkeypatch.setattr(pps, '_spicyapi_call', fake_call)
    monkeypatch.setattr(svc, 'SPICYAPI_KEY', 'k')
    monkeypatch.setattr(svc, 'PUBLIC_BASE_URL', 'https://x.test')
    monkeypatch.setattr(asyncio, 'sleep', no_sleep)
    tid = 7210100 + secs
    uid = _setup(tid)
    with SessionLocal() as s:
        s.get(User, uid).photo_credits = fantasy_service.price(kind)
        s.commit()
    assert fantasy_service.charge(tid, kind) is True
    picked = b'picked-photo-bytes'
    with pytest.raises(CloudVideoError):
        asyncio.run(fantasy_service.render_video(picked, 'image/jpeg', 'hello', 'anna', kind, tid))
    inp = next(kw for m, kw in calls if m == 'POST')['json']['input']
    assert inp['resolution'] == '480p' and inp['duration_seconds'] == secs
    assert svc.parked_frame(inp['image_url'].rsplit('/', 1)[-1])[0] == picked
    fantasy_service.refund(tid, kind, f'job-{tid}')
    with SessionLocal() as s:
        assert s.scalar(select(User.photo_credits).where(User.telegram_id == str(tid))) == fantasy_service.price(kind)


def test_no_reference_means_a_seed_frame_not_the_avatar():
    h = MAIN[MAIN.index('async def _webapp_api_chat_fantasy'):MAIN.index('async def _webapp_api_fantasy_photos')]
    assert 'character_photo' not in h
    assert "set_spend_source('fantasy_video_seed')" in h
    assert h.index("fantasy_video_seed") < h.index('fantasy_service.render_video')


def test_spa_sheet_and_strip_name_the_heroine_and_have_no_upload():
    assert 'fan_pick_h: \'Frames with {n}\'' in SPA and "fan_pick_h: 'Кадры с {n}'" in SPA
    assert "L.fan_pick_empty.replace('{n}', CHAT.name || '')" in SPA
    assert "L.fan_ref.replace('{n}', CHAT.name || '')" in SPA
    assert 'grid-template-columns: repeat(3, 1fr)' in SPA
    assert 'type="file"' not in SPA.split('id="wishPanel"')[1].split('id="capPaneGifts"')[0]

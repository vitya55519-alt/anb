"""V3.71.6: blurred in-chat photo (29 ₽ / 1 peach) and the 15-minute 149 ₽ offer
after «Без цензуры»."""
import io
import os
from datetime import datetime, timedelta
from pathlib import Path

os.environ.setdefault("TELEGRAM_TOKEN", "123456:test-fake-token-for-static-tests-only")
os.environ.setdefault("OPENAI_API_KEY", "sk-test-fake-for-static-tests-only")
os.environ["DATABASE_URL"] = "sqlite:///:memory:"

from sqlalchemy import select  # noqa: E402
from models.waifu_models import Base  # noqa: E402
from services.db import engine, SessionLocal  # noqa: E402

Base.metadata.create_all(engine)

import config  # noqa: E402
from models.app_models import ProductEvent, StarTransaction, Subscription, User  # noqa: E402
from services import blur_tease, payments, uncensored_oto  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
MAIN = (ROOT / 'main.py').read_text(encoding='utf-8')
SPA = (ROOT / 'webapp' / 'index.html').read_text(encoding='utf-8')
WR = (ROOT / 'services' / 'weekly_report.py').read_text(encoding='utf-8')


def _user(tid: int, credits: int = 0) -> int:
    with SessionLocal() as s:
        u = User(telegram_id=str(tid), photo_credits=credits)
        s.add(u)
        s.commit()
        return u.id


def _event(uid, name, at=None, meta='{}'):
    with SessionLocal() as s:
        s.add(ProductEvent(user_id=uid, event_name=name, metadata_json=meta,
                           created_at=at or datetime.utcnow()))
        s.commit()


def test_blur_is_pillow_gaussian_28_and_costs_no_render():
    from PIL import Image
    assert config.BLUR_TEASE_RADIUS == 28 and config.BLUR_TEASE_RUB == 29
    src = io.BytesIO()
    img = Image.new('RGB', (200, 300), (255, 255, 255))
    for x in range(0, 200, 10):
        for y in range(300):
            img.putpixel((x, y), (0, 0, 0))
    img.save(src, 'PNG')
    src.seek(0)
    out = blur_tease.blur_bytes(src)
    res = Image.open(io.BytesIO(out)).convert('L')
    px = [res.getpixel((x, 150)) for x in range(40, 160)]
    assert max(px) - min(px) < 40  # stripes are gone
    body = MAIN.split('async def _maybe_blur_tease')[1].split('async def _blur_render')[0]
    assert 'generate_private_photo' not in body and 'spicy' not in body.lower()
    assert 'cached_file_id' in body and 'remember_file_id' in body


def test_blur_eligibility_cooldown_and_premium():
    uid = _user(971601)
    import services.blur_tease as bt
    bt.messages_with = lambda tid, cid: 7
    try:
        assert bt.eligible(971601, 'vika_01', adult=True, premium=False)
        assert not bt.eligible(971601, 'vika_01', adult=False, premium=False)
        assert not bt.eligible(971601, 'vika_01', adult=True, premium=True)
        assert not bt.eligible(971601, 'vika_01', adult=True, premium=False, in_duo=True)
        _event(uid, 'blur_tease_shown')
        assert not bt.eligible(971601, 'vika_01', adult=True, premium=False)
        bt.messages_with = lambda tid, cid: 3
        assert not bt.eligible(971601, 'x', adult=True, premium=False)
    finally:
        del bt.messages_with  # back to the module function via reload below
        import importlib
        importlib.reload(bt)


def test_blur_tease_claim_is_single_use():
    tid = 971602
    _user(tid)
    tease_id = blur_tease.create(tid, 'vika_01')
    assert blur_tease.get(tid, 'nope') is None
    assert blur_tease.claim(tid, tease_id)['character_id'] == 'vika_01'
    assert blur_tease.claim(tid, tease_id) is None
    blur_tease.release(tid, tease_id)
    assert blur_tease.claim(tid, tease_id)


def test_oto_once_window_and_premium():
    tid = 971603
    uid = _user(tid)
    assert uncensored_oto.can_show(tid, premium=False)
    assert not uncensored_oto.can_show(tid, premium=True)
    assert uncensored_oto.mark_shown(tid)
    assert not uncensored_oto.mark_shown(tid)
    assert not uncensored_oto.can_show(tid, premium=False)
    assert uncensored_oto.is_active(tid)
    assert 14 * 60 <= uncensored_oto.seconds_left(tid) <= 15 * 60
    tid2 = 971604
    uid2 = _user(tid2)
    _event(uid2, 'uncensored_oto_shown', at=datetime.utcnow() - timedelta(minutes=16))
    assert not uncensored_oto.is_active(tid2) and uncensored_oto.seconds_left(tid2) == 0


def test_oto_payment_grants_week_from_end_of_premium_and_five_photos():
    tid = 971605
    uid = _user(tid, 0)
    future = datetime.utcnow() + timedelta(days=3)
    with SessionLocal() as s:
        s.add(Subscription(user_id=uid, plan='premium', status='active', stars_amount=0,
                           started_at=datetime.utcnow(), expires_at=future, telegram_charge_id='seed-971605'))
        s.commit()
    payments.record_payment(tid, 'uncensored_oto_149', 0, 'platega:oto1', provider='platega',
                            provider_payload='amount=149')
    payments.record_payment(tid, 'uncensored_oto_149', 0, 'platega:oto1', provider='platega',
                            provider_payload='amount=149')  # duplicate webhook
    with SessionLocal() as s:
        subs = s.scalars(select(Subscription).where(Subscription.user_id == uid).order_by(Subscription.expires_at)).all()
        assert len(subs) == 2
        assert abs((subs[-1].expires_at - (future + timedelta(days=7))).total_seconds()) < 5
        assert s.get(User, uid).photo_credits == 5 * config.PEACH_SCALE
        names = [e for e in s.scalars(select(ProductEvent.event_name).where(ProductEvent.user_id == uid)).all()]
        assert names.count('uncensored_oto_paid') == 1


def test_blur_payment_is_a_ledger_row_with_event():
    tid = 971606
    uid = _user(tid)
    payments.record_payment(tid, 'blur_photo_29', 0, 'platega:blur1', provider='platega',
                            provider_payload='amount=29')
    with SessionLocal() as s:
        row = s.scalar(select(StarTransaction).where(StarTransaction.telegram_charge_id == 'platega:blur1'))
        assert row.product == 'blur_photo_29'
        assert s.scalar(select(ProductEvent.id).where(
            ProductEvent.user_id == uid, ProductEvent.event_name == 'blur_tease_unlocked'))


def test_prices_aligned_to_one_dollar_and_blur_300_peaches():
    assert config.UNCENSORED_UNLOCK_RUB == 50 and config.UNCENSORED_UNLOCK_STARS == 75
    assert config.UNCENSORED_UNLOCK_USD == 1 and round(config.UNCENSORED_UNLOCK_USD * config.ROI_USD_RUB) == 90
    assert config.BLUR_TEASE_PEACHES == 200
    assert 'вместо 249 ₽' in uncensored_oto.TEXT_RU and '299' not in uncensored_oto.TEXT_RU
    assert 'вместо 249 ₽' in SPA and '299 ₽ ' not in SPA.split('function openOtoSheet')[1][:2500]
    assert 'BLUR_TEASE_PEACHES' in MAIN.split('async def blur_unlock_peach')[1].split('async def blur_unlock_rub')[0]
    assert '>= BLUR_TEASE_PEACHES' in MAIN and 'Открыть фото · {BLUR_TEASE_PEACHES} 🍑' in MAIN


def test_bot_wiring_prices_callbacks_and_webhook():
    assert "product == 'blur_photo_29'" in MAIN and "product == 'uncensored_oto_149'" in MAIN
    for cb in ("blur_unlock_peach:", "blur_unlock_rub:", "'oto:buy'", "'oto:no'", "credits:open"):
        assert cb in MAIN
    assert "_spawn_background(_after_oto_paid(" in MAIN
    assert "_spawn_background(_blur_unlock_after_rub(" in MAIN
    assert "await _send_oto_card(telegram_id)" in MAIN
    assert "Забрать за {UNCENSORED_OTO_RUB} ₽" in MAIN
    render = MAIN.split('async def _blur_render')[1].split('@dp.callback_query(F.data.startswith(\'blur_unlock_peach')[0]
    assert "set_spend_source', lambda _s: None)('blur_unlock')" in render
    assert 'edit_message_media' in render and 'save_message' in render and 'spend_peaches' not in render
    assert "paid_only=True" in MAIN.split('async def blur_unlock_peach')[1].split('async def blur_unlock_rub')[0]
    # the open frame is never blocked by the daily cap or the wall
    assert 'photo_cap' not in render and 'free_photo_spend_today' not in render
    # expiry is checked before an invoice exists, in the bot and in the app
    assert MAIN.count('oto.EXPIRED_RU') >= 3 or MAIN.count('_oto.EXPIRED_RU') >= 1
    assert "'blur_unlock'" in (ROOT / 'services' / 'spend_service.py').read_text(encoding='utf-8')


def test_webapp_timer_and_endpoints():
    assert "add_get('/webapp/api/oto'" in MAIN and "add_post('/webapp/api/oto/pay'" in MAIN
    assert "status=410" in MAIN
    assert 'function openOtoSheet' in SPA and '_otoFmt' in SPA and "checkOto(true)" in SPA
    assert 'Время спецпредложения истекло' in SPA


def test_weekly_report_lines_and_events():
    for s in ('блюр-фото в чате (200 🍑): показ', 'апселл 149 ₽ после «Без цензуры»: показ',
              "'blur_tease_shown'", "'uncensored_oto_paid'", 'blur_tease_unlocked'):
        assert s in WR

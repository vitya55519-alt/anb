"""V3.73.5: soft nudge for an opened-and-unpaid invoice (uncensored_unlock / peach packs)."""
import datetime as dt
import json
import uuid
from pathlib import Path

import pytest
from sqlalchemy import select

import config
from models.app_models import ProductEvent, StarTransaction
from services import abandoned_checkout as AC
from services import push_governor as G
from services.db import SessionLocal

ROOT = Path(__file__).resolve().parents[1]


def _now():
    return dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)


def _user():
    from services.user_service import ensure_user
    tid = 817270000 + uuid.uuid4().int % 99999
    return tid, ensure_user(tid, 'Аня')


def _event(uid, name, minutes_ago, **meta):
    with SessionLocal() as s:
        s.add(ProductEvent(user_id=uid, event_name=name, metadata_json=json.dumps(meta),
                           created_at=_now() - dt.timedelta(minutes=minutes_ago)))
        s.commit()


def _mine(uid):
    return [c for c in AC.candidates() if c['uid'] == uid]


@pytest.fixture(autouse=True)
def _daytime(monkeypatch):
    monkeypatch.setattr(G, 'local_hour', lambda tz=None: 14)


def test_nudge_is_due_after_fifteen_minutes_not_before():
    _, uid = _user()
    _event(uid, 'uncensored_checkout', 10, method='platega')
    assert _mine(uid) == []                                   # 10 min: too early
    _, uid2 = _user()
    _event(uid2, 'uncensored_checkout', 17, method='stars')
    got = _mine(uid2)
    assert len(got) == 1 and got[0]['product'] == 'uncensored_unlock'
    _, uid3 = _user()
    _event(uid3, 'webapp_pay_link', 18, product='peach_pack_10', method='sbp')
    assert [c['product'] for c in _mine(uid3)] == ['peach_pack_10']
    assert AC.ABANDONED_CHECKOUT_DELAY_SEC == 900


def test_paid_inside_the_window_cancels_it():
    tid, uid = _user()
    _event(uid, 'uncensored_checkout', 17, method='platega')
    from services.payments import record_payment
    record_payment(tid, 'uncensored_unlock', 0, 'abn-' + uuid.uuid4().hex, provider='platega')
    from services.uncensored_unlock import mark_unlocked
    mark_unlocked(tid)
    assert _mine(uid) == []
    # peach pack: a purchase after the invoice opened cancels it as well
    tid2, uid2 = _user()
    _event(uid2, 'platega_link_created', 17, product='peach_pack_30', amount='249')
    assert len(_mine(uid2)) == 1
    record_payment(tid2, 'peach_pack_30', 0, 'abn-' + uuid.uuid4().hex, provider='platega')
    assert _mine(uid2) == []


def test_once_per_invoice_and_once_a_day():
    _, uid = _user()
    _event(uid, 'uncensored_checkout', 20, method='stars')
    assert len(_mine(uid)) == 1
    AC.mark_sent(uid, 'uncensored_unlock', 'anna_01')
    assert _mine(uid) == []                                   # same invoice
    _event(uid, 'webapp_pay_link', 16, product='peach_pack_10', method='sbp')
    assert _mine(uid) == []                                   # a new invoice inside 24 h


def test_old_invoice_is_dropped_and_night_waits(monkeypatch):
    _, uid = _user()
    _event(uid, 'uncensored_checkout', 13 * 60, method='stars')
    assert _mine(uid) == []                                   # older than 12 h
    _, uid2 = _user()
    _event(uid2, 'uncensored_checkout', 20, method='stars')
    monkeypatch.setattr(G, 'local_hour', lambda tz=None: 3)
    assert _mine(uid2) == []                                  # night: held
    monkeypatch.setattr(G, 'local_hour', lambda tz=None: 10)
    assert len(_mine(uid2)) == 1                              # morning: goes


def test_not_blocked_by_unanswered_pushes():
    from services import life_backlog as LB
    from services.memory_service import save_message
    _, uid = _user()
    for i in range(4):
        save_message(uid, 'anna_01', 'assistant', f'день {i}', origin=LB.LIFE_ORIGIN)
    _event(uid, 'uncensored_checkout', 17, method='stars')
    assert len(_mine(uid)) == 1
    src = (ROOT / 'services' / 'abandoned_checkout.py').read_text(encoding='utf-8')
    assert 'allow_push' not in src and 'rail_muted' not in src


def test_buttons_carry_todays_prices(monkeypatch):
    monkeypatch.setattr(config, 'PLATEGA_ENABLED', True)
    text, rows = AC.build_message('uncensored_unlock')
    labels = [r[0] for r in rows]
    assert text in AC.TEXT_VARIANTS['uncensored_unlock']
    assert f'🔓 Открыть за {config.UNCENSORED_UNLOCK_RUB} ₽ (карта / СБП)' in labels and config.UNCENSORED_UNLOCK_RUB == 90
    assert f'⭐ Оплатить {config.UNCENSORED_UNLOCK_STARS} ⭐' in labels and config.UNCENSORED_UNLOCK_STARS == 75
    assert any(l.startswith('💎 Крипта · $1') for l in labels)
    text, rows = AC.build_message('peach_pack_10')
    labels = [r[0] for r in rows]
    assert text in AC.TEXT_VARIANTS['peach']
    assert labels[0] == '🍑 Забрать 1 000 🍑 за 99 ₽' and config.PEACH_PACK_RUB['peach_pack_10'] == 99
    assert any(l.startswith('⭐ Оплатить в Stars') for l in labels)
    assert {r[1] for r in rows} == {'nudge:peach_pack_10:platega', 'nudge:peach_pack_10:stars'}


def test_conversion_is_counted_once():
    tid, uid = _user()
    AC.mark_sent(uid, 'peach_pack_10', 'anna_01')
    assert AC.convert_scan() >= 0
    from services.payments import record_payment
    record_payment(tid, 'peach_pack_10', 0, 'abn-' + uuid.uuid4().hex, provider='platega')
    AC.convert_scan()
    AC.convert_scan()
    with SessionLocal() as s:
        n = len(s.scalars(select(ProductEvent.id).where(
            ProductEvent.user_id == uid, ProductEvent.event_name == AC.CONVERTED)).all())
    assert n == 1


def test_wiring_job_callback_and_report():
    sched = (ROOT / 'services' / 'scheduler_service.py').read_text(encoding='utf-8')
    main = (ROOT / 'main.py').read_text(encoding='utf-8')
    rep = (ROOT / 'services' / 'weekly_report.py').read_text(encoding='utf-8')
    assert "id='abandoned_checkout'" in sched and 'ac.candidates' in sched
    assert "F.data.startswith('nudge:')" in main and 'abandoned_checkout' in main
    assert 'дожим брошенного счёта (15 мин): отправлено' in rep
    for ev in ('abandoned_checkout_nudge_sent', 'abandoned_checkout_nudge_clicked', 'abandoned_checkout_converted'):
        assert ev in rep or ev in (ROOT / 'services' / 'abandoned_checkout.py').read_text(encoding='utf-8')

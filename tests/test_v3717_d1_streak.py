"""V3.71.7: auto heroine, sleep hook, daily streak, unanswered reset by app open."""
import os
from datetime import date, datetime, timedelta
from pathlib import Path

os.environ.setdefault("TELEGRAM_TOKEN", "123456:test-fake-token-for-static-tests-only")
os.environ.setdefault("OPENAI_API_KEY", "sk-test-fake-for-static-tests-only")
os.environ["DATABASE_URL"] = "sqlite:///:memory:"

from sqlalchemy import select  # noqa: E402
from models.waifu_models import Base  # noqa: E402
from services.db import engine, SessionLocal  # noqa: E402

Base.metadata.create_all(engine)

from models.app_models import Message, ProductEvent, Subscription, User  # noqa: E402
from services import d1_growth  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
MAIN = (ROOT / 'main.py').read_text(encoding='utf-8')
SPA = (ROOT / 'webapp' / 'index.html').read_text(encoding='utf-8')
WR = (ROOT / 'services' / 'weekly_report.py').read_text(encoding='utf-8')

_n = [7000]


def _user(credits=0):
    _n[0] += 1
    with SessionLocal() as s:
        u = User(telegram_id=str(_n[0]), photo_credits=credits)
        s.add(u)
        s.commit()
        return _n[0], u.id


def _credits(tid):
    with SessionLocal() as s:
        return s.scalar(select(User.photo_credits).where(User.telegram_id == str(tid)))


def _events(uid, name):
    with SessionLocal() as s:
        return len(s.scalars(select(ProductEvent).where(
            ProductEvent.user_id == uid, ProductEvent.event_name == name)).all())


def _at(day_offset, hour=12):
    # noon Moscow = 09:00 UTC, on a fixed base day
    return datetime(2026, 3, 10, 9, 0) + timedelta(days=day_offset, hours=hour - 12)


def test_streak_rule():
    d = date(2026, 3, 10)
    assert d1_growth.next_streak(None, 0, d) == 1
    assert d1_growth.next_streak(d - timedelta(days=1), 4, d) == 5
    assert d1_growth.next_streak(d - timedelta(days=2), 4, d) == 1
    assert d1_growth.next_streak(d, 4, d) == 4


def test_streak_rewards_once_and_day_boundary_is_moscow():
    tid, uid = _user()
    assert d1_growth.tick_streak(tid, _at(0)) is None        # day 1: no reward
    assert d1_growth.tick_streak(tid, _at(0, 20)) is None    # same day: unchanged
    r2 = d1_growth.tick_streak(tid, _at(1))
    assert r2 and r2['day'] == 2 and r2['peaches'] == 100 and '2 дня подряд' in r2['text']
    assert _credits(tid) == 100
    assert d1_growth.tick_streak(tid, _at(1, 22)) is None    # anti-spam
    assert _credits(tid) == 100
    r3 = d1_growth.tick_streak(tid, _at(2))
    assert r3 and r3['peaches'] == 150 and _credits(tid) == 250
    for k in (3, 4, 5):
        assert d1_growth.tick_streak(tid, _at(k)) is None
    r7 = d1_growth.tick_streak(tid, _at(6))
    assert r7 and r7['day'] == 7 and r7['peaches'] == 300 and _credits(tid) == 550
    assert _events(uid, 'daily_streak_reward') == 3
    assert d1_growth.streak_days(tid, _at(6, 23)) == 7
    # a gap resets to 1 and a new cycle pays again
    assert d1_growth.streak_days(tid, _at(9)) == 0
    assert d1_growth.tick_streak(tid, _at(9)) is None
    r2b = d1_growth.tick_streak(tid, _at(10))
    assert r2b and r2b['day'] == 2 and _credits(tid) == 650


def test_late_night_moscow_belongs_to_the_next_day():
    tid, _uid = _user()
    d1_growth.tick_streak(tid, datetime(2026, 3, 10, 20, 30))    # 23:30 MSK on the 10th
    r = d1_growth.tick_streak(tid, datetime(2026, 3, 10, 21, 30))  # 00:30 MSK on the 11th
    assert r and r['day'] == 2


def test_sleep_hook_once_a_day_no_premium_and_window():
    tid, uid = _user()
    shown = _at(0, 23)
    assert d1_growth.offer_sleep_hook(tid, 'amira_01', shown) == d1_growth.SLEEP_HOOK_TEXT
    assert d1_growth.offer_sleep_hook(tid, 'amira_01', shown + timedelta(minutes=5)) is None
    assert _events(uid, 'sleep_hook_shown') == 1
    # same evening: not yet
    assert d1_growth.claim_sleep_hook(tid, shown + timedelta(minutes=30)) is None
    start, end = d1_growth.window_for(shown)
    assert end - start == timedelta(hours=36)
    claim = d1_growth.claim_sleep_hook(tid, _at(1, 9))
    assert claim and claim['peaches'] == 100 and claim['character_id'] == 'amira_01'
    assert 'Ты вернулся' in claim['text'] and _credits(tid) == 100
    assert d1_growth.claim_sleep_hook(tid, _at(1, 10)) is None
    assert _credits(tid) == 100
    assert _events(uid, 'sleep_hook_claimed') == 1


def test_sleep_hook_expires_and_skips_premium():
    tid, uid = _user()
    d1_growth.offer_sleep_hook(tid, 'agata_01', _at(0, 23))
    assert d1_growth.claim_sleep_hook(tid, _at(3)) is None   # window gone
    ptid, puid = _user()
    with SessionLocal() as s:
        s.add(Subscription(user_id=puid, plan='premium', status='active',
                           expires_at=datetime.utcnow() + timedelta(days=3)))
        s.commit()
    assert d1_growth.offer_sleep_hook(ptid, 'agata_01', datetime.utcnow()) is None


def test_auto_character_pin_and_rotation():
    ok = lambda c: c in {'vika_01', 'amira_01'}
    assert d1_growth.pick_auto_character(1, 'char_vika_01', ok) == 'vika_01'
    assert d1_growth.pick_auto_character(1, 'src_girlday_vika_01', ok) == 'vika_01'
    assert d1_growth.pick_auto_character(1, 'char_nobody', ok) in d1_growth.AUTO_POOL
    assert {d1_growth.pick_auto_character(i, None) for i in range(3)} == set(d1_growth.AUTO_POOL)


def test_app_open_resets_unanswered_mute():
    from services import push_governor, life_backlog
    tid, uid = _user()
    now = datetime.utcnow()
    rail = next(iter(push_governor.FAMILY_EVENTS))
    name = push_governor.FAMILY_EVENTS[rail][0]
    with SessionLocal() as s:
        for k in range(4):
            s.add(ProductEvent(user_id=uid, event_name=name, created_at=now - timedelta(hours=5 - k)))
        s.add(Message(user_id=uid, character_id='amira_01', role='assistant', content='ты где?',
                      origin='life', created_at=now - timedelta(hours=2)))
        s.commit()
    assert life_backlog.unanswered(uid, 'amira_01')
    with SessionLocal() as s:
        s.add(ProductEvent(user_id=uid, event_name='webapp_opened', created_at=now - timedelta(minutes=1)))
        s.commit()
    assert not life_backlog.unanswered(uid, 'amira_01')


def test_wiring_static():
    assert 'd1_growth.pick_auto_character' in MAIN and 'entry=auto' in MAIN
    assert "Выбрать из 50 девушек" in MAIN and 'Начать чат с' in MAIN
    assert '_sleep_hook_at_wall' in MAIN and "'sleep_hook': hook" in MAIN
    assert '_d1_turn_notices' in MAIN and "payload['d1_notices']" in MAIN
    assert "/webapp/api/d1/event" in MAIN and 'd1_growth.claim_sleep_hook' in MAIN
    assert 'id="chatAll"' in SPA and 'Все 50 девушек' in SPA
    assert "' дн.'" in SPA and "d1Event('onboarding_quick_reply_used')" in SPA
    assert "onboarding_auto_chat_opened" in SPA and 'j.d1_notices' in SPA
    assert 'быстрый вход после 18+' in WR and 'крючок сна' in WR

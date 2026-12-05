"""V3.171.4 — D1 (7д) metric, two Day-1 return touches, hook for tomorrow morning."""
import datetime as dt
from pathlib import Path

from models.app_models import Base, Message, ProductEvent, User
from services import d1_return as d1
from services import analytics_service as an
from services.db import SessionLocal, engine

ROOT = Path(__file__).resolve().parents[1]
NOW = d1._now()
_n = [0]


def _user(age_h, wrote_day0=True, msgs=1, back=False, tz='Europe/Moscow'):
    Base.metadata.create_all(engine)
    _n[0] += 1
    created = NOW - dt.timedelta(hours=age_h)
    with SessionLocal() as s:
        u = User(telegram_id=str(900000000 + _n[0] * 7 + int(NOW.timestamp()) % 100000), name='t', created_at=created,
                 proactive_enabled=True, timezone=tz)
        s.add(u); s.commit()
        uid = u.id
        if wrote_day0:
            for i in range(msgs):
                s.add(Message(user_id=uid, character_id='anna_01', role='user', content='hi',
                              created_at=created + dt.timedelta(minutes=5 + i)))
        if back:
            s.add(ProductEvent(user_id=uid, event_name='webapp_opened', created_at=created + dt.timedelta(hours=26)))
        s.commit()
    return uid


def test_d1_recent_counts_only_24h_to_7d_cohort():
    base = an.d1_recent(7)
    a = _user(60, back=True)       # 2.5 days old, returned on day 1
    b = _user(60)                  # 2.5 days old, did not
    _user(10)                      # younger than 24 h: not in the denominator
    after = an.d1_recent(7)
    assert after['cohort'] == base['cohort'] + 2
    assert a != b
    assert 0 <= after['all'] <= 100 and after['wrote_cohort'] >= 2


def test_candidates_need_day0_message_and_no_day1_return():
    quiet = _user(30)
    no_msg = _user(30, wrote_day0=False)
    returned = _user(30, back=True)
    too_young = _user(5)
    ids = {c['uid'] for c in d1.candidates()}
    assert quiet in ids
    assert no_msg not in ids and returned not in ids and too_young not in ids


def test_touch_windows_and_two_touch_order(monkeypatch):
    c = {'uid': 1, 'tz': 'Europe/Moscow', 'touched_morning': False, 'touched_evening': False}
    monkeypatch.setattr(d1, 'local_hm', lambda tz: (9, 15))
    assert d1.due_touch(c) == 'morning'
    monkeypatch.setattr(d1, 'local_hm', lambda tz: (11, 45))
    assert d1.due_touch(c) is None
    monkeypatch.setattr(d1, 'local_hm', lambda tz: (20, 0))
    assert d1.due_touch(c) is None                      # evening needs touch 1 first
    c['touched_morning'] = True
    assert d1.due_touch(c) == 'evening'
    c['touched_evening'] = True
    assert d1.due_touch(c) is None
    monkeypatch.setattr(d1, 'local_hm', lambda tz: (3, 0))
    assert d1.due_touch({**c, 'touched_morning': False, 'touched_evening': False}) is None   # night


def test_bonus_voice_is_valid_four_hours_and_once():
    uid = _user(30)
    assert d1.bonus_state(uid) == 'none'
    d1.mark(uid, d1.EVENING_EVENT, 'anna_01', {'expires_at': d1.evening_expires()})
    assert d1.bonus_state(uid) == 'active'
    assert d1.bonus_state(uid, NOW + dt.timedelta(hours=5)) == 'expired'
    d1.mark(uid, d1.USED_EVENT, 'anna_01')
    assert d1.bonus_state(uid) == 'used'


def test_hook_block_once_between_8th_and_10th_message_in_first_day():
    uid = _user(3, msgs=8)                        # 8 prior -> this is his 9th
    block = d1.hook_block(uid)
    assert block.startswith('[ЗАДАЧА НА ЭТОТ ОТВЕТ: КРЮЧОК НА ЗАВТРАШНЕЕ УТРО]')
    assert d1.hook_block(uid) == ''               # flag d1_morning_hook_sent: exactly once
    assert d1.hook_block(_user(3, msgs=3)) == ''  # too early
    assert d1.hook_block(_user(3, msgs=12)) == ''  # too late
    assert d1.hook_block(_user(30, msgs=8)) == ''  # older than 24 h


def test_wiring_in_sources():
    sched = (ROOT / 'services' / 'scheduler_service.py').read_text(encoding='utf-8')
    main = (ROOT / 'main.py').read_text(encoding='utf-8')
    chat = (ROOT / 'services' / 'chat_service.py').read_text(encoding='utf-8')
    weekly = (ROOT / 'services' / 'weekly_report.py').read_text(encoding='utf-8')
    assert "id='d1_return'" in sched and 'd1_return' in __import__('config').PUSH_RAILS
    assert "F.data.startswith('d1voice:')" in main and 'D1 (7д)' in main
    assert 'd1_return.hook_block' in chat
    assert '(7д) ·' in weekly and 'возврат День 1 (бонусное голосовое)' in weekly
    # the touch must not go through the unanswered mute / day norm
    body = sched.split('async def _d1_return', 1)[1].split('async def _heavy_offer', 1)[0]
    assert 'allow_push' not in body and '_push_ok' not in body and 'due_touch' in body


def test_job_sends_morning_then_evening_with_button(monkeypatch):
    import asyncio
    from services import scheduler_service as ss, chat_service
    uid = _user(30)
    sent = {'app': [], 'bot': []}

    class Bot:
        async def send_message(self, tg, text, reply_markup=None):
            sent['bot'].append((tg, text, reply_markup))

    async def fake_cb(*a, **k):
        return 'утро про вчера'
    monkeypatch.setattr(chat_service, 'morning_callback', fake_cb)
    monkeypatch.setattr(ss, '_app_delivery', lambda bot, u, tg, ch, text, **k: sent['app'].append((u, text)) or 1)
    monkeypatch.setattr(ss, '_to_app_chat', lambda *a, **k: 1)
    import services.consent_service as cs
    monkeypatch.setattr(cs, 'has_accepted', lambda tg: True)
    # only look at this user
    real = d1.candidates
    monkeypatch.setattr(d1, 'candidates', lambda *a, **k: [c for c in real() if c['uid'] == uid])
    monkeypatch.setattr(d1, 'local_hm', lambda tz: (9, 0))
    asyncio.run(ss._d1_return(Bot()))
    assert sent['app'] == [(uid, 'утро про вчера')] and not sent['bot']
    asyncio.run(ss._d1_return(Bot()))            # same morning: not twice
    assert len(sent['app']) == 1
    monkeypatch.setattr(d1, 'local_hm', lambda tz: (20, 0))
    asyncio.run(ss._d1_return(Bot()))
    assert len(sent['bot']) == 1
    kb = sent['bot'][0][2]
    # V3.74.8: the one-tap way into the chat goes first, the free voice note second
    assert any((b.callback_data or '').startswith('d1voice:') for row in kb.inline_keyboard for b in row)
    assert not (kb.inline_keyboard[0][0].callback_data or '').startswith('d1voice:')
    assert d1.bonus_state(uid) == 'active'
    asyncio.run(ss._d1_return(Bot()))            # evening only once
    assert len(sent['bot']) == 1

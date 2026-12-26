"""V3.116.83 — the first day: her line first, one line from her the same evening, no doubles."""
import asyncio
import datetime as dt
import itertools
from pathlib import Path

from models.app_models import Base, Message, ProductEvent, User
from services import d1_return as d1
from services import scheduler_service as ss
from services.db import SessionLocal, engine

# a fixed clock: 17:00 UTC is 20:00 in Moscow; nobody else in the shared test DB lives in 2031
NOW = dt.datetime(2031, 5, 10, 17, 0)
_ids = itertools.count(1)


def _user(created_h=5.0, silent_h=4.0, wrote=0, wrote_h=None, **extra):
    Base.metadata.create_all(engine)
    n = next(_ids)
    fields = dict(telegram_id=str(831683000 + n), name='t', timezone='Europe/Moscow', proactive_enabled=True,
                  created_at=NOW - dt.timedelta(hours=created_h),
                  last_active_at=NOW - dt.timedelta(hours=silent_h))
    fields.update(extra)
    with SessionLocal() as s:
        u = User(**fields)
        s.add(u)
        s.commit()
        uid = u.id
        for i in range(wrote):
            s.add(Message(user_id=uid, character_id='anna_01', role='user', content='привет',
                          created_at=NOW - dt.timedelta(hours=wrote_h or silent_h, minutes=i)))
        s.commit()
    return uid


def _found(*uids):
    return {c['uid']: c for c in d1.tonight_candidates(NOW) if c['uid'] in uids}


def test_who_gets_a_line_the_first_evening():
    talked = _user(wrote=3)
    silent = _user()
    just_here = _user(silent_h=0.5)
    just_wrote = _user(wrote=1, wrote_h=1)
    opened_app = _user()
    with SessionLocal() as s:
        s.add(ProductEvent(user_id=opened_app, event_name='webapp_opened', created_at=NOW - dt.timedelta(hours=1)))
        s.commit()
    newborn = _user(created_h=1, silent_h=1)
    yesterday = _user(created_h=22, silent_h=20)          # 22:00 Moscow the day before: day one is d1's job
    greeted = _user(day1_hook_at=NOW - dt.timedelta(hours=3))
    muted = _user(proactive_enabled=False)
    everyone = (talked, silent, just_here, just_wrote, opened_app, newborn, yesterday, greeted, muted)
    got = _found(*everyone)
    assert set(got) == {talked, silent}
    assert got[talked]['wrote'] == 3 and got[silent]['wrote'] == 0


def test_once_in_a_lifetime():
    uid = _user()
    assert uid in _found(uid)
    d1.mark(uid, d1.TONIGHT_EVENT, 'anna_01')
    assert uid not in _found(uid)


def test_the_calendar_day_is_his_own():
    late = dt.datetime(2031, 5, 10, 23, 30)
    assert d1.local_date(late, 'Europe/Moscow') == dt.date(2031, 5, 11)
    assert d1.local_date(late, 'UTC') == dt.date(2031, 5, 11)             # no timezone of his own = Moscow
    assert d1.local_date(late, 'America/New_York') == dt.date(2031, 5, 10)


def test_evening_window_never_at_night(monkeypatch):
    c = {'tz': 'Europe/Moscow'}
    for hm, due in (((18, 59), False), ((19, 0), True), ((22, 29), True), ((22, 30), False), ((3, 0), False)):
        monkeypatch.setattr(d1, 'local_hm', lambda tz, hm=hm: hm)
        assert d1.tonight_due(c) is due, hm


def test_job_writes_her_words_once_with_a_button(monkeypatch):
    talked, silent = _user(wrote=3), _user()
    sent, app, asked = {}, [], []

    class Bot:
        async def send_message(self, tg, text, reply_markup=None):
            sent[tg] = (text, reply_markup)

    async def fake_callback(tg, name, lang, char, evening=False):
        asked.append(evening)
        return 'Ну как прошло собеседование?'

    import services.chat_service as chat_service
    import services.consent_service as consent
    real = d1.tonight_candidates
    rows = lambda: [c for c in real(NOW) if c['uid'] in (talked, silent)]
    monkeypatch.setattr(d1, 'tonight_candidates', rows)
    monkeypatch.setattr(d1, 'local_hm', lambda tz: (20, 0))
    monkeypatch.setattr(chat_service, 'morning_callback', fake_callback)
    monkeypatch.setattr(consent, 'has_accepted', lambda tg: True)
    monkeypatch.setattr(ss, 'PUBLIC_BASE_URL', 'https://example.test')
    monkeypatch.setattr(ss, '_to_app_chat', lambda uid, tg, char, text, *a, **k: app.append(uid) or 1)
    tg = {c['uid']: c['tg'] for c in rows()}
    asyncio.run(ss._first_evening(Bot()))
    text, kb = sent[tg[talked]]
    assert 'Ну как прошло собеседование?' in text and asked == [True]      # his talk, the evening version
    button = kb.inline_keyboard[0][0]
    assert button.text == '💬 Ответить ей' and 'open=chat&char=' in button.web_app.url
    quiet_text = sent[tg[silent]][0]
    assert any(line in quiet_text for line in d1.TONIGHT_TEXT['ru']['silent'])
    assert sorted(app) == sorted([talked, silent])                         # the same words wait in the app
    sent.clear()
    asyncio.run(ss._first_evening(Bot()))
    assert not sent


def test_no_template_evening_on_top_of_it(monkeypatch):
    uid = _user(created_at=d1._now(), last_active_at=d1._now())
    assert d1.first_day(uid, 'Europe/Moscow')
    assert not d1.first_day(uid, 'Europe/Moscow', d1._now() + dt.timedelta(days=1))
    import services.push_governor as governor
    monkeypatch.setattr(governor, 'allow_push', lambda *a, **k: (_ for _ in ()).throw(AssertionError('sent')))
    monkeypatch.setattr(ss, 'MARKETING_PUSH_ENABLED', True)
    monkeypatch.setattr(ss, 'push_rail_on', lambda name: True)
    assert asyncio.run(ss._ritual_line_push(None, uid, 1, 'anna_01', 'evening', 'Europe/Moscow')) is False


def test_no_adult_nudge_on_top_of_her_opening_line():
    from services import first_minutes as fm
    plain, greeted = _user(), _user(opening_shown_at=NOW - dt.timedelta(minutes=2))
    with SessionLocal() as s:
        for uid in (plain, greeted):
            s.add(ProductEvent(user_id=uid, event_name='consent_accepted', created_at=NOW - dt.timedelta(minutes=3)))
        s.commit()
    ids = {row[0] for row in fm.adult_nudge_candidates(NOW)}
    assert plain in ids and greeted not in ids


def test_weekly_report_counts_the_first_evening():
    since = d1._now() - dt.timedelta(days=7)
    before = d1.stats(since)
    uid = _user()
    d1.mark(uid, d1.TONIGHT_EVENT, 'anna_01')
    with SessionLocal() as s:
        s.add(Message(user_id=uid, character_id='anna_01', role='user', content='пришёл',
                      created_at=d1._now() + dt.timedelta(minutes=30)))
        s.commit()
    after = d1.stats(since)
    assert after['tonight'] == before['tonight'] + 1 and after['tonight_back'] == before['tonight_back'] + 1
    from services import weekly_report
    import inspect
    assert 'вечер первого дня: отправлено' in inspect.getsource(weekly_report.render)


def test_no_changelog_on_a_newcomers_first_screen():
    html = (Path(__file__).resolve().parents[1] / 'webapp' / 'index.html').read_text(encoding='utf-8')
    skip = "if (ME && ME.new_user) localStorage.setItem('emo_seen_v1', '1');"
    assert skip in html and html.index(skip) < html.index("else if (!j.onboarding_seen && !localStorage.getItem('emo_seen_v1')) moodAnnounce(chatId);")


def test_texts_are_clean_in_both_languages():
    for lang in ('ru', 'en'):
        for kind in ('wrote', 'silent'):
            for line in d1.TONIGHT_TEXT[lang][kind]:
                assert d1.tonight_text(lang, kind == 'wrote') in d1.TONIGHT_TEXT[lang][kind]
                assert 'урок' not in line.lower() and 8 < len(line) < 200

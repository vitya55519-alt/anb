"""V3.116.84: the referral lines read right on both sides, and the reason to come
back today is on the screen."""
import asyncio
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
HTML = (ROOT / 'webapp' / 'index.html').read_text(encoding='utf-8')


def _say(uid, n):
    from services.db import SessionLocal
    from models.app_models import Message
    with SessionLocal() as s:
        for i in range(n):
            s.add(Message(user_id=uid, character_id='anna_01', role='user', content=f'сообщение номер {i}',
                          created_at=datetime.now(timezone.utc).replace(tzinfo=None)))
        s.commit()


def test_the_friend_gets_the_line_written_for_him():
    assert 'function _shareText() { return L.p_share_text || BRAND; }' in HTML
    assert 'L.gal_share_hint ||' not in HTML
    assert HTML.count('p_share_text:') == 8


def test_series_progress_moves_with_his_messages_and_never_pays_on_read():
    from services.db import init_db
    init_db()
    from services import series_reward as SR
    from services.payments import peach_wallet
    from services.user_service import ensure_user
    tid = 984001
    uid = ensure_user(tid)
    before = peach_wallet(tid)['total']
    assert SR.progress(tid) == {'need': 5, 'today': 0, 'peaches': 50, 'paid': False}
    _say(uid, 2)
    assert SR.progress(tid)['today'] == 2
    _say(uid, 7)
    assert SR.progress(tid) == {'need': 5, 'today': 5, 'peaches': 50, 'paid': False}
    assert peach_wallet(tid)['total'] == before
    assert SR.note_his_message(tid, uid)
    assert SR.progress(tid)['paid'] is True
    assert SR.progress(999999984) is None


def test_the_missions_tab_and_the_shop_carry_the_two_blocks():
    from services.db import init_db
    init_db()
    from services import webapp_service as W
    from services.user_service import ensure_user
    ensure_user(984002)
    assert W.api_missions(984002)['series'] == {'need': 5, 'today': 0, 'peaches': 50, 'paid': False}
    assert W.api_shop('ru')['invite'] == {'peaches': 1000, 'messages': 5}
    assert 'L.mis_series_today(sr.today, sr.need' in HTML
    assert HTML.count('mis_series_today:') == 8 and HTML.count('mis_series_done:') == 8
    assert 'id="invitePeachRow"' in HTML
    # a chat turn makes the tab read the numbers again
    body = HTML[HTML.index('function noteMissionsDone(j) {'):]
    assert body.index('_missionsLoaded = false;') < body.index('if (!done.length) return;')


def _bot(monkeypatch, main, english):
    sent = []

    async def send_message(chat_id, text, **kw):
        sent.append((chat_id, text))

    monkeypatch.setattr(main, 'bot', SimpleNamespace(send_message=send_message))
    monkeypatch.setattr(main, 'user_lang', lambda tid: main.EN if tid in english else main.RU)
    return sent


def test_the_inviter_hears_that_the_friend_arrived(monkeypatch):
    import main
    sent = _bot(monkeypatch, main, english={2})
    asyncio.run(main._referral_joined_notice(1, {'status': 'pending'}))
    asyncio.run(main._referral_joined_notice(2, {'status': 'pending'}))
    for status in ('already_referred', 'not_new', 'self_referral', 'unknown_referrer'):
        asyncio.run(main._referral_joined_notice(3, {'status': status}))
    assert [c for c, _ in sent] == [1, 2]
    assert 'напишет ей 5 сообщений' in sent[0][1] and '1000 🍑' in sent[0][1]
    assert 'write her 5 messages' in sent[1][1] and '1000 🍑' in sent[1][1]


def test_each_side_reads_the_payout_in_his_own_language(monkeypatch):
    import main
    from services import referral_service
    sent = _bot(monkeypatch, main, english={11})
    monkeypatch.setattr(referral_service, 'qualify_referral', lambda tid, text=None: {
        'referrer_telegram_id': 11, 'referrer_credits': 1000, 'invitee_credits': 1000})
    asyncio.run(main._referral_qualify_check(12, 'привет, как прошёл твой день'))
    assert sent[0][0] == 11 and 'your friend' in sent[0][1]
    assert sent[1][0] == 12 and 'бонус за приглашение' in sent[1][1]

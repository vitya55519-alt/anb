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


def _say_apart(uid, n):
    """Real messages: different texts, minutes apart."""
    from datetime import timedelta
    from services.db import SessionLocal
    from models.app_models import Message
    start = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(hours=2)
    with SessionLocal() as s:
        for i in range(n):
            s.add(Message(user_id=uid, character_id='anna_01', role='user',
                          content=f'расскажи, как прошёл твой день, вопрос номер {i}',
                          created_at=start + timedelta(minutes=5 * i)))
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
    assert W.api_shop('ru')['invite'] == {'peaches': 1000, 'messages': 5, 'photos': 1, 'photos_month': 5}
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
    assert 'фото' in sent[0][1] and 'photo' in sent[1][1]


def test_each_side_reads_the_payout_in_his_own_language(monkeypatch):
    import main
    from services import referral_service
    sent = _bot(monkeypatch, main, english={11})
    monkeypatch.setattr(referral_service, 'qualify_referral', lambda tid, text=None: {
        'referrer_telegram_id': 11, 'referrer_credits': 1000, 'invitee_credits': 1000})
    asyncio.run(main._referral_qualify_check(12, 'привет, как прошёл твой день'))
    assert sent[0][0] == 11 and 'your friend' in sent[0][1]
    assert sent[1][0] == 12 and 'бонус за приглашение' in sent[1][1]


def test_the_inviter_gets_one_photo_he_can_actually_spend_once():
    from services.db import init_db
    init_db()
    from config import CHAT_PHOTO_PEACH_COST
    from services import referral_service as R
    from services.payments import peach_wallet
    from services.user_service import ensure_user
    boss, friend = 984101, 984102
    ensure_user(boss)
    ensure_user(friend)
    assert R.apply_referral(friend, boss)["status"] == "pending"
    before = peach_wallet(boss)['paid']
    _say_apart(ensure_user(friend), 6)
    res = R.qualify_referral(friend)
    assert res and res['referrer_photos'] == 1
    assert peach_wallet(boss)['paid'] == before + CHAT_PHOTO_PEACH_COST
    assert R.qualify_referral(friend, 'и ещё одно длинное сообщение после всего') is None
    assert peach_wallet(boss)['paid'] == before + CHAT_PHOTO_PEACH_COST
    assert R.invite_progress(boss)['photos'] == 1


def test_the_blurred_frame_is_paid_the_way_of_his_country(monkeypatch):
    import main
    from services import blur_tease
    monkeypatch.setattr(main, 'PLATEGA_ENABLED', True)
    ru = main._blur_keyboard('ab12', True, 'https://pay.example', main.RU).inline_keyboard
    en = main._blur_keyboard('ab12', True, 'https://pay.example', main.EN).inline_keyboard
    assert [r[0].text for r in ru] == ['🔓 Открыть фото · 200 🍑', '💳 Картой / СБП · 29 ₽']
    assert [r[0].text for r in en] == ['🔓 Open photo · 200 🍑', '⭐ Open for 15 Stars', '💎 Crypto / card · 29 ₽']
    assert en[1][0].callback_data == 'blur_unlock_stars:ab12'
    assert blur_tease.caption('en') in blur_tease.CAPTIONS_EN and blur_tease.caption() in blur_tease.CAPTIONS
    monkeypatch.setattr(main, 'PLATEGA_ENABLED', False)
    assert len(main._blur_keyboard('ab12', True, None, main.EN).inline_keyboard) == 2


def _stars_update(tid, charge, tease_id):
    answers = []

    async def answer(text, **kw):
        answers.append(text)

    return SimpleNamespace(from_user=SimpleNamespace(id=tid), chat=None, answer=answer,
                           successful_payment=SimpleNamespace(
                               invoice_payload=f'blur_stars:{tease_id}:77', total_amount=15,
                               telegram_payment_charge_id=charge)), answers


def test_stars_open_the_card_once_and_come_back_when_they_cannot(monkeypatch):
    import main
    from services.db import init_db
    init_db()
    from aiogram import types
    from services import blur_tease
    from services.user_service import ensure_user
    tid = 984201
    ensure_user(tid)
    opened, refunds = [], []

    async def render(telegram_id, character_id, **kw):
        opened.append((character_id, kw['method'], kw['message'].message_id))
        return True

    async def refund_star_payment(**kw):
        refunds.append(kw['telegram_payment_charge_id'])
        return True

    async def inline(fn, *args, **kw):  # one thread: an in-memory DB from another test file stays visible
        return fn(*args, **kw)

    monkeypatch.setattr(main.asyncio, 'to_thread', inline)
    monkeypatch.setattr(main, '_blur_render', render)
    monkeypatch.setattr(main, 'bot', SimpleNamespace(refund_star_payment=refund_star_payment))
    monkeypatch.setattr(main, 'user_lang', lambda _tid: main.EN)
    monkeypatch.setattr(types.Message, 'model_construct',
                        classmethod(lambda cls, **kw: SimpleNamespace(**kw)))
    tease = blur_tease.create(tid, 'anna_01')
    update, answers = _stars_update(tid, 'stars-blur-1', tease)
    asyncio.run(main._blur_stars_paid(update))
    asyncio.run(main._blur_stars_paid(update))  # redelivered: nothing happens twice
    assert opened == [('anna_01', 'stars', 77)] and refunds == []
    second, answers = _stars_update(tid, 'stars-blur-2', tease)  # paid again for an open card
    asyncio.run(main._blur_stars_paid(second))
    assert refunds == ['stars-blur-2'] and 'Stars are back' in answers[0] and len(opened) == 1


def test_abroad_the_crypto_payment_is_confirmed_in_english():
    import main
    assert 'Premium is on for 30 days' in main._platega_confirm_en('premium_month')
    assert 'Opening the shot' in main._platega_confirm_en('blur_photo_29')
    for product in list(main.PEACH_PACK_CREDITS) + ['photo', 'uncensored_unlock', 'peach_custom_3', 'premium_week']:
        assert not any('а' <= c <= 'я' for c in main._platega_confirm_en(product).lower())


def test_the_shop_switch_follows_the_country():
    body = HTML[HTML.index('async function loadShop()'):HTML.index('function money(x)')]
    assert "const abroadWay = s.wallet_pay ? 'crypto' : 'platega_crypto';" in body
    assert 'else if (x) payVia(premPick, premPay, pbb, {});' in body
    assert "tx('💳 Card / SBP')" not in body
    assert "cryptoUsd(x.price_rub || x.rub)" in body


def test_the_crypto_price_abroad_is_what_the_page_charges():
    from services.db import init_db
    init_db()
    from services import webapp_service as W
    assert W.api_shop('en')['usd_rub'] == 90
    assert "function cryptoUsd(rub)" in HTML
    assert "LANG === 'ru' ? rub + ' ₽' : '$' + cryptoUsd(rub)" in HTML
    assert "LANG === 'ru' ? esc(x.rub) + ' ₽' : '$' + esc(cryptoUsd(x.rub))" in HTML


def test_invite_photos_stop_at_five_a_month(monkeypatch):
    import main
    from services.db import init_db, SessionLocal
    init_db()
    from datetime import timedelta
    from sqlalchemy import select
    from config import CHAT_PHOTO_PEACH_COST
    from models.app_models import StarTransaction
    from services import referral_service as R
    from services.payments import peach_wallet
    from services.user_service import ensure_user
    boss = 984300
    boss_uid = ensure_user(boss)
    before = peach_wallet(boss)

    def friend_qualifies(tid):
        ensure_user(tid)
        assert R.apply_referral(tid, boss)['status'] == 'pending'
        _say_apart(ensure_user(tid), 6)
        return R.qualify_referral(tid)

    got = [friend_qualifies(984301 + i)['referrer_photos'] for i in range(7)]
    assert got == [1, 1, 1, 1, 1, 0, 0]
    with SessionLocal() as s:
        photo_rows = len(s.scalars(select(StarTransaction).where(
            StarTransaction.user_id == boss_uid, StarTransaction.product.like('referral_photo_%'))).all())
    assert photo_rows == 5
    assert peach_wallet(boss)['paid'] >= before['paid'] + 5 * CHAT_PHOTO_PEACH_COST  # tier rewards come on top
    assert peach_wallet(boss)['bonus'] >= before['bonus'] + 7 * 1000  # the peaches are not capped
    assert R.photos_left(boss) == 0
    sent = _bot(monkeypatch, main, english=set())
    asyncio.run(main._referral_joined_notice(boss, {'status': 'pending'}))
    assert 'фото' not in sent[0][1]
    # a new month starts clean
    with SessionLocal() as s:
        for row in s.scalars(select(StarTransaction).where(StarTransaction.user_id == boss_uid,
                                                           StarTransaction.product.like('referral_photo_%'))):
            row.created_at = row.created_at - timedelta(days=32)
        s.commit()
    assert R.photos_left(boss) == 5
    assert "s.invite.photos_month" in HTML and "p.friend_photos_month" in HTML
    assert HTML.count('mis_invite_hint: (p, n, ph, cap)') == 8 and HTML.count('p_s2_s: (n, b, ph, cap)') == 8

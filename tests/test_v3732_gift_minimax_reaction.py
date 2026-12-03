"""V3.73.3: a gift / reconcile is answered by a live dialogue turn, not a template."""
import asyncio
import json

import main
from services import micro_gifts, mood_service as mood, webapp_service
from services.db import SessionLocal
from models.app_models import User
from tests.test_v3728_emotions_gifts_admin import Req, _uid, _credits


def _prep(monkeypatch, tid, credits, admin=False):
    uid = _uid(tid)
    with SessionLocal() as s:
        s.get(User, uid).photo_credits = credits
        s.commit()
    monkeypatch.setattr(webapp_service, 'validate_init_data', lambda raw: [('user', '{}')])
    monkeypatch.setattr(webapp_service, 'init_data_user', lambda pairs: {'id': tid, 'first_name': 'T'})
    monkeypatch.setattr(main, 'has_accepted', lambda t: True)
    monkeypatch.setattr(main, 'get_card', lambda c: type('C', (), {'status': 'active'})())
    monkeypatch.setattr(main, 'is_custom_character', lambda c: False)
    monkeypatch.setattr(main, '_remember_character', lambda t, c: None)
    monkeypatch.setattr(main, 'ADMIN_TELEGRAM_IDS', {tid} if admin else set())
    return uid


def _call(body):
    resp = asyncio.run(main._webapp_api_send_gift(Req(body)))
    return resp.status, json.loads(resp.text)


def test_event_text_carries_old_and_new_mood():
    res = {'from': 'calm', 'to': 'aroused', 'score': 6, 'reconcile': False}
    t = micro_gifts.event_text('berries', res)
    assert 'Клубника и игристое' in t and '«спокойна»' in t and '«заведена»' in t and '(+6)' in t
    assert t.startswith('[Пользователь подарил тебе:') and 'Отреагируй естественно' in t
    rec = micro_gifts.event_text('bouquet', {'from': 'offended', 'to': 'calm', 'score': 0, 'reconcile': True})
    assert rec.startswith('[Пользователь искренне извинился и подарил букет на примирение')
    assert '«обиделась»' in rec and '«спокойна»' in rec and 'оттаиваешь' in rec


def test_llm_is_called_with_the_event_and_updated_mood(monkeypatch):
    tid = 990200
    uid = _prep(monkeypatch, tid, 500)
    seen = {}

    async def fake(telegram_id, name, text, **kw):
        seen['text'] = text
        seen['mood_at_call'] = mood.get(uid, kw['character_id'])['state']
        return 'Ого, спасибо!'
    monkeypatch.setattr(main, 'anna_reply', fake)
    st, j = _call({'character_id': 'ep_10', 'gift_id': 'jewelry'})
    assert st == 200 and j['llm'] is True and j['text'] == 'Ого, спасибо!'
    assert seen['mood_at_call'] == 'aroused'          # already updated before the model runs
    assert 'Украшение' in seen['text'] and '«заведена»' in seen['text']
    assert _credits(tid) == 350                       # 150 charged once


def test_reconcile_event_goes_to_the_model(monkeypatch):
    tid = 990201
    uid = _prep(monkeypatch, tid, 200)
    mood.set_score(uid, 'ep_11', -4)
    seen = {}

    async def fake(telegram_id, name, text, **kw):
        seen['text'] = text
        return 'ладно, мир'
    monkeypatch.setattr(main, 'anna_reply', fake)
    st, j = _call({'character_id': 'ep_11', 'gift_id': 'bouquet'})
    assert st == 200 and '«обиделась»' in seen['text'] and 'на примирение' in seen['text']
    assert _credits(tid) == 150


def test_llm_failure_falls_back_without_recharge(monkeypatch):
    tid = 990202
    _prep(monkeypatch, tid, 300)

    async def boom(*a, **k):
        raise RuntimeError('minimax down')
    monkeypatch.setattr(main, 'anna_reply', boom)
    st, j = _call({'character_id': 'ep_12', 'gift_id': 'wine'})
    assert st == 200 and j['ok'] and j['llm'] is False and j['text']
    assert _credits(tid) == 225                       # 75 charged exactly once, no refund, no 2nd charge
    assert j['mood']['score'] == 4                    # the gift still counted


def test_admin_is_free_and_gets_the_live_reply(monkeypatch):
    tid = 990203
    _prep(monkeypatch, tid, 0, admin=True)

    async def fake(*a, **k):
        return 'live'
    monkeypatch.setattr(main, 'anna_reply', fake)
    st, j = _call({'character_id': 'ep_13', 'gift_id': 'coffee'})
    assert st == 200 and j['text'] == 'live' and _credits(tid) == 0

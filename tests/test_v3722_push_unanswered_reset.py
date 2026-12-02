"""V3.73.4: opening the chat from a push, or sending anything inside the Mini App,
restarts the unanswered tail of every rail (there is no stored counter: it is
derived from her pushes newer than his last message / open / engagement)."""
import datetime as dt
import uuid
from pathlib import Path

from models.app_models import Message, ProductEvent
from services import life_backlog as LB
from services import push_governor as G
from services.db import SessionLocal
from sqlalchemy import select

ROOT = Path(__file__).resolve().parents[1]
MAIN = (ROOT / 'main.py').read_text(encoding='utf-8')


def _uid():
    from services.user_service import ensure_user
    return ensure_user(817260000 + uuid.uuid4().int % 99999, 'Аня')


def _push(uid, char, text, origin, hours_ago):
    from services.memory_service import save_message
    mid = save_message(uid, char, 'assistant', text, origin=origin)
    with SessionLocal() as s:
        s.get(Message, int(mid)).created_at = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) - dt.timedelta(hours=hours_ago)
        s.commit()


def _life_pile(uid, char):
    for i, h in enumerate((30, 20, 10)):
        _push(uid, char, f'день {i}', LB.LIFE_ORIGIN, h)


def test_life_rail_unmutes_when_he_opens_the_app():
    uid, char = _uid(), 'v3722_' + uuid.uuid4().hex[:6]
    _life_pile(uid, char)
    assert LB.is_capped(uid, char) is True
    from services.analytics_service import track_event
    track_event(uid, 'webapp_opened')
    assert LB.is_capped(uid, char) is False


def test_chat_open_from_push_clears_the_rail_mute_and_life_cap():
    uid, char = _uid(), 'v3722_' + uuid.uuid4().hex[:6]
    _life_pile(uid, char)
    for h in (30, 20, 10):
        with SessionLocal() as s:
            s.add(ProductEvent(user_id=uid, event_name='proactive_sent', metadata_json='{}',
                               created_at=dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) - dt.timedelta(hours=h)))
            s.commit()
    assert LB.is_capped(uid, char) is True
    assert G.rail_muted(uid, 'silence') is True
    assert G.mark_engaged(uid, 'chat_open') is True
    assert LB.is_capped(uid, char) is False
    assert G.rail_muted(uid, 'silence') is False
    assert LB.unanswered(uid, char) == []


def test_engagement_row_is_throttled():
    uid = _uid()
    assert G.mark_engaged(uid, 'chat_send') is True
    assert G.mark_engaged(uid, 'chat_send') is False
    with SessionLocal() as s:
        n = len(s.scalars(select(ProductEvent.id).where(
            ProductEvent.user_id == uid, ProductEvent.event_name == G.ENGAGED_EVENT)).all())
    assert n == 1


def test_webapp_send_and_chat_open_call_mark_engaged():
    turn = MAIN.split('async def _webapp_chat_turn', 1)[1].split('photo_req = None', 1)[0]
    assert "mark_engaged(" in turn and "'chat_send'" in turn
    assert turn.index('mark_engaged(') < turn.index('_starter_frame_turn')   # before every early return
    hist = MAIN.split('async def _webapp_api_chat_history', 1)[1].split('if opening:', 2)[1]
    assert "mark_engaged(uid, 'chat_open')" in hist

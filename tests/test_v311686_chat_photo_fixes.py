"""V3.116.86 (owner, screenshots): her mood shapes the reply; a photo at home is in home clothes; «Грудь» does not grow
her again; the mirror card is a selfie, not a second girl; two girls never greet him with the same static line; chat
times carry the zone."""
import asyncio
import datetime as dt
import pathlib

import pytest
from sqlalchemy import update

from models.app_models import DialogSession, Message
from services.db import SessionLocal, init_db

ROOT = pathlib.Path(__file__).resolve().parents[1]


@pytest.fixture(scope='module', autouse=True)
def _db():
    init_db()


def _now():
    return dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)


def _say(uid, cid, role, content, hours_ago, origin=None):
    from services.memory_service import save_message
    mid = save_message(uid, cid, role, content, origin=origin)
    with SessionLocal() as s:
        s.execute(update(Message).where(Message.id == mid).values(created_at=_now() - dt.timedelta(hours=hours_ago)))
        s.commit()


def _clear(uid):
    with SessionLocal() as s:
        s.query(Message).filter(Message.user_id == uid).delete()
        s.commit()


# ── mood → dialogue ──────────────────────────────────────────────────────
def test_mood_rewrites_the_turn_block():
    from services import deepseek_style as style
    mode = next(iter(style.MODES))
    try:
        for mood in style.MOOD_HURT:
            style.set_turn_extras(mood=mood)
            assert style.MOOD_HURT[mood] in style.block(mode)
        for mood, line in style.MOOD_GOOD.items():
            style.set_turn_extras(mood=mood)
            assert line in style.block(mode)
        # when he is venting she is on his side whatever her mood
        style.set_turn_extras(mood='angry', vent=True)
        assert style.MOOD_HURT['angry'] not in style.block(mode)
    finally:
        style.set_turn_extras()


def test_chat_turn_passes_her_mood_to_the_style():
    src = (ROOT / 'services' / 'chat_service.py').read_text(encoding='utf-8')
    assert 'mood=_mst' in src


# ── a photo at home ──────────────────────────────────────────────────────
def _asked(tg, her_line, ask):
    from services import photo_service as ps
    from services.user_service import ensure_user
    uid = ensure_user(tg)
    _clear(uid)
    _say(uid, 'sabina_01', 'assistant', her_line, 0)
    request = ps._keep_her_home(tg, ps.parse_photo_request(ask), 'sabina_01')
    return ps._resolve_request(tg, request, character_id='sabina_01')


@pytest.mark.parametrize('her_line', ['я на кухне, варю кофе ☕', 'лежу в кровати под одеялом', 'я дома одна, скучаю'])
def test_at_home_she_wears_home_clothes(her_line):
    assert _asked(93168601, her_line, 'пришли фото').home_wear


def test_out_of_home_and_his_own_choice_are_left_alone():
    assert not _asked(93168602, 'сижу в кафе с подружкой, пью латте', 'пришли фото').home_wear
    assert not _asked(93168603, 'я на кухне', 'пришли фото в платье').home_wear


# ── «Грудь» / «Попа» keep the figure the frame already has ──────────────
def test_close_up_of_her_frame_does_not_grow_the_figure_again():
    from services import body_fx
    body_fx.FX_CTX.set({'steps': {'bust': 4}, 'makeup': '', 'worn_parts': set(), 'extra': []})
    out = body_fx.keep_as_framed(1, 'sabina_01', 'EDIT THE REFERENCE\nCLOSE FRAME\nAvoid: blur')
    assert body_fx.KEEP_FIGURE_LINE in out and out.index(body_fx.KEEP_FIGURE_LINE) < out.index('Avoid')
    assert not body_fx.FX_CTX.get()


# ── the mirror card is a mirror selfie ──────────────────────────────────
def test_mirror_card_is_a_selfie_with_the_phone():
    from services import photo_builder, photo_service as ps, wardrobe180
    from services.user_service import ensure_user
    tg = 93168604
    ensure_user(tg)
    spec = wardrobe180.compose(tg, 'sabina_01', 'mirror_selfie', uncensored=False, adult_ok=True, world=None)
    assert 'phone' in spec['pose']
    token = photo_builder.BUILDER_CTX.set(spec)
    try:
        assert ps.is_mirror_selfie(ps.PhotoRequest(scene=spec['scene']), '')
    finally:
        photo_builder.BUILDER_CTX.reset(token)


# ── «X написала тебе» ────────────────────────────────────────────────────
def test_welcome_line_is_written_once_and_in_her_own_words(monkeypatch):
    from services import chat_service, presence_service as P
    from services.user_service import ensure_user
    seen = []

    async def fake(user_id, name, hours, **kw):
        seen.append((kw['character_id'], hours, kw['opened'], kw['persist']))
        return f"живая реплика {kw['character_id']}"

    monkeypatch.setattr(chat_service, 'proactive_reply', fake)
    tg = 93168605
    uid = ensure_user(tg)
    _clear(uid)
    lines = []
    for cid in ('karina_01', 'dilara_01'):
        _say(uid, cid, 'user', 'вечером напишу', 9)
        assert P.open_welcome(uid, cid)
        lines.append(asyncio.run(P.live_welcome(tg, 'Витя', 'ru', uid, cid)))
        # hours later and still unanswered: she does not stack another one
        with SessionLocal() as s:
            s.execute(update(Message).where(Message.user_id == uid, Message.character_id == cid,
                                            Message.origin == P.WELCOME_ORIGIN)
                      .values(created_at=_now() - dt.timedelta(hours=5)))
            s.commit()
        assert not P.open_welcome(uid, cid)
        assert asyncio.run(P.live_welcome(tg, 'Витя', 'ru', uid, cid)) is None
    assert lines == ['живая реплика karina_01', 'живая реплика dilara_01']
    assert [(c, h, o, p) for c, h, o, p in seen] == [('karina_01', 9, True, False), ('dilara_01', 9, True, False)]


def test_no_welcome_line_if_he_wrote_while_she_was_typing(monkeypatch):
    from services import chat_service, presence_service as P
    from services.user_service import ensure_user
    tg = 93168606
    uid = ensure_user(tg)
    _clear(uid)
    _say(uid, 'anna_01', 'user', 'пока', 9)

    async def fake(*a, **k):
        _say(uid, 'anna_01', 'user', 'я тут', 0)
        return 'поздно'

    monkeypatch.setattr(chat_service, 'proactive_reply', fake)
    assert asyncio.run(P.live_welcome(tg, 'Витя', 'ru', uid, 'anna_01')) is None


def test_app_asks_for_the_line_after_the_history():
    main = (ROOT / 'main.py').read_text(encoding='utf-8')
    spa = (ROOT / 'webapp' / 'index.html').read_text(encoding='utf-8')
    assert "app.router.add_post('/webapp/api/chat/welcome', _webapp_api_chat_welcome)" in main
    assert "'welcome_pending': True" in main
    assert 'if (j.welcome_pending) requestWelcomeLine(characterId);' in spa
    assert "fetch('/webapp/api/chat/welcome?init_data='" in spa


def test_read_marks_survive_the_startup_cleanup():
    from services import dialog_store
    reads = dialog_store.DialogStore('chat_reads')
    reads[93168607] = {'karina_01': _now().isoformat()}
    with SessionLocal() as s:
        s.query(DialogSession).filter(DialogSession.telegram_id == 93168607).update(
            {DialogSession.updated_at: dt.datetime.utcnow() - dt.timedelta(days=9)})
        s.commit()
    dialog_store.cleanup_stale_sessions()
    assert 93168607 in reads


# ── chat times ───────────────────────────────────────────────────────────
def test_chat_times_say_they_are_utc():
    from services import webapp_service
    from services.user_service import ensure_user
    uid = ensure_user(93168608)
    _clear(uid)
    _say(uid, 'anna_01', 'assistant', 'привет', 1)
    assert webapp_service.api_chat_history(uid, 'anna_01')[-1]['ts'].endswith('Z')
    assert webapp_service.api_chat_list(uid, 93168608)[0]['last_ts'].endswith('Z')

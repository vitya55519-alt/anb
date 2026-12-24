import json
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent


@pytest.fixture()
def db(tmp_path, monkeypatch):
    from services import db as dbm
    from models.app_models import Base
    import models.relationship_models  # noqa: F401
    Base.metadata.create_all(dbm.engine)
    return dbm


def _seed(telegram_id, other_tg, name):
    from sqlalchemy import select
    from models.app_models import (ChatGuest, GiftState, Memory, Message, User, UserCharacterMood, UserWorld,
                                   WardrobeState)
    from models.relationship_models import UserCharacterRelationship
    from services.db import SessionLocal
    from services.user_service import ensure_user
    uid = ensure_user(telegram_id, name)
    oid = ensure_user(other_tg, 'Other')
    with SessionLocal() as s:
        u = s.get(User, uid)
        for who, char in ((uid, 'milana_01'), (uid, 'rita_01'), (oid, 'milana_01')):
            s.add(Message(user_id=who, character_id=char, role='user', content=f'old {char} {who}'))
            s.add(Memory(user_id=who, character_id=char, memory_key='tea', content='likes tea', importance=5))
            s.add(UserCharacterMood(user_id=who, character_id=char, mood_score=5, mood_state='aroused'))
            s.add(UserCharacterRelationship(user_id=who, character_id=char, relationship_score=60.0))
        for tg, char in ((telegram_id, 'milana_01'), (telegram_id, 'rita_01'), (other_tg, 'milana_01')):
            s.add(UserWorld(telegram_id=str(tg), character_id=char, world_id='zombie', world_memory='old story'))
            s.add(WardrobeState(telegram_id=tg, character_id=char, worn_item='dress', mood=90))
            s.add(GiftState(telegram_id=tg, character_id=char, current_gift='rose', wine_left=3))
        s.add(ChatGuest(user_id=telegram_id, character_id='milana_01', guest_id='rita_01'))
        u.photo_credits = 321
        s.commit()
        u.ui_lang = 'en'; s.commit(); before = (u.photo_credits, u.ui_lang)
    return uid, oid, before


def test_reset_wipes_one_chat_only(db):
    from sqlalchemy import func, select
    from models.app_models import (ChatGuest, GiftState, Memory, Message, User, UserCharacterMood, UserWorld,
                                   WardrobeState)
    from models.relationship_models import UserCharacterRelationship
    from services import chat_reset
    from services.db import SessionLocal
    uid, oid, before = _seed(7001, 7002, 'Pak')
    assert chat_reset.reset_chat(7001, 'milana_01') == {'ok': True}
    with SessionLocal() as s:
        cnt = lambda m, *w: s.scalar(select(func.count()).select_from(m).where(*w))
        assert cnt(Message, Message.user_id == uid, Message.character_id == 'milana_01') == 0
        assert cnt(Memory, Memory.user_id == uid, Memory.character_id == 'milana_01') == 0
        assert cnt(UserCharacterMood, UserCharacterMood.user_id == uid, UserCharacterMood.character_id == 'milana_01') == 0
        assert cnt(UserCharacterRelationship, UserCharacterRelationship.user_id == uid,
                   UserCharacterRelationship.character_id == 'milana_01') == 0
        assert cnt(UserWorld, UserWorld.telegram_id == '7001', UserWorld.character_id == 'milana_01') == 0
        assert cnt(ChatGuest, ChatGuest.user_id == 7001) == 0
        w = s.get(WardrobeState, (7001, 'milana_01')); g = s.get(GiftState, (7001, 'milana_01'))
        assert w.worn_item is None and w.mood == 50 and g.current_gift is None and g.wine_left == 0
        # the other heroine of the same user and the other user's chat are untouched
        assert cnt(Message, Message.user_id == uid, Message.character_id == 'rita_01') == 1
        assert cnt(Memory, Memory.user_id == uid, Memory.character_id == 'rita_01') == 1
        assert cnt(UserWorld, UserWorld.telegram_id == '7001', UserWorld.character_id == 'rita_01') == 1
        assert cnt(Message, Message.user_id == oid) == 1 and cnt(Memory, Memory.user_id == oid) == 1
        assert cnt(UserWorld, UserWorld.telegram_id == '7002') == 1
        assert s.get(GiftState, (7002, 'milana_01')).current_gift == 'rose'
        # account data
        u = s.get(User, uid)
        assert (u.photo_credits, u.ui_lang) == before and u.photo_credits == 321


def test_reset_ends_a_duo_where_she_is_the_guest(db):
    from sqlalchemy import func, select
    from models.app_models import ChatGuest
    from services import chat_reset
    from services.db import SessionLocal
    _seed(7003, 7004, 'Pak')
    chat_reset.reset_chat(7003, 'rita_01')   # rita is the guest in milana's chat
    with SessionLocal() as s:
        assert s.scalar(select(func.count()).select_from(ChatGuest).where(ChatGuest.user_id == 7003)) == 0


def test_next_llm_context_is_empty_after_reset(db):
    from services import chat_reset
    from services.memory_service import get_memories, get_recent_messages
    uid, _, _ = _seed(7005, 7006, 'Pak')
    assert get_recent_messages(uid, 'milana_01', 20)
    chat_reset.reset_chat(7005, 'milana_01')
    assert get_recent_messages(uid, 'milana_01', 20) == []
    assert get_memories(uid, 'milana_01', 20) == []


def test_unknown_user_is_a_clean_error(db):
    from services import chat_reset
    assert chat_reset.reset_chat(990000000999, 'milana_01')['ok'] is False   # an id no other test creates


def test_endpoint_button_and_modal_are_wired():
    main = (ROOT / 'main.py').read_text()
    html = (ROOT / 'webapp' / 'index.html').read_text()
    assert "add_post('/webapp/api/chat/reset', _webapp_api_chat_reset)" in main
    assert "!= 'delete'" in main and 'chat_reset.reset_chat' in main
    for needle in ('id="featReset"', 'id="resetSheet"', 'id="resetGo"', "'/webapp/api/chat/reset?init_data='",
                   'Удалить этот чат?', 'Delete this chat?', 'Баланс и подписка сохранятся', "toast(L.reset_done)"):
        assert needle in html, needle

"""V3.77.6: wipe one chat (one user + one character): messages, memory, relationship, mood, world, duo guest and
the look she wears. The balance, subscription, language, admin flag and what he bought (wardrobe / gifts owned)
are never touched. Used by the bot /reset and by the Mini App «Удалить чат»."""
from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


def reset_chat(telegram_id: int, character_id: str) -> dict:
    from sqlalchemy import delete, or_, select
    from models.app_models import (CharacterState, ChatGuest, GiftState, User, UserCharacterMood, UserWorld,
                                   WardrobeState)
    from models.relationship_models import RelationshipEvent, RelationshipMilestone, UserCharacterRelationship
    from services.db import SessionLocal
    from services.memory_service import reset_conversation
    tg = int(telegram_id)
    with SessionLocal() as s:
        uid = s.scalar(select(User.id).where(User.telegram_id == str(tg)))
    if not uid:
        return {'ok': False, 'error': 'no_user'}
    # messages, memories, communication profile, open life events
    reset_conversation(uid, character_id)
    with SessionLocal() as s:
        rel = s.scalars(select(UserCharacterRelationship).where(
            UserCharacterRelationship.user_id == uid, UserCharacterRelationship.character_id == character_id)).first()
        if rel:
            s.execute(delete(RelationshipEvent).where(RelationshipEvent.user_character_id == rel.id))
            s.execute(delete(RelationshipMilestone).where(RelationshipMilestone.user_character_id == rel.id))
            s.delete(rel)
        state = s.scalars(select(CharacterState).where(
            CharacterState.user_id == uid, CharacterState.character_id == character_id)).first()
        if state:
            state.mood, state.energy, state.affection, state.playfulness, state.irritation = 'neutral', .65, .45, .55, 0
            state.location = state.outfit = state.hairstyle = state.pending_hook = None
            state.recent_outfits_json = state.recent_hairstyles_json = '[]'
        s.execute(delete(UserCharacterMood).where(
            UserCharacterMood.user_id == uid, UserCharacterMood.character_id == character_id))
        s.execute(delete(UserWorld).where(
            UserWorld.telegram_id == str(tg), UserWorld.character_id == character_id))
        # a Duo that includes her ends: she as the host, or she as somebody's guest
        s.execute(delete(ChatGuest).where(ChatGuest.user_id == tg, or_(
            ChatGuest.character_id == character_id, ChatGuest.guest_id == character_id)))
        # what she wears today and the gift on her; bought items stay owned
        w = s.get(WardrobeState, (tg, character_id))
        if w:
            w.worn_item = w.worn_day = None
            w.mood = 50
        g = s.get(GiftState, (tg, character_id))
        if g:
            g.current_gift = None
            g.wine_left = g.passion_left = 0
        s.commit()
    logger.info('chat reset user=%s character=%s', tg, character_id)
    return {'ok': True}

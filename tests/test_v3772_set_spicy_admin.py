"""V3.84.3: /set_spicy is owner-only, hidden from the menu, and writes the level."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_command_is_owner_only_and_not_in_menu():
    src = (ROOT / 'main.py').read_text(encoding='utf-8')
    i = src.index("@dp.message(Command('set_spicy'))")
    body = src[i:i + 1800]
    assert 'message.from_user.id != _sc.OWNER_SET_LEVEL_ID' in body and 'return' in body.split('OWNER_SET_LEVEL_ID')[1][:40]
    assert "BotCommand(command='set_spicy'" not in src
    from services import spicy_confidence as sc
    assert sc.OWNER_SET_LEVEL_ID == 6237849550


def test_admin_set_level_writes_and_clamps():
    from sqlalchemy import select
    from models.relationship_models import UserCharacterRelationship
    from services import spicy_confidence as sc
    from services.db import SessionLocal
    from services.user_service import ensure_user
    uid = ensure_user(6237849550, 'Owner')
    assert sc.admin_set_level(6237849550, 'rita_01', 10) == 10
    assert sc.admin_set_level(6237849550, 'lana_01', 99) == sc._MAX_LEVEL
    assert sc.admin_set_level(6237849550, 'lana_01', 0) == 1
    with SessionLocal() as s:
        row = s.scalar(select(UserCharacterRelationship).where(
            UserCharacterRelationship.user_id == uid, UserCharacterRelationship.character_id == 'rita_01'))
        assert row.spicy_confidence_level == 10

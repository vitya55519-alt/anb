"""V3.116.13: audit fixes — interrupt status by the internal user id, undefined names in main.py."""
import os
import re
from pathlib import Path

os.environ.setdefault('TELEGRAM_TOKEN', '123:test')

ROOT = Path(__file__).resolve().parents[1]
MAIN = (ROOT / 'main.py').read_text(encoding='utf-8')


def test_status_group_reads_the_row_by_internal_user_id():
    from services import db
    db.init_db()
    from services.user_service import ensure_user
    from services.db import SessionLocal
    from models.relationship_models import UserCharacterRelationship
    from services import interrupt_service as qz
    tg = 6237849550          # > INT32: the Telegram id used to be sent as users.id and overflowed Postgres
    uid = ensure_user(tg, 'A')
    stranger_tg = 7000000001
    stranger_uid = ensure_user(stranger_tg, 'B')
    with SessionLocal() as s:
        s.add(UserCharacterRelationship(user_id=uid, character_id='audit_char', marital_status='mar_boyfriend'))
        s.add(UserCharacterRelationship(user_id=stranger_uid, character_id='audit_char', marital_status='mar_single'))
        s.commit()
    assert qz.status_group(tg, 'audit_char') == 'taken'
    assert qz.status_group(stranger_tg, 'audit_char') == 'free'
    src = (ROOT / 'services' / 'interrupt_service.py').read_text(encoding='utf-8')
    assert 'UserCharacterRelationship.user_id == int(telegram_id)' not in src
    assert 'User.telegram_id == str(telegram_id)' in src


def test_main_has_no_undefined_root_or_datetime():
    assert "folder = ROOT / 'data'" not in MAIN
    assert "folder = Path(__file__).resolve().parent / 'data' / rel[0] / rel[1]" in MAIN
    assert not re.search(r'(?<![\w.])datetime\.utcnow\(\) - _td\(minutes=10\)', MAIN)
    # V3.116.53: utcnow() is deprecated — the naive-UTC «now» is built from an aware one
    assert '_PE.created_at > dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) - _td(minutes=10)' in MAIN
    assert 'utcnow()' not in MAIN

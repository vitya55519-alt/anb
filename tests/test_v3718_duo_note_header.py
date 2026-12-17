"""V3.71.8: the duo exit note is a system plate (never voiced); header layout."""
import os
from pathlib import Path

os.environ.setdefault("TELEGRAM_TOKEN", "123456:test-fake-token-for-static-tests-only")
os.environ.setdefault("OPENAI_API_KEY", "sk-test-fake-for-static-tests-only")
os.environ["DATABASE_URL"] = "sqlite:///:memory:"

from models.waifu_models import Base  # noqa: E402
from services.db import engine, SessionLocal  # noqa: E402

Base.metadata.create_all(engine)

from models.app_models import Message, User  # noqa: E402
from services.ui_lang import flow_text  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
MAIN = (ROOT / 'main.py').read_text(encoding='utf-8')
SPA = (ROOT / 'webapp' / 'index.html').read_text(encoding='utf-8')


def test_texts():
    assert flow_text('ru', 'guest_out', name='Алиса') == '👋 Алиса ушла — вы снова вдвоём'
    assert flow_text('en', 'guest_out', name='Alice') == "👋 Alice left — it's just the two of you again"


def test_note_saved_as_system_and_spa_plate():
    assert "origin='system' if note_is_system else None" in MAIN
    assert "'reply_system': note_is_system" in MAIN
    assert "m.origin === 'system' || m.system" in SPA
    assert 'Message.id == message_id' in (ROOT / 'services' / 'message_voice_service.py').read_text()


def test_system_message_cannot_be_voiced():
    from services import message_voice_service as v
    with SessionLocal() as s:
        u = User(telegram_id='9911')
        s.add(u)
        s.commit()
        m = Message(user_id=u.id, character_id='agata_01', role='assistant',
                    content='👋 Алиса ушла — вы снова вдвоём', origin='system')
        s.add(m)
        s.commit()
        mid = m.id
    res = v.reserve(9911, 'agata_01', mid, part=0, allow_paid=False, quoted_price=None)
    assert res.get('ok') is False and res.get('error') == 'not_found'


def test_header_css_and_labels():
    # V3.116.25: the header pill is 🎒 (backpack); «👥 Все девушки · 50» moved to «⚡ Ещё»
    assert "getElementById('chatAll').textContent = '🎒'" in SPA
    assert "'Все девушки · 50'" in SPA
    assert '.chat-head .lvlchip.strk:empty { display: none !important; }' in SPA
    assert '.chat-head .allpill { max-width: none; overflow: visible;' in SPA

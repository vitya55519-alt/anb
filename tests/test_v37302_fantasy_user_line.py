"""V3.73.2: the «✨ Фантазия» text reaches the dialogue; «Дуэт» / «50 девушек» stack."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_fantasy_saves_his_wish_as_a_user_line_before_her_media():
    src = (ROOT / 'main.py').read_text(encoding='utf-8')
    body = src.split('async def _webapp_api_chat_fantasy', 1)[1].split('async def _webapp_api_fantasy_photos', 1)[0]
    i_user = body.index("save_message(uid, character_id, 'user',")
    i_media = body.index("save_message(uid, character_id, 'assistant', content, media_kind=media_kind")
    assert i_user < i_media and "origin='user_input'" in body[i_user:i_user + 200]
    assert '[:300]' in body[i_user - 200:i_user]


def test_header_pills_are_stacked_in_one_column():
    html = (ROOT / 'webapp' / 'index.html').read_text(encoding='utf-8')
    # V3.72.9: the two-storey column is gone; the catalogue pill sits in one row
    assert '<div class="duocol">' not in html and 'id="chatInvite"' not in html
    assert 'class="allbtn" id="chatAll"' in html

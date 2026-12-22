"""V3.116.55: owner's «косяки по фото» — a player-made girl without any picture
leaves other people's grid, the character page never shows the browser's
broken-image icon, and a renamed girl's card text follows her new name."""
from __future__ import annotations

import re
from pathlib import Path

from services import webapp_service as ws
from services.custom_character_service import save_custom_character

INDEX = (Path(__file__).resolve().parents[1] / 'webapp' / 'index.html').read_text(encoding='utf-8')
PARAMS = {'name': 'Лиза', 'style': 'style_real', 'age': 'age_confident'}


def test_photoless_persona_is_found_and_one_with_an_avatar_is_not():
    bare = save_custom_character(777011551, display_name='Ию', params=PARAMS)
    shot = save_custom_character(777011552, display_name='Ада', params=PARAMS, avatar_file_id='tg-avatar')
    out = ws._batch_photoless([bare.character_id, shot.character_id])
    assert bare.character_id in out and shot.character_id not in out
    assert ws._batch_photoless([]) == set()


def test_the_grid_hides_them_from_everyone_but_the_author():
    src = Path(ws.__file__).read_text(encoding='utf-8')
    body = src[src.index('def api_characters('):src.index('rel_levels = _batch_rel_levels(telegram_id')]
    assert 'photoless = _batch_photoless(' in body
    assert 'c.character_id not in mine_ids' in body and 'c.character_id != selected' in body


def test_page_carousel_falls_back_to_a_placeholder():
    assert "const NOIMG = 'data:image/svg+xml" in INDEX
    page = INDEX[INDEX.index('function openCharPage(el)'):INDEX.index("const dots = document.getElementById('charDots');")]
    assert 'onerror="this.onerror=null;this.src=NOIMG"' in page


def test_rename_carries_into_the_card_text():
    src = Path(ws.__file__).read_text(encoding='utf-8')
    body = src[src.index('def edit_creator_character('):src.index('def delete_creator_character(')]
    assert "re.sub(r'(?<![\\w-])' + re.escape(old_name)" in body
    old, new = 'Лиза', 'Алина'
    bio = 'Лиза знает, как одним взглядом заставить забыть обо всём. Лизавета — не она.'
    out = re.sub(r'(?<![\w-])' + re.escape(old) + r'(?![\w-])', new, bio)
    assert out.startswith('Алина знает') and 'Лизавета' in out

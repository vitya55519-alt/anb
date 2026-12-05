import re
from pathlib import Path

from services import photo_looks, seedream_prompt
from services.private_photo_service import LOCATIONS, MOODS, _MOOD_EXPRESSIONS

ROOT = Path(__file__).resolve().parents[1]


def test_lists_expanded_with_prompts():
    assert len(LOCATIONS) == 17 and len(MOODS) == 16  # + random each
    for x in LOCATIONS + MOODS:
        if x['id'] != 'random':
            assert x.get('name_ru') and x.get('name_en')
    for x in LOCATIONS[-11:-1] + MOODS[-9:-1]:
        assert x.get('prompt')
    for m in MOODS[-9:-1]:
        assert m['id'] in _MOOD_EXPRESSIONS
    assert next(l for l in LOCATIONS if l['id'] == 'studio')['name_en'] == '📸 Photo studio'
    assert LOCATIONS[-1]['id'] == 'random' and MOODS[-1]['id'] == 'random'


def test_looks_catalog_and_finalize():
    assert len([x for x in photo_looks.LOOKS if x['group'] == 'fashion']) == 5
    assert len([x for x in photo_looks.LOOKS if x['group'] == 'private']) == 5
    cat = photo_looks.catalog('en')
    assert all(c['base'] in ('outfit', 'lingerie') for c in cat)
    tok = photo_looks.LOOK_CTX.set('wearing tiny revealing bikini on a sunny beach')
    try:
        out = seedream_prompt.finalize('A photo\nWARDROBE: jeans\nCAMERA/POSE: waist-up selfie')
    finally:
        photo_looks.LOOK_CTX.reset(tok)
    assert 'LOOK (overrides' in out and 'bikini' in out and 'WARDROBE: jeans' not in out
    assert 'LOOK (overrides' not in seedream_prompt.finalize('A photo')


def test_ui_wiring():
    h = (ROOT / 'webapp/index.html').read_text()
    assert h.count('grid-template-columns:1fr 1fr;gap:8px') >= 2 and 'grid-column:1/-1' in h
    assert 'data-look' in h and 'look: opts.look' in h
    m = (ROOT / 'main.py').read_text()
    assert "body.get('look')" in m and "'looks': photo_looks.catalog" in m

"""V3.116.80 (owner: «каждый ур была новая одежда»): every scene card has a new look on each closeness level."""
import json
from pathlib import Path

import pytest

from data import scene_outfits as SO
from data import scene_outfits_more as M
from services import content_i18n as ci
from services import wardrobe180 as W

ROOT = Path(__file__).resolve().parent.parent
PRIVATE = ('private_bedroom', 'hotel_night')     # underwear on show is allowed at home after level 6


def test_every_scene_has_ten_different_looks():
    assert set(SO._LADDER) == set(SO.SCENE_PHOTO_OUTFITS)
    for sid in SO.SCENE_PHOTO_OUTFITS:
        for spicy in (False, True):
            looks = [SO.level_look(sid, step, spicy) for step in range(1, 11)]
            assert len({en for en, _ in looks}) == 10, (sid, spicy)
            assert len({name for _, name in looks}) == 10, (sid, spicy)
            assert all(name.endswith(' (18+)') == spicy for _, name in looks), sid


def test_next_look_walks_the_ladder():
    for step in range(1, 10):
        name, level = SO.next_look('home_sofa', step, False)
        assert level == step + 1 and name == SO.level_look('home_sofa', step + 1)[1]
    assert SO.next_look('home_sofa', 10, True) == ('', 0)


def test_romance_looks_are_dressed_and_keep_the_place():
    for sid in SO.SCENE_PHOTO_OUTFITS:
        for step in range(1, 11):
            if step == 3:
                continue                          # the card look, unchanged
            en, _ = SO.level_look(sid, step)
            assert not W._NUDE_RE.search(en), (sid, step)
            if not (sid in PRIVATE and step >= 6):
                assert not W.shows_underwear(en), (sid, step, en)
            if sid in M.GATE_MORE:
                assert W.gate_scene(sid, en, False) == M.GATE_MORE[sid], (sid, step, en)


def test_resolved_outfit_follows_the_level():
    seen = [SO.resolve_scene_outfit('beach_sunset', 'romance', 'scene_auto', level=lv)[1] for lv in range(1, 11)]
    assert len(set(seen)) == 10
    assert SO.resolve_scene_outfit('beach_sunset', 'romance', 'scene_auto')[1] == 'Бикини и парео'
    assert SO.resolve_scene_outfit('beach_sunset', 'uncensored_18', 'scene_auto', level=9)[1] == seen[8] + ' (18+)'


@pytest.mark.parametrize('lang', ci.TARGETS)
def test_every_look_name_is_translated(lang):
    d = json.loads((ROOT / 'data' / 'i18n' / f'{lang}.json').read_text(encoding='utf-8'))
    names = {SO.level_look(sid, step)[1] for sid in SO.SCENE_PHOTO_OUTFITS for step in range(1, 11)}
    missing = [n for n in names if n not in d or f'{n} (#+)' not in d]
    assert not missing, missing[:5]


def test_look_line_of_the_card_is_translated():
    assert 'outfit_name_ru' not in ci.SKIP_KEYS

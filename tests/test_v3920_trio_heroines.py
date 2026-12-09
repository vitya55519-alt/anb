"""V3.92.0: Ангелина, Сабина, Снежана — adult heroines from the owner's photos, with refs and the big butt lock."""
import json
from pathlib import Path

from services import photo_service as ps
from services.character_card_service import DEFAULT_CARDS
from services.storylines_data import PLOTS

TRIO = {'angelina_01': 'angelina', 'sabina_01': 'sabina', 'snezhana_01': 'snezhana'}


def test_trio_is_on_the_roster_with_adult_ages_and_full_names():
    for cid, folder in TRIO.items():
        card = DEFAULT_CARDS[cid]
        assert card['age'] >= 25 and card['is_visible']
        assert len(card['short_bio'].split(',')[0].split()) == 3, cid   # Имя Отчество Фамилия
        persona = json.loads(Path(f'data/characters/{cid}.json').read_text(encoding='utf-8'))
        assert persona['is_adult'] and persona['age'] >= 25
        for asset in persona['visual_identity']['reference_assets']:
            assert Path(f'data/references/{folder}/{asset}').is_file(), asset


def test_trio_gets_big_round_butt_in_body_and_lock():
    for cid in TRIO:
        assert 'big, juicy, round' in ps.BODY_SPECS[cid]
        assert 'BUTT LOCK' in ps.bust_lock_line(cid)
    assert 'big, juicy, round' in ps.GARDEN_BUTT_LOCK


def test_trio_has_seven_plots_each():
    for cid in TRIO:
        assert len(PLOTS[cid]) == 7


def test_angelina_matches_her_photo_and_has_an_h_cup():
    import json
    from PIL import Image
    from services import photo_service as ps
    d = json.load(open('data/characters/angelina_01.json', encoding='utf-8'))['visual_identity']
    assert 'H cup' in ps.BODY_SPECS['angelina_01'] and 'H cup' in d['description']
    assert d['seedream_identity_anchor'] == '02_angelina_identity.png'
    assert 'BUST LOCK: her bust is exactly H cup' in ps.bust_lock_line('angelina_01')
    for name, side in (('00_angelina_canonical_face.png', 700), ('02_angelina_identity.png', 1000)):
        assert max(Image.open(f'data/references/angelina/{name}').size) >= side

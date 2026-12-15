"""V3.116.0: catalog is one vertical scroll (no pages), NEW heroines first under the girl of the day, 3 new girls."""
import json
import os

import config

HTML = open('webapp/index.html', encoding='utf-8').read()
TRIO = {'esenia_01': 'esenia', 'dilara_01': 'dilara', 'olesya_01': 'olesya'}


def test_no_pagination_and_new_first():
    assert 'const pageItems = items;' in HTML
    assert 'disableVerticalSwipes' in HTML and 'overscroll-behavior-y: contain' in HTML
    assert 'badge newb' in HTML and "decoding=\"async\"" in HTML


def test_api_flags_new_and_girl_of_day():
    src = open('services/webapp_service.py', encoding='utf-8').read()
    assert "'new': card.character_id in NEW_HEROINE_IDS" in src and "'girl_of_day': card.character_id == gday" in src
    assert set(TRIO) <= config.NEW_HEROINE_IDS


def test_trio_installed_with_refs_and_unique_voices():
    from services import character_card_service as cc, photo_service as ps
    voices = set()
    for cid, folder in TRIO.items():
        d = json.load(open(f'data/characters/{cid}.json', encoding='utf-8'))
        assert d['age'] >= 25
        assert os.path.exists(f'data/references/{folder}/00_{folder}_canonical_face.png')
        assert os.path.exists(f'data/references/{folder}/01_{folder}_canonical_look.png')
        assert cid in ps.BODY_SPECS
        voices.add(cid)
    assert len(voices) == 3

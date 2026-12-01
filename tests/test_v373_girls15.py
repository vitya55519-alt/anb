"""V3.73: the owner's fifteen new heroines."""
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
IDS = ['sienna', 'holly', 'brooke', 'scarlett', 'candy', 'mei', 'daisy', 'raven', 'bambi', 'vesper',
       'lilac', 'maya', 'kelly', 'sophie', 'ivy', 'lexi']
VULGAR = {'sienna_01', 'brooke_01', 'candy_01', 'bambi_01', 'vesper_01', 'lexi_01'}


@pytest.mark.parametrize('f', IDS)
def test_persona_card_refs_and_plots(f):
    cid = f'{f}_01'
    data = json.loads((ROOT / 'data' / 'characters' / f'{cid}.json').read_text(encoding='utf-8'))
    assert data['is_adult'] is True and data['age'] >= 22
    assert (ROOT / 'data' / 'references' / f / f'00_{f}_canonical_face.png').stat().st_size > 5000
    assert (ROOT / 'data' / 'references' / f / f'01_{f}_canonical_look.png').stat().st_size > 5000
    from services.character_card_service import DEFAULT_CARDS
    assert DEFAULT_CARDS[cid]['age'] >= 22 and DEFAULT_CARDS[cid]['is_visible']
    from services.storylines_data import PLOTS
    assert len(PLOTS[cid]) == 7


def test_five_are_dirty_from_start_and_raven_is_not():
    from services.chat_service import DIRTY_FROM_START, EXPLICIT_CHAT_RULE, VULGAR_START_LINES, explicit_chat_line
    assert VULGAR <= set(DIRTY_FROM_START) and set(VULGAR_START_LINES) == VULGAR
    assert 'raven_01' not in DIRTY_FROM_START
    assert explicit_chat_line('new', adult_confirmed=True, dirty_start=True) == EXPLICIT_CHAT_RULE
    assert explicit_chat_line('new', adult_confirmed=False, dirty_start=True) == ''  # the 18+ gate stays


def test_raven_is_slow_and_vulgar_are_fast():
    from services.relationship_engine import CHARACTER_PACE, PACE_HINTS
    assert CHARACTER_PACE['raven_01'] < 0.6
    assert all(CHARACTER_PACE[c] >= 1.5 for c in VULGAR)
    assert 'отшивает' in PACE_HINTS['raven_01']

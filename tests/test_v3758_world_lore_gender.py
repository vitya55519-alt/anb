import pathlib

from services import chat_service as cs, my_world

SRC = (pathlib.Path(__file__).resolve().parent.parent / 'services' / 'chat_service.py').read_text()


def _world(wid):
    d = dict(my_world.WORLDS[wid], world_id=wid)
    d.setdefault('memory', '')
    return d


def test_zombie_block_cuts_modern_lore():
    b = my_world.prompt_block(_world('zombie'))
    assert 'WORLD LORE ISOLATION' in b and 'laptop' in b
    assert 'NO husband working in the next room' in b and 'Civilization has collapsed' in b


def test_other_worlds_get_isolation_but_not_zombie_line():
    b = my_world.prompt_block(_world('medieval'))
    assert 'WORLD LORE ISOLATION' in b and 'Civilization has collapsed' not in b


def test_gender_name_and_mood_rules_ride_every_dialogue_turn():
    assert 'GENDER & GRAMMAR (STRICT)' in cs.CONSISTENCY_BLOCK and 'сама' in cs.CONSISTENCY_BLOCK
    assert 'LOGICAL CONSISTENCY' in cs.CONSISTENCY_BLOCK and 'USER NAME USAGE' in cs.CONSISTENCY_BLOCK
    assert "'content': CONSISTENCY_BLOCK" in SRC


def test_temperature_is_cool():
    assert cs.DIALOGUE_TEMPERATURE <= 0.85 and cs.DIALOGUE_TEMPERATURE_RETRY <= cs.DIALOGUE_TEMPERATURE


def test_world_drops_marital_role():
    assert '_world_on' in SRC and 'novel_marital = \'\'' in SRC

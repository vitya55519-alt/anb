from pathlib import Path

from services import strip_game as sg

SRC = (Path(__file__).resolve().parents[1] / 'main.py').read_text()


def test_duo_note_is_adult_and_balanced():
    assert 'both adults' in sg.DUO_NOTE and 'exactly the same stage of the game' in sg.DUO_NOTE


def test_strip_render_uses_guest_and_skips_solo_cache():
    assert "_cgs_s.get_guest, telegram_id, character_id" in SRC
    assert "use_pool = stage < 2 and not duo_guest" in SRC
    assert SRC.count("duo_guest=duo_guest") >= 1
    assert "duo_head_lock(character_id, duo_guest)" in SRC


def test_fantasy_beings_rule_keeps_animal_limit():
    from services import my_world
    assert 'werewolf' in my_world.FANTASY_BEINGS_RULE and 'Real animals' in my_world.FANTASY_BEINGS_RULE
    w = my_world.WORLDS['dark_fantasy']
    blk = my_world.prompt_block({'world_id': 'dark_fantasy', 'setting': w['setting'], 'roles': '', 'memory': '',
                                 'custom_prompt': '', 'historical': True, 'dark': True, 'outfits': [], 'locations': []})
    assert 'FANTASY BEINGS' in blk

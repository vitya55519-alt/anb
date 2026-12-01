from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_duo_prompts_demand_different_outfits():
    from services.photo_service import duo_head_lock
    head = duo_head_lock('lexi_01', 'candy_01')
    assert 'DIFFERENT OUTFITS' in head and 'never identical' in head
    src = (ROOT / 'services' / 'photo_service.py').read_text(encoding='utf-8')
    assert 'outfit and pose' not in src
    assert 'wears her OWN outfit' in src


def test_borscht_greeting_is_gone_from_seed_and_cleaned_once():
    from services import greeting_service as g
    assert not any('борщ' in row[0].lower() for row in g.SEED_UNIVERSAL)
    assert callable(g.sync_remove_borscht)
    main = (ROOT / 'main.py').read_text(encoding='utf-8')
    assert 'greeting_service.sync_remove_borscht' in main


def test_lexi_installed_and_dirty_from_start():
    from services.chat_service import DIRTY_FROM_START
    assert 'lexi_01' in DIRTY_FROM_START
    assert (ROOT / 'data' / 'references' / 'lexi' / '00_lexi_canonical_face.png').exists()

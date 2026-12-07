"""V3.84.2: three buttons under her photo (no «Оживить») and the 3x10 compact wardrobe."""
from pathlib import Path

from services import undress_stages, wardrobe_catalog as wc
from services.wardrobe_catalog import ITEMS, SECTIONS

INDEX = Path('webapp/index.html').read_text(encoding='utf-8')
MAIN = Path('main.py').read_text(encoding='utf-8')


def _bubble_block():
    a = INDEX.index('const bare = room ||')
    return INDEX[a:a + 2200]


def test_photo_buttons_are_undress_butt_chest_without_animate():
    b = _bubble_block()
    assert 'data-pact="undress"' in b and 'data-pact="butt"' in b and 'data-pact="chest"' in b
    assert 'data-pact="animate"' not in b
    assert "pa_butt: 'Попа'" in INDEX and "pa_chest: 'Грудь'" in INDEX


def test_closeups_share_the_undress_gate_and_price():
    assert "action not in ('animate', 'undress', 'butt', 'chest')" in MAIN
    assert "_closeup = action in ('butt', 'chest')" in MAIN
    # the same spend branch pays all three
    assert "if action in ('undress', 'butt', 'chest'):\n            from config import UNDRESS_PEACH_COST" in MAIN


def test_closeup_prompt_reframes_without_undressing():
    for k in ('butt', 'chest'):
        p = undress_stages.closeup_prompt(k)
        assert 'same hairstyle' in p and 'Adult woman' in p
        assert 'nude' not in p.lower().split('avoid:')[0]
    assert 'buttocks' in undress_stages.closeup_prompt('butt')
    assert 'cleavage' in undress_stages.closeup_prompt('chest')


def test_wardrobe_is_three_sections_of_ten_on_a_500_to_1000_ladder():
    assert SECTIONS[:3] == ('wear', 'jewel', 'adult')
    for sec in SECTIONS[:3]:
        items = [i for i in ITEMS if i.section == sec]
        assert len(items) == 10, sec
        prices = [i.price for i in items]
        assert prices[0] == 500 and prices[-1] == 1000 and prices == sorted(prices)
    assert {i.kind for i in ITEMS if i.section == 'adult'} == {'adult'}


def test_wardrobe_list_is_compact_without_pictures():
    from services import wardrobe_service as ws
    cat = ws.catalog(1, 'x')
    assert [s['key'] for s in cat['sections']] == ['wear', 'jewel', 'adult']
    assert all(it['art'] == '' for s in cat['sections'] for it in s['items'])
    assert 'class="wd-row' in INDEX

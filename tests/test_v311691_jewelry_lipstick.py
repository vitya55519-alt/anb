"""V3.116.91 — the shop's «💎 Украшения» tab: jewellery and lipstick colours he gives her, on her in photos and
in the chat; each piece can be put on or taken off."""
import json
import random
from pathlib import Path

from models.app_models import Base
from services import looks_fx, seedream_prompt
from services import wardrobe_service as wd
from services.db import engine

ROOT = Path(__file__).resolve().parents[1]
MAIN = (ROOT / 'main.py').read_text(encoding='utf-8')
APP = (ROOT / 'webapp' / 'index.html').read_text(encoding='utf-8')

PROMPT = ('SCENE: at home.\n'
          'BODY IDENTITY: slim.\n'
          'MAKEUP: a soft red lip and a thin winged liner — a clean evening look.\n'
          'JEWELLERY AND ACCESSORIES: a thin silver chain.\n'
          'Avoid: blur.')


def _uid():
    Base.metadata.create_all(engine)
    return random.randint(10**9, 2 * 10**9)


def test_lipstick_is_its_own_list():
    uid = _uid()
    data = wd.catalog(uid, 'anna_01', 'ru')
    lips = data['lips']
    assert len(lips) == 10 and len({x['color'] for x in lips}) == 10
    assert all(x['price'] == 300 and x['color'].startswith('#') and not x['owned'] for x in lips)
    assert [s['key'] for s in data['sections']] == ['wear', 'jewel', 'adult']
    wd.grant(uid, 'anna_01', 'lip_red')
    data = wd.catalog(uid, 'anna_01', 'ru')
    assert data['owned_wear'] == 0
    assert [x['id'] for x in data['lips'] if x['on']] == ['lip_red']


def test_one_piece_per_place_and_on_off():
    uid = _uid()
    for iid in ('earrings', 'pendant', 'hoops'):
        wd.grant(uid, 'anna_01', iid)
    assert set(wd.looks(uid, 'anna_01')['jewels']) == {'pendant', 'hoops'}   # the new earrings replaced the old
    assert wd.set_on(uid, 'anna_01', 'earrings', True)
    assert set(wd.looks(uid, 'anna_01')['jewels']) == {'pendant', 'earrings'}
    assert wd.set_on(uid, 'anna_01', 'pendant', False)
    assert wd.looks(uid, 'anna_01')['jewels'] == ['earrings']
    wd.grant(uid, 'anna_01', 'jewel_set')                                    # ears and neck at once
    assert wd.looks(uid, 'anna_01')['jewels'] == ['jewel_set']
    assert not wd.set_on(uid, 'anna_01', 'choker', True)                     # not hers
    assert not wd.set_on(uid, 'anna_01', 'sweater', True)
    assert wd.looks(uid, 'lana_01') == {'jewels': [], 'lip': ''}


def test_one_lipstick_at_a_time():
    uid = _uid()
    wd.grant(uid, 'anna_01', 'lip_red')
    wd.grant(uid, 'anna_01', 'lip_plum')
    assert wd.looks(uid, 'anna_01')['lip'] == 'lip_plum'
    assert wd.set_on(uid, 'anna_01', 'lip_red', True)
    assert wd.looks(uid, 'anna_01')['lip'] == 'lip_red'
    assert wd.set_on(uid, 'anna_01', 'lip_red', False)
    assert wd.looks(uid, 'anna_01')['lip'] == ''


def test_photo_and_chat_follow_what_is_on():
    uid = _uid()
    wd.grant(uid, 'anna_01', 'pendant')
    wd.grant(uid, 'anna_01', 'lip_wine')
    line = wd.chat_line(uid, 'anna_01')
    assert wd.get('pendant').say in line and 'помадой' in line and 'винная' in line
    assert 'heart pendant' in wd.photo_overrides(uid, 'anna_01', 'cafe', 'day_casual')['accessory']
    wd.set_on(uid, 'anna_01', 'pendant', False)
    wd.set_on(uid, 'anna_01', 'lip_wine', False)
    assert 'accessory' not in wd.photo_overrides(uid, 'anna_01', 'cafe', 'day_casual')
    assert wd.chat_line(uid, 'anna_01') == '' or 'помадой' not in wd.chat_line(uid, 'anna_01')


def test_prompt_gets_her_pieces_and_colour():
    uid = _uid()
    wd.grant(uid, 'anna_01', 'pendant')
    wd.grant(uid, 'anna_01', 'lip_coral')
    looks_fx.activate(uid, 'anna_01')
    try:
        out = looks_fx.apply_looks(PROMPT)
        assert 'HIS JEWELLERY' in out and wd.get('pendant').prompt in out
        assert 'thin silver chain' not in out                       # the random set gives way to his gift
        assert 'LIPSTICK: she wears ' + wd.get('lip_coral').prompt in out
        assert 'soft red lip' not in out and 'winged liner' in out   # no second lip colour
        assert looks_fx.apply_looks(out) == out
        assert out.index('LIPSTICK:') < out.index('Avoid:')
        for skip in ('EDIT THE REFERENCE photo.\nAvoid: x', 'TWO WOMEN in frame.\nAvoid: x'):
            assert looks_fx.apply_looks(skip) == skip
        final = seedream_prompt.finalize(PROMPT)
        assert 'LIPSTICK:' in final and 'HIS JEWELLERY' in final
    finally:
        looks_fx.clear()
    assert looks_fx.apply_looks(PROMPT) == PROMPT


def test_every_render_path_reads_the_looks():
    from services import body_fx
    uid = _uid()
    wd.grant(uid, 'anna_01', 'lip_black')
    body_fx.activate(uid, 'anna_01')
    assert looks_fx.LOOKS_CTX.get()['lip'] == wd.get('lip_black').prompt
    body_fx.keep_as_framed(uid, 'anna_01', '')   # an edit of her photo keeps what that photo shows
    assert looks_fx.LOOKS_CTX.get() is None
    from services.private_photo_service import _SPICY_NEVER_TRIM
    assert 'HIS JEWELLERY' in _SPICY_NEVER_TRIM and 'LIPSTICK:' in _SPICY_NEVER_TRIM


def test_endpoint_and_shop_tab():
    assert "add_post('/webapp/api/wardrobe/look', _webapp_api_wardrobe_look)" in MAIN
    assert MAIN.count('async def _webapp_api_wardrobe_look(') == 1
    assert "elif item.kind == 'lip':" in MAIN
    assert 'paid_peaches_balance=wallet[\'paid\']' in MAIN
    for s in ("['jewel', '💎 ' + R('Украшения')]", "SHOP_TAB === 'jewel'", 'function shopJewel(', 'function wardrobeGifted(',
              "wardrobePost(it.owned ? 'look' : 'buy'", '.wd2-it .lipdot'):
        assert s in APP, s


def test_titles_translated_in_every_language():
    lips = [i for i in wd.ITEMS if i.kind == 'lip']
    for lang in ('es', 'it', 'fr', 'zh', 'ja', 'bn'):
        d = json.loads((ROOT / 'data' / 'i18n' / f'{lang}.json').read_text(encoding='utf-8'))
        missing = [i.en for i in lips if i.en not in d]
        assert not missing, (lang, missing)

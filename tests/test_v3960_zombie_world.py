"""V3.96.0: zombie world — locations, outfits, story chapters that unlock clothes; no gore."""
from pathlib import Path

from services import my_world as mw, my_world_wear as ww

MAIN = Path('main.py').read_text(encoding='utf-8')
HTML = Path('webapp/index.html').read_text(encoding='utf-8')


def _w(n=0):
    return {'world_id': 'zombie', 'msg_count': n, 'setting': mw.WORLDS['zombie']['setting'], 'roles': '', 'memory': ''}


def test_content_is_rich():
    z = mw.WORLDS['zombie']
    assert len(z['locations']) >= 10 and len(z['buttons']) >= 10 and len(z['outfits']) >= 5
    assert len(z['intros_ru']) >= 5 and mw.intro_text('zombie') in z['intros_ru']
    assert len(ww.HAIRSTYLES['zombie']) >= 6 and len(ww.scene_items(_w())) >= 12
    btns = mw.location_buttons(_w())
    # V3.116.17: zombie keeps fixed places (services/world_places.py), the saved one is active
    assert len(btns) == 8 and btns[0]['label'] == '🏚 Баррикада' and btns[0]['key'] == 'zb_barricade'


def test_chapters_follow_messages():
    assert mw.chapter_of(_w(0)) == 0 and mw.chapter_of(_w(15)) == 1 and mw.chapter_of(_w(500)) == 5
    assert mw.chapter_of({'world_id': 'custom', 'msg_count': 99}) == -1   # V3.116.53: medieval has chapters now
    info = mw.chapter_info(_w(20))
    assert info['n'] == 2 and info['title'] == 'Вылазка' and info['left'] == 15
    assert 'JUST STARTED' in mw.chapter_line(_w(35)) and 'Сигнал' in mw.chapter_line(_w(35))


def test_chapter_unlocks_clothes():
    def locked(n):
        return {x['id'] for x in ww.wardrobe_items(_w(n)) if x.get('locked')}
    assert len(locked(0)) == 10 and len(locked(15)) == 8 and not locked(200)
    row = next(x for x in ww.wardrobe_items(_w(0)) if x['id'] == 'c0')
    assert row['unlock'] == 'Откроется в главе 2 «Вылазка»'
    assert "'error': 'chapter_locked'" in MAIN and 'take_new_chapter' in MAIN
    assert 'if (it.locked)' in HTML and 'w.new_chapter' in HTML


def test_prompt_has_plot_and_no_gore():
    b = mw.prompt_block(_w(40))
    assert 'STORY OF THIS WORLD' in b and 'CURRENT CHAPTER 3/6' in b and 'ZOMBIES STAY OFF-SCREEN' in b
    assert 'Never describe bites, blood' in b
    text = repr(mw.WORLDS['zombie']) + repr(ww.CHAPTER_WARDROBE)
    for bad in ('blood', 'gore', 'corpse', 'wound'):
        assert bad not in text.replace('Never describe bites, blood, wounds, corpses, killing or gore', '')

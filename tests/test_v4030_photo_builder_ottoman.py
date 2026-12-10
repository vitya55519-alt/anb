from pathlib import Path

from services import photo_builder as pb
from services import undress_stages as us
from services import my_world

ROOT = Path(__file__).resolve().parents[1]


def test_locked_outfit_gives_level_note():
    r = pb.compose(None, 'rita_01', 1, True, 'bedroom', 'l_lace', 'mirror')
    assert r['error'] == 'locked' and 'Откроется на 3 уровне отношений (сейчас 1 ур.)' in r['note']


def test_low_levels_keep_underwear():
    r = pb.compose(None, 'rita_01', 3, True, 'bath', 'l_lace', 'back')
    assert pb.UNDERWEAR in r['outfit'] and r['scene'] == 'lingerie' and not r['nude']


def test_nude_needs_level4_and_uncensored():
    assert pb.compose(None, 'x', 4, False, 'bedroom', 'n_shirt', 'sit')['error'] == 'nude_needs_uncensored'
    assert pb.compose(None, 'x', 3, True, 'bedroom', 'n_shirt', 'sit')['error'] == 'locked'
    r = pb.compose(None, 'x', 4, True, 'bedroom', 'n_shirt', 'random')
    assert r['nude'] and r['scene'] == 'personal' and pb.UNDERWEAR not in r['outfit'] and r['pose']


def test_spec_lists():
    assert len(pb.LOCATIONS) == 9 and len(pb.POSES) == 8 and pb.POSES[0][0] == 'random'
    assert {c for c, _ in pb.CATEGORIES} == {'casual', 'evening', 'lingerie', 'nude'}


def test_ottoman_replaces_places_and_filters_modern():
    w = {'world_id': 'ottoman'}
    assert [x['id'] for x in pb.locations(w)][0] == 'ot_harem' and len(pb.locations(w)) == 5
    r = pb.compose(w, 'x', 1, False, 'ot_hammam', 'o_kaftan', 'mirror')
    head = pb.prompt_head(r)
    assert head.startswith('PHOTO BUILDER') and my_world.OTTOMAN_NEGATIVE in head
    assert 'ottoman' in my_world.WORLDS and 'Никаких телефонов' in my_world.WORLDS['ottoman']['plot']
    assert pb.compose(w, 'x', 5, True, 'bedroom', 'o_kaftan', 'mirror')['error'] == 'bad_location'


def test_menu_locks_and_admin_only():
    m = pb.menu(None, 'x', 2, False, admin=False)
    assert 'admin' not in m and 'admin' in pb.menu(None, 'x', 2, False, admin=True)
    items = {i['id']: i for c in m['categories'] for i in c['items']}
    assert items['l_lace']['locked'] and not items['e_mini']['locked']


def test_closeups_never_bare():
    for kind in ('chest', 'butt'):
        p = us.closeup_prompt(kind, location='a bedroom', outfit='a dress', explicit=True)
        assert 'no bare breasts' in p and 'topless' not in p.replace('no ', '')


def test_custom_prompt_and_wiring():
    assert pb.custom_prompt('Корсет', 'red', 'Стринги', '') == 'a corset (red), a thong'
    main = (ROOT / 'main.py').read_text()
    assert "/webapp/api/photo-builder" in main and "'builder_' + _pb_spec['error']" in main
    html = (ROOT / 'webapp/index.html').read_text()
    assert 'renderPhotoBuilder' in html and 'builder: opts.builder' in html and '🛠 Конструктор одежды' in html
    assert 'BUILDER_CTX' in (ROOT / 'services/seedream_prompt.py').read_text()

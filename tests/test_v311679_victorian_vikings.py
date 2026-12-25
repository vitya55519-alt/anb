"""V3.116.79 (owner: «ещё 2 мира есть: викторианская эпоха и викинги, там вообще мрак ничего не проработано»):
both were only a chip in «Свой мир»; now they are full preset worlds with places, looks, chapters and a story."""
import json
import re
from pathlib import Path

import pytest

from services import body_fx as fx
from services import content_i18n as ci
from services import extra_worlds as xw
from services import my_world as mw
from services import place_fit as pf
from services import story_worlds as sw
from services import world_places as wp

WORLDS = ('victorian', 'vikings')
HTML = Path('webapp/index.html').read_text(encoding='utf-8')
CY = re.compile('[А-Яа-яЁё]')


def test_both_are_preset_worlds_with_a_new_badge():
    cat = {c['id']: c for c in mw.catalog('ru')}
    for wid in WORLDS:
        assert wid in mw.PRESET_ORDER and cat[wid]['new'] and wid in sw.IDS
    assert cat['victorian']['prem'] and not cat['vikings']['prem']
    assert cat['victorian']['name'] == 'Викторианская эпоха' and cat['vikings']['name'] == 'Викинги'
    chips = [c.lower() for c in mw.CUSTOM_CHIPS['ru']]
    assert not any('виктор' in c or 'викинг' in c for c in chips), 'they are worlds now, not «Свой мир» ideas'


@pytest.mark.parametrize('wid', WORLDS)
def test_world_is_fully_worked_out(wid):
    w = xw.WORLDS[wid]
    assert len(w['buttons']) == 10 and len(w['outfits']) == 5 and len(w['his_roles']) == 4
    assert len(w['intros_ru']) == len(w['intros_en']) == 5
    assert len(xw.CHAPTERS[wid]) == 6 and len(xw.HAIRSTYLES[wid]) == 6
    assert len(xw.WARDROBE[wid]) == 10 and len(xw.CHAPTER_WARDROBE[wid]) == 8
    assert [len(t) for t in xw.OUTFIT_TIERS[wid]] == [4, 4, 4]
    assert [s[4] for s in xw.SCENES[wid]] == [False] * 6 + [True] * 6
    assert len(wp.PLACES[wid]) == 8 and wid in fx._W and wid in xw.LATEST
    assert 'Never' in w['safety'] and 'урок' not in json.dumps(w, ensure_ascii=False).lower()
    sp = sw.get(wid)
    assert sp.default_place == next(iter(wp.PLACES[wid])) and set(sp.threats) == set(wp.PLACES[wid])
    for e in sp.endings.values():
        assert Path('webapp/art/' + e[5]).stat().st_size > 50_000


def test_the_app_lists_them():
    for wid in WORLDS:
        assert f"'{wid}'" in re.search(r'const STORY_W = \[([^\]]+)\];', HTML).group(1)
    assert "victorian: R('🎩 Туалетный столик')" in HTML and "vikings: R('🌿 Снадобья')" in HTML


def test_poses_fit_the_new_places():
    """A forest, a fjord or a ship deck has no bed; the copper tub is a bath."""
    for key in ('vk_pier', 'vk_forest', 'vk_ship', 'vk_aurora', 'vk_thing'):
        assert not pf.offers(wp.PLACES['vikings'][key][2]) & {'bed', 'soft'}, key
    for wid in WORLDS:
        for s in xw.SCENES[wid]:
            if s[0].endswith('_bath'):
                assert pf.kind(s[5]) in ('bath', None) and 'bed' not in pf.offers(s[5])


@pytest.mark.parametrize('lang', ('es', 'it', 'fr', 'zh', 'ja', 'bn'))
def test_names_places_and_scenes_read_in_six_languages(lang):
    texts = []
    for wid in WORLDS:
        texts += [xw.WORLDS[wid]['en']] + [b[1] for b in xw.WORLDS[wid]['buttons']]
        texts += [p[1] for p in wp.PLACES[wid].values()] + [s[3] for s in xw.SCENES[wid]]
        texts += [c[2] for c in xw.CHAPTERS[wid]] + [r[2] for r in xw.WARDROBE[wid]]
    missing = [t for t in texts if ci.lookup(t, lang) is None]
    assert not missing, (lang, missing[:5])
    assert ci.lookup('🎩 Туалетный столик', lang) and ci.lookup('🌿 Снадобья', lang)

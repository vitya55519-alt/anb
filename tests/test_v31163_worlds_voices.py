"""V3.116.3: +10 outfits / +10 photo scenes per world, +10 «Характер в общении» voices."""
from services import char_voice as cv
from services import my_world_more as more
from services import my_world_wear as ww

WORLDS = ('ottoman', 'medieval', 'dark_fantasy', 'space', 'cyberpunk', 'pirates', 'zombie', 'japan')
NEW_VOICES = ('untouchable', 'librarian', 'stewardess', 'cop', 'vampire', 'bride', 'cowgirl', 'gamer',
              'photographer', 'boutique')


def test_ten_new_outfits_and_scenes_in_every_world():
    for wid in WORLDS:
        assert len(more.MORE_WARDROBE[wid]) == 10 and len(more.MORE_SCENES[wid]) == 10, wid
        names = [r[1] for r in ww.WARDROBE[wid]]
        assert len(names) == len(set(names)) and all(r in ww.WARDROBE[wid] for r in more.MORE_WARDROBE[wid]), wid
        ids = [r[0] for r in ww.SCENES[wid]]
        assert len(ids) == len(set(ids)) and all(r in ww.SCENES[wid] for r in more.MORE_SCENES[wid]), wid
        assert all(len(i) <= 30 for i in ids)
        assert all(300 <= r[3] <= 500 and r[4].endswith('no coat, no bag') for r in more.MORE_WARDROBE[wid])
        priv = [r for r in more.MORE_SCENES[wid] if r[4]]
        assert priv and all('(18+)' in r[2] and '(18+)' in r[3] for r in priv), wid
        assert all('(18+)' not in r[2] for r in more.MORE_SCENES[wid] if not r[4]), wid


def test_items_reach_the_ui_and_extend_is_idempotent():
    rows = ww.wardrobe_items({'world_id': 'medieval'}, 'ru')
    assert 'Маскарадный наряд' in [r['name'] for r in rows]
    assert len({r['id'] for r in rows}) == len(rows)
    sc = ww.scene_items({'world_id': 'japan'}, 'ru')
    assert 'В рёкане (18+)' in [s['name'] for s in sc]
    before = {k: len(v) for k, v in ww.WARDROBE.items()}, {k: len(v) for k, v in ww.SCENES.items()}
    more.extend(ww.WARDROBE, ww.SCENES)
    assert before == ({k: len(v) for k, v in ww.WARDROBE.items()}, {k: len(v) for k, v in ww.SCENES.items()})


def test_ten_new_voices():
    opts = {o['id']: o for o in cv.options()}
    for vid in NEW_VOICES:
        assert vid in cv.VOICES and len(cv.PREFIX + vid) <= 16
        assert cv.PREFIX + vid in opts
        assert cv.voice_id(cv.PREFIX + vid, 'x') == vid
        assert 'В романтике' in cv.VOICES[vid][3] and 'Без цензуры' in cv.VOICES[vid][3]
    assert cv.VOICES['untouchable'][1] == 'Неприступная недотрога'
    assert len({v[1] for v in cv.VOICES.values()}) == len(cv.VOICES)
    assert cv.BASE[:14] == cv.BASE and 'untouchable' not in cv.BASE


def test_five_dirty_voices_v31164():
    ids = [o['id'] for o in cv.options()]
    for vid in ('moaner', 'quickie', 'slave', 'toys', 'cheater'):
        assert vid in cv.VULGAR and len(cv.PREFIX + vid) <= 16 and cv.PREFIX + vid in ids[:len(cv.VULGAR)]
        assert 'мат' in cv.VOICES[vid][3].split('«Без цензуры»')[1]
    assert 'стоп-слово' in cv.VOICES['slave'][3]


def test_stepmom_voice_v31165():
    card = cv.VOICES['stepmom'][3]
    assert cv.VOICES['stepmom'][1] == 'Развратная мачеха' and 'stepmom' in cv.VULGAR
    assert 'взрослый мужчина' in card and 'по крови нет' in card and 'детство' in card
    assert 'мат' in card.split('«Без цензуры»')[1]

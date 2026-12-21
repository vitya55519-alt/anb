"""V3.116.24: three new worlds — ☢️ «Сталкер», 🧊 «Зимовка», 🔥 «Пекло +52» (owner: «добавь мир сталкера и станция в
арктике, и жара»). Every world feature works as in the zombie world; adults only, no gore, nude only in 18+ scenes."""
import contextvars
import re
from pathlib import Path

import main  # noqa: F401  (the app and its routes load with the new worlds)
from services import extra_worlds as xw
from services import my_world as mw
from services import my_world_wear as ww
from services import world_places as wp

HTML = Path('webapp/index.html').read_text(encoding='utf-8')
SEEDREAM = Path('services/seedream_prompt.py').read_text(encoding='utf-8')
IDS = ('stalker', 'arctic', 'heatwave')


def _w(wid, n=0, key=''):
    w = mw.WORLDS[wid]
    return {'world_id': wid, 'msg_count': n, 'setting': w['setting'], 'roles': '', 'memory': '', 'level': 5,
            'locations': list(w['locations']), 'outfits': list(w['outfits']), 'quick_buttons': [],
            'location_key': key or mw.PLACE_WORLDS[wid][1], '_user_key': ('t24', wid), 'dark': w['dark'],
            'historical': w['historical']}


def test_worlds_are_in_the_catalog_with_a_new_badge():
    assert xw.V24_IDS == IDS   # V3.116.26: the «NEW» badge moved to the seven newer worlds
    i = mw.PRESET_ORDER.index('zombie')
    assert mw.PRESET_ORDER[i + 1:i + 4] == list(IDS) and mw.PRESET_ORDER[-1] == 'custom'
    cat = {c['id']: c for c in mw.catalog('ru')}
    assert cat['stalker']['name'] == 'Сталкер: Зона' and cat['arctic']['name'] == 'Зимовка: Арктика'
    assert cat['heatwave']['name'] == 'Пекло +52' and cat['heatwave']['emoji'] == '🔥'
    assert not any(cat[w]['new'] for w in IDS) and not cat['zombie']['new']
    assert mw.world_name('arctic', 'en') == '🧊 Arctic Station'
    assert '.plotitem .wnew' in HTML and '(w.new ? \'<span class="wnew">NEW</span>\'' in HTML
    assert 'Сталкер, Зимовка, Пекло +52' in HTML


def test_content_is_as_rich_as_the_zombie_world():
    for wid in IDS:
        w = mw.WORLDS[wid]
        assert not w['historical'] and len(w['locations']) == len(w['buttons']) == 10 and len(w['outfits']) >= 5, wid
        assert len(w['intros_ru']) == len(w['intros_en']) == 5 and mw.intro_text(wid) in w['intros_ru'], wid
        assert w['intro_ru'] == w['intros_ru'][0] and mw.intro_text(wid, 'en') in w['intros_en']
        assert w['roles_ru'].startswith('Ты в этом мире') and 'NEVER' not in w['safety'] and 'Never' in w['safety']
        assert len(ww.HAIRSTYLES[wid]) == 6 and len(ww.WARDROBE[wid]) == 10 and len(ww.CHAPTER_WARDROBE[wid]) == 8
        assert [len(t) for t in ww.OUTFIT_TIERS[wid]] == [4, 4, 4]
        assert all(300 <= r[3] <= 500 and r[4].endswith('no bag') for r in ww.WARDROBE[wid]), wid
        assert all(2 <= c[0] <= 6 and 400 <= c[4] <= 500 for c in ww.CHAPTER_WARDROBE[wid]), wid
        names = [r[1] for r in ww.WARDROBE[wid]] + [c[2] for c in ww.CHAPTER_WARDROBE[wid]]
        assert len(names) == len(set(names)), wid
    assert mw.WORLDS['stalker']['dark'] and mw.WORLDS['heatwave']['dark'] and not mw.WORLDS['arctic']['dark']


def test_story_chapters_follow_messages():
    for wid in IDS:
        assert [c[0] for c in mw.CHAPTERS[wid]] == [0, 15, 35, 60, 90, 125]
        assert mw.chapter_of(_w(wid, 0)) == 0 and mw.chapter_of(_w(wid, 500)) == 5
        assert all('«' not in c[1] for c in mw.CHAPTERS[wid])   # the chapter title sits inside «…» in the prompt
    assert mw.chapter_info(_w('stalker', 60))['title'] == 'Выброс'
    assert 'JUST STARTED' in mw.chapter_line(_w('arctic', 35)) and 'Пурга' in mw.chapter_line(_w('arctic', 35))
    rows = ww.wardrobe_items(_w('heatwave', 20), 'ru')
    assert len(rows) == 18 and len({r['id'] for r in rows}) == 18
    locked = [r for r in rows if r.get('locked')]
    assert locked and all(r['chapter'] >= 3 for r in locked) and 'Откроется в главе 3 «Ледник»' in locked[0]['unlock']


def test_plot_safety_and_rules_reach_both_prompts():
    for wid in IDS:
        w = _w(wid, 2)
        pb, tb = mw.prompt_block(w), mw.top_block(w)
        assert mw.WORLDS[wid]['plot'][:60] in pb and mw.WORLDS[wid]['safety'] in pb and mw.WORLDS[wid]['safety'] in tb
        assert mw.WORLDS[wid]['roles_ru'] in tb and 'FIRST CHAPTER HEAT' in pb and xw.HOT_START[wid] in pb
        assert 'CURRENT PLACE' in pb and wp.STORY[mw.PLACE_WORLDS[wid][1]] in pb
        assert (mw.NO_MODERN_LIFE_RULE in pb) == (wid == 'heatwave')
    text = ' '.join(mw.WORLDS[w]['plot'] + mw.WORLDS[w]['safety'] for w in IDS).lower()
    for bad in ('student', 'school', 'teen', 'daughter', 'sister'):
        assert bad not in text, bad
    assert 'gore' in text and 'never describe' in text


def test_places_in_the_world_bar():
    for wid in IDS:
        places = wp.PLACES[wid]
        assert len(places) == (10 if wid == 'stalker' else 8) and wp.DEFAULT[wid]   # V3.116.52: «Сталкер» +Депо, +Сердце Зоны == next(iter(places)) == mw.PLACE_WORLDS[wid][1]
        btns = mw.location_buttons(_w(wid), 'ru')
        assert [b['key'] for b in btns] == list(places) and btns[0]['active']
        assert any(v[4] for v in places.values()) and any(not v[4] for v in places.values())
    assert {'sk_camp', 'ar_aurora', 'hw_pool'} <= mw.OUTDOOR_LOCATIONS and 'ar_sauna' not in mw.OUTDOOR_LOCATIONS
    assert mw.is_place_key('hw_ice') and mw.is_place_key('sk_decon')


def test_place_is_saved_per_pair():
    tg = 99011724
    assert mw.set_world(tg, ['p_01'], 'arctic')
    assert mw.get_world(tg, 'p_01')['location_key'] == 'ar_wardroom'
    assert mw.set_location(tg, ['p_01'], 'ar_sauna')
    assert mw.get_world(tg, 'p_01')['location_key'] == 'ar_sauna'
    assert not mw.set_location(tg, ['p_01'], 'hw_pool')   # a place of another world
    assert mw.get_world(tg, 'p_01')['location_key'] == 'ar_sauna'


def test_photo_tags_dressed_tier_private_and_negatives():
    for wid in IDS:
        def run(priv, key=''):
            mw.PRIVATE_SCENE.set(priv)
            return mw.photo_tags(_w(wid, 30, key))
        pos, neg = contextvars.copy_context().run(run, False)
        assert any(o in pos for o in ww.OUTFIT_TIERS[wid][1]), wid   # level 5 -> tier 2
        assert 'LOCATION: ' + wp.PLACES[wid][mw.PLACE_WORLDS[wid][1]][2] in pos and mw.DRESSED_NEGATIVE in neg
        assert (mw.DARK_NEGATIVE in neg) == mw.WORLDS[wid]['dark']
        ppos, pneg = contextvars.copy_context().run(run, True)
        assert any(o in ppos for o in mw.WORLDS[wid]['outfits']) and mw.DRESSED_NEGATIVE not in pneg
        out_key = next(k for k, v in wp.PLACES[wid].items() if v[4])
        assert wp.OUTDOOR_NEGATIVE in contextvars.copy_context().run(run, False, out_key)[1]


def test_modern_clothes_survive_the_scrubber():
    assert "keep_outfit=_w.get('world_id') in my_world.KEEP_OUTFIT_WORLDS" in SEEDREAM
    assert set(IDS) | {'zombie'} <= set(mw.KEEP_OUTFIT_WORLDS)
    line = 'OUTFIT (fits this world): a tight black tank top, denim shorts, a bikini top.'
    assert ww.scrub_modern(line, keep_outfit=True) == line and 'denim' not in ww.scrub_modern(line)


def test_photo_scenes_half_private_and_gated():
    for wid in IDS:
        sc = ww.scene_items(_w(wid), 'ru')
        assert len(sc) == 12 and sum(1 for s in sc if s['private']) == 6, wid
        assert len({s['id'] for s in sc}) == 12 and all(s['id'].startswith('w_') and len(s['id']) <= 30 for s in sc)
        assert all(('(18+)' in s['name']) == s['private'] for s in sc), wid
        assert all(('(18+)' in s['name']) == s['private'] for s in ww.scene_items(_w(wid), 'en')), wid
    for wid in IDS:   # dressed tier looks never name underwear or nudity
        for o in sum(ww.OUTFIT_TIERS[wid], []):
            assert not re.search(r'\b(bra|lingerie|panties|thong|naked|nude|topless)\b', o, re.I), (wid, o)
    for rows in [ww.WARDROBE[w] for w in IDS] + [[r[1:] for r in ww.CHAPTER_WARDROBE[w]] for w in IDS]:
        for r in rows:
            assert not re.search(r'\b(naked|nude|topless|nothing else)\b', r[4], re.I), r


def test_massage_and_hot_first_chapter():
    for wid in IDS:
        acts = wp.world_actions({'world_id': wid}, 'ru')
        assert [a['id'] for a in acts] == ['massage', 'photo_here'] and acts[0]['text'] == xw.MASSAGE[wid][0]
        assert 'массаж' in acts[0]['text'] and 'massage' in wp.world_actions({'world_id': wid}, 'en')[0]['text']
        assert xw.HOT_START[wid] in wp.hot_start_line(_w(wid, 3)) and wp.hot_start_line(_w(wid, wp.HOT_START_MSGS)) == ''


def test_unmapped_in_the_180_wardrobe_scene_sheet():
    from services import wardrobe180
    src = Path('services/wardrobe180.py').read_text(encoding='utf-8')
    assert all(f"'{wid}':" not in src for wid in IDS)   # like zombie: the world's own scenes, not the modern sheet
    assert hasattr(wardrobe180, 'scenes_view')

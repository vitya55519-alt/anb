"""V3.116.42: two admin-only worlds — 🦴 «Гоблины» and ☣️ «Вирус желания» (owner: «этот мир с гоблинами, только для
меня пока, как для админа, проработай его одежда и т.д., а кем играть я буду сам выбирать»; «щупальцы и монстры секс
с ними все добровольно, только для меня»). Only an admin sees and starts them; he picks his own role from chips."""
import asyncio
import json
import re
from pathlib import Path

import config
import main
from services import body_fx as B
from services import extra_worlds as xw
from services import extra_worlds3 as x3
from services import my_world as mw
from services import my_world_wear as ww
from services import world_places as wp

HTML = Path('webapp/index.html').read_text(encoding='utf-8')
IDS = ('goblins', 'virus')
ADMIN = 6_200_000_042
USER = 7_200_000_042


def _w(wid, n=2, key='', roles=''):
    w = mw.WORLDS[wid]
    return {'world_id': wid, 'msg_count': n, 'setting': w['setting'], 'roles': roles, 'memory': '', 'level': 5,
            'locations': list(w['locations']), 'outfits': list(w['outfits']), 'quick_buttons': [],
            'location_key': key or (mw.PLACE_WORLDS.get(wid) or (None, ''))[1], '_user_key': ('t42', wid), 'dark': w['dark'],
            'historical': w['historical'], 'uid': '42', 'worn_outfit': ''}


def _admin(monkeypatch):
    monkeypatch.setattr(config, 'ADMIN_TELEGRAM_IDS', {ADMIN})


# ── only the admin sees and starts them ─────────────────────────────────

def test_catalog_hides_the_worlds_from_everyone_but_the_admin(monkeypatch):
    _admin(monkeypatch)
    # V3.116.51 (owner: «для админа оставь только гоблины мир, остальное для всех»): 🦠 is open now (💎)
    assert mw.ADMIN_ONLY_WORLDS == frozenset(xw.ADMIN_ONLY) == frozenset({'goblins'})
    i = mw.PRESET_ORDER.index('dark_fantasy')
    assert mw.PRESET_ORDER[i + 1:i + 3] == list(IDS)
    plain = {c['id']: c for c in mw.catalog('ru')}
    assert 'goblins' not in plain and 'dark_fantasy' in plain
    assert plain['virus']['prem'] and plain['virus']['new'] and 'admin' not in plain['virus']
    cat = {c['id']: c for c in mw.catalog('ru', admin=True)}
    assert cat['goblins']['admin'] and cat['goblins']['new'] and 'admin' not in cat['dark_fantasy']
    assert cat['goblins']['emoji'] == '🦴' and cat['virus']['name'] == 'Вирус желания'
    assert mw.is_admin(ADMIN) and not mw.is_admin(USER) and not mw.is_admin('bad')
    assert mw.world_allowed('goblins', ADMIN) and not mw.world_allowed('goblins', USER)
    assert mw.world_allowed('virus', USER) and mw.needs_premium('virus', USER) and not mw.needs_premium('virus', ADMIN)
    assert mw.world_allowed('medieval', USER) and mw.world_allowed('default', USER)
    assert not mw.set_world(USER, ['anna_01'], 'goblins')   # the store refuses too


def test_api_lists_and_starts_only_for_the_admin(monkeypatch):
    from aiohttp.test_utils import make_mocked_request
    _admin(monkeypatch)
    who = {'id': USER}
    monkeypatch.setattr(main.webapp_service, 'validate_init_data', lambda s: [('user', '{}')])
    monkeypatch.setattr(main.webapp_service, 'init_data_user', lambda pairs: dict(who))
    monkeypatch.setattr(main, '_world_lang', lambda tid: 'ru')

    def get():
        r = asyncio.run(main._webapp_api_world(make_mocked_request('GET', '/webapp/api/world?init_data=x')))
        return [p['id'] for p in json.loads(r.body)['presets']]

    def post(wid):
        req = make_mocked_request('POST', '/webapp/api/world?init_data=x')

        async def body():
            return {'character_id': 'anna_01', 'world_id': wid}
        req.json = body
        return asyncio.run(main._webapp_api_world(req))

    assert 'goblins' not in get() and 'virus' in get()
    r = post('goblins')
    assert r.status == 403 and json.loads(r.body)['error'] == 'admin_only'
    r = post('virus')   # V3.116.51: open to everyone, with Premium
    assert r.status == 402 and json.loads(r.body)['error'] == 'premium_required'
    who['id'] = ADMIN
    assert set(IDS) <= set(get())


# ── he picks his own role ───────────────────────────────────────────────

def test_role_chips_reach_the_catalog_and_both_prompts(monkeypatch):
    _admin(monkeypatch)
    cat = {c['id']: c for c in mw.catalog('ru', admin=True)}
    gb = [r['t'] for r in cat['goblins']['roles']]
    vr = [r['t'] for r in cat['virus']['roles']]
    assert gb == ['👑 Вождь клана', '🗡 Гоблин-воин', '🛡 Рыцарь-напарник', '🍺 Трактирщик', '🧙 Шаман клана']
    assert '🐙 Образец Т-7 «Мартин»' in vr and '👹 Мутант Громила' in vr and len(vr) == 6
    assert all(len(r['v']) <= 200 for c in IDS for r in cat[c]['roles'])
    en = {c['id']: c for c in mw.catalog('en', admin=True)}
    assert en['virus']['roles'][4]['t'] == '🐙 Specimen T-7 Martin'
    assert 'Лиана' not in json.dumps(mw.WORLDS['virus'], ensure_ascii=False)
    role = cat['goblins']['roles'][0]['v']
    pb, tb = mw.prompt_block(_w('goblins', roles=role)), mw.top_block(_w('goblins', roles=role))
    assert f'HIS ROLE (he picked it himself' in pb and role in pb
    assert mw.WORLDS['goblins']['roles_ru'] in tb and f'Его роль (он выбрал её сам): {role}' in tb
    assert mw.HIS_ROLE_EMPTY_EN in mw.prompt_block(_w('virus'))
    # an ordinary world keeps the old «Роли» line
    assert 'Роли: я рыцарь.' in mw.top_block(_w('medieval', roles='я рыцарь'))


def test_sheet_has_role_chips_admin_badge_and_shop_tabs():
    assert 'id="worldRoleChips"' in HTML and 'id="worldRoleBox"' in HTML and 'data-role=' in HTML
    assert "world_role_pick: 'Кем играешь ты — выбери или впиши своё'" in HTML
    assert "world_role_pick: 'Who you play — pick one or write your own'" in HTML
    assert '<span class="wnew">ADMIN</span>' in HTML
    assert "goblins: R('🦴 Снадобья'), virus: R('🧪 Сыворотки')" in HTML


# ── content in the extra_worlds format ──────────────────────────────────

def test_content_is_as_rich_as_the_other_worlds():
    for wid in IDS:
        w = mw.WORLDS[wid]
        assert len(w['locations']) == len(w['buttons']) == 10 and len(w['outfits']) >= 5, wid
        assert len(w['intros_ru']) == len(w['intros_en']) == 5 and mw.intro_text(wid) in w['intros_ru'], wid
        assert w['roles_ru'].startswith('Ты в этом мире') and 'NEVER' not in w['safety'] and 'Never' in w['safety']
        assert len(ww.HAIRSTYLES[wid]) == 6 and len(ww.WARDROBE[wid]) == 10 and len(ww.CHAPTER_WARDROBE[wid]) == 8
        assert [len(t) for t in ww.OUTFIT_TIERS[wid]] == [4, 4, 4] and len(ww.SCENES[wid]) == 12
        assert all(300 <= r[3] <= 500 and r[4].endswith('no bag') for r in ww.WARDROBE[wid]), wid
        assert all(2 <= c[0] <= 6 and 400 <= c[4] <= 500 for c in ww.CHAPTER_WARDROBE[wid]), wid
        names = [r[1] for r in ww.WARDROBE[wid]] + [c[2] for c in ww.CHAPTER_WARDROBE[wid]]
        assert len(names) == len(set(names)), wid
        assert [c[0] for c in mw.CHAPTERS[wid]] == [0, 15, 35, 60, 90, 125]
        assert len(wp.PLACES[wid]) == 8 and xw.MASSAGE[wid][0].count('массаж') == 1 and xw.HOT_START[wid]
    assert mw.WORLDS['goblins']['historical'] and not mw.WORLDS['virus']['historical']
    assert all(mw.WORLDS[w]['dark'] for w in IDS)
    assert 'virus' in mw.NO_CIVILIZATION_WORLDS and 'virus' in mw.KEEP_OUTFIT_WORLDS
    assert 'goblins' not in mw.EVERYDAY_WORLDS and 'virus' not in mw.EVERYDAY_WORLDS
    assert not set(IDS) & set(xw.NEW_IDS)


def test_adult_consent_rules_in_the_text():
    for wid in IDS:
        w = mw.WORLDS[wid]
        text = (w['plot'] + ' ' + w['safety']).lower()
        for bad in ('student', 'school', 'teen', 'daughter', 'sister', 'child', 'kid'):
            assert not re.search(r'\b' + bad, text), (wid, bad)
        assert 'consent' in text and 'gore' in text and '«стоп»' in text
        assert 'cages' in text and 'force' in text
        for o in sum(ww.OUTFIT_TIERS[wid], []):
            assert not re.search(r'\b(bra|lingerie|panties|thong|naked|nude|topless)\b', o, re.I), (wid, o)
        for r in list(ww.WARDROBE[wid]) + [c[1:] for c in ww.CHAPTER_WARDROBE[wid]]:
            assert not re.search(r'\b(naked|nude|topless|nothing else|nothing under)\b', r[4], re.I), r
    gb = mw.WORLDS['goblins']
    assert 'adult' in gb['plot'] and 'man-sized' in gb['plot'] and 'nobody is a slave' in gb['safety']
    vr = mw.WORLDS['virus']
    assert 'ZOMBIES ARE MINDLESS AND STAY OFF-SCREEN' in vr['safety'] and 'THE SPORES DO NOT TAKE HER WILL' in vr['safety']
    assert 'her own invitation and consent' in vr['safety'] and 'real animals' in vr['safety']
    assert 'Мартин' in vr['setting'] and 'Громила' in vr['setting']


def test_world_rules_clan_law_and_spore_lust():
    gb = mw.mech_line(_w('goblins'))
    assert gb.startswith('CLAN LAW') and 'grown adult warrior' in gb and '«стоп»' in gb
    assert xw.mech_line('goblins') == x3.mech_line('goblins')
    lvl = {k: xw.mech_line('virus', location_key=k) for k in wp.PLACES['virus']}
    assert 'похоть 1/3' in lvl['vr_base'] and 'похоть 2/3' in lvl['vr_forest'] and 'похоть 3/3' in lvl['vr_lab']
    assert all('VirusClean IX' in v and 'do not take her will' in v for v in lvl.values())
    assert set(x3.SPORES) == set(wp.PLACES['virus'])
    # the other worlds keep their own rules
    assert 'держит лицо' in xw.mech_line('invisible') and xw.mech_line('stalker') == ''
    for wid in IDS:
        pb, tb = mw.prompt_block(_w(wid)), mw.top_block(_w(wid))
        ml = mw.mech_line(_w(wid))
        assert ml[:50] in pb and ml[:50] in tb and mw.WORLDS[wid]['safety'] in pb and xw.HOT_START[wid] in pb
        assert mw.FANTASY_BEINGS_RULE in pb and mw.WORLD_RULE_EN in pb
    assert mw.NO_MODERN_LIFE_RULE in mw.prompt_block(_w('virus'))


# ── photos show only her ────────────────────────────────────────────────

def test_photo_setting_keeps_the_frame_to_her_alone():
    creature = re.compile(r'goblin|zomb|tentacle|mutant|creature|monster|Мартин|Громила|Гракх|clan', re.I)
    for wid in IDS:
        w = mw.WORLDS[wid]
        assert creature.search(w['setting']) and not creature.search(w['photo_setting']), wid
        pos, neg = mw.photo_tags(_w(wid))
        # V3.116.49: with his place picked only the world's look (before the colon) stays, never the list of places
        assert f"SETTING: {w['photo_setting'].split(':')[0]}." in pos and w['setting'] not in pos
        for b in w['buttons']:
            assert not creature.search(b[2]), b
        for s in ww.SCENES[wid]:
            assert not creature.search(s[-1]), s
        for bg in (p[2] for p in wp.PLACES[wid].values()):
            assert not creature.search(bg), bg
        for o in sum(ww.OUTFIT_TIERS[wid], []) + [r[4] for r in ww.WARDROBE[wid]] + [c[5] for c in ww.CHAPTER_WARDROBE[wid]]:
            assert not creature.search(o), o
    assert 'modern clothes' in mw.photo_tags(_w('goblins'))[1]    # historical → anti-modern negative
    # an ordinary world still uses its own setting
    assert f"SETTING: {mw.WORLDS['medieval']['setting']}." in mw.photo_tags(_w('medieval'))[0]


def test_body_packs_for_both_worlds():
    gb, vr = B.PACKS['goblins'], B.PACKS['virus']
    assert gb['trader'] == 'Шаман Урзаг' and vr['trader'] == 'Торговый автомат'
    assert gb['items'] == ['gb_moss', 'gb_boar', 'gb_berry', 'gb_belt', 'gb_antidote']
    assert B.ITEMS['vr_antidote']['name'] == 'VirusClean IX' and B.ITEMS['vr_antidote']['kind'] == 'antidote'
    assert B.ITEMS['vr_peach']['fx'] == {'butt': 1} and B.ITEMS['gb_moss']['fx'] == {'bust': 1}


# ── owner, same build: «обведи золотой линией все», «гардероб не найти», «макияж как клоун» ──────

def test_every_sheet_button_wears_the_gold_line():
    css = HTML.split('/* V3.116.42 (владелец: «кнопки', 1)[1].split('</style>', 1)[0]
    for sel in ('.capsheet .captabs button', '.capsheet .duorow .dr-b', '.wd-tabs button', '.ps-chips button',
                '.shopchips button', '.wd2-it', '.ps-card', '.featitem', '.capsheet .cap-close'):
        assert sel in css, sel
    assert 'border: 1px solid rgba(201,164,92,.5)' in css and '.hair-grid button { border-color: rgba(201,164,92,.5); }' in css
    assert HTML.index('/* V3.116.42 (владелец: «кнопки') > HTML.index('.featitem { display: flex')   # wins the cascade


def test_wardrobe_is_easy_to_find():
    photo = HTML.split('id="photoList"', 1)[1].split('</div>', 1)[0]
    assert 'id="phWardrobe" class="hot"' in photo and 'id="phBuild" class="hot"' in photo   # a pair under «Готовые сцены»
    assert "g('lbPhWardrobe').textContent = ru ? 'Гардероб' : tx('Wardrobe');" in HTML
    assert "getElementById('phWardrobe').addEventListener('click', () => { closeCapSheet(); openWardrobe(); });" in HTML
    sheet = HTML.split('function renderSceneSheet()', 1)[1].split('function pbOpenBuilder', 1)[0]
    assert sheet.index('class="ps-top"') < sheet.index('data-psid=') and sheet.count('data-pswd="1"') == 1
    assert "hairBtnHtml() + top + '<div class=\"featgroup\">'" in sheet and sheet.count('data-psbuild="1"') == 1


def test_makeup_is_soft_and_blended():
    from services import character_preferences as cp
    from services import photo_service as ps
    heavy = re.compile(r'false lashes|glitter|bold|cherry|dark shadow|dark eyeshadow|bright red|sculpted contour|'
                       r'overlined|juicy|dramatic|voluminous', re.I)
    for m in ps.MAKEUP_POOL + ps.MAKEUP_POOL_EXTENDED + ps.MAKEUP_LIGHT + ps.MAKEUP_LIGHT_GLAM + ps.MAKEUP_EVENING:
        assert not heavy.search(m), m
    favs = {str(p.get('preferred_makeup') or '') for p in cp.CHARACTER_PREFERENCES.values()}
    assert favs and not any(heavy.search(f) for f in favs)
    assert 'true-to-life makeup' in ps.MAKEUP_REAL and '{MAKEUP_REAL}' in (Path('services/photo_service.py')
                                                                         .read_text(encoding='utf-8'))
    it = B.item('salon')
    assert not heavy.search(it['extra_en'] + it['makeup_en']) and 'natural lip line' in it['makeup_en']
    assert all(not re.search(r'overlined|juicy', t) and 'natural' in t for t in B.STEP_EN['lips'].values())
    fx = {'steps': {'lips': 1}, 'extra': [], 'worn_parts': set(), 'makeup': it['makeup_en']}
    t, _ = B.apply_prompt('PHOTO IDENTITY: x.\nBODY IDENTITY: y.\nMAKEUP: m.\nAvoid: z.', fx)
    assert "soft like a real woman's makeup" in t and 'clearly visible in this photo' not in t


def test_lash_extensions_and_no_red_cheeks():
    """Owner: «ресницы надо сделать красивыми, что сделанные, а макияж — щёки красные вот что я имел в виду»."""
    from services import character_preferences as cp
    from services import mood_service, mood_visual, photo_expression_service, pov_photo, scene_photo, seedream_prompt
    from services import photo_service as ps
    red = re.compile(r'\bblush\b(?!-)|blushing smile|flushed cheeks|rosy cheeks|warmed cheekbones|rouge', re.I)
    pools = ps.MAKEUP_POOL + ps.MAKEUP_POOL_EXTENDED + ps.MAKEUP_LIGHT + ps.MAKEUP_LIGHT_GLAM + ps.MAKEUP_EVENING
    assert not [m for m in pools if red.search(m)]
    assert not [p.get('preferred_makeup') for p in cp.CHARACTER_PREFERENCES.values()
                if red.search(str(p.get('preferred_makeup') or ''))]
    assert 'lash extensions' in ps.MAKEUP_REAL and 'even, matte, natural complexion' in ps.MAKEUP_REAL
    assert not re.search(r'cheek|blush', ps.MAKEUP_REAL)              # naming them in the prompt draws them
    assert 'lash extensions' in B.item('salon')['makeup_en'] and not red.search(B.item('salon')['makeup_en'])
    for src in (mood_service, mood_visual, photo_expression_service, pov_photo, scene_photo):
        assert not red.search(Path(src.__file__).read_text(encoding='utf-8')), src.__name__
    assert not re.search(r'cheek|blush|clown', seedream_prompt.UNIFIED_NEGATIVE)
    assert 'salon-done eyelash extensions' in B.item('salon')['extra_en']

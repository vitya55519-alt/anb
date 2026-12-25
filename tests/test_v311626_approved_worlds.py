"""V3.116.26: the seven approved worlds — 🏝 «Остров», 🏛 «Помпеи → Рим», 👻 «Невидимка», 📱 «Ошиблась номером», 🚪 «Шкаф»,
🎲 «Жребий», 🌑 «Ночь без правил» — and «🌍 Наряды мира» in Магазин → Одежда (owner: «покупка одежды в мирах,
соответствующая тематике, купил и модель сразу примеряет, только за платные персики»)."""
import contextvars
import json
import re
from datetime import datetime, timezone
from pathlib import Path

import main  # noqa: F401  (the app and its routes load with the new worlds)
from models.app_models import User
from services import body_fx as B
from services import extra_worlds as xw
from services import extra_worlds2 as x2
from services import my_world as mw
from services import my_world_wear as ww
from services import npc_partner
from services import world_places as wp
from services import world_wear_shop as ws
from services.db import SessionLocal

HTML = Path('webapp/index.html').read_text(encoding='utf-8')
MAIN = Path('main.py').read_text(encoding='utf-8')
IDS = ('island', 'pompeii', 'invisible', 'wrong_number', 'closet', 'lottery', 'no_rules')
EVERYDAY = ('invisible', 'wrong_number', 'closet', 'lottery', 'no_rules')
PFX = {'island': 'il', 'pompeii': 'pm', 'invisible': 'iv', 'wrong_number': 'wn', 'closet': 'cl', 'lottery': 'lt',
       'no_rules': 'nr'}


def _w(wid, n=0, key='', uid='', worn=''):
    w = mw.WORLDS[wid]
    return {'world_id': wid, 'msg_count': n, 'setting': w['setting'], 'roles': '', 'memory': '', 'level': 5,
            'locations': list(w['locations']), 'outfits': list(w['outfits']), 'quick_buttons': [],
            'location_key': key or mw.PLACE_WORLDS[wid][1], '_user_key': ('t26', wid), 'dark': w['dark'],
            'historical': w['historical'], 'uid': uid, 'worn_outfit': worn}


def _utc(*a):
    return datetime(*a, tzinfo=timezone.utc)


# ── the seven worlds ──────────────────────────────────────────────────────

def test_worlds_are_in_the_catalog_with_a_new_badge():
    assert xw.NEW_IDS == IDS and len(xw.WORLDS) == 15   # V3.116.42: +🦴 ☣️ (admin only), V3.116.44: +💍, V3.116.79: +🎩 🛶
    i = mw.PRESET_ORDER.index('heatwave')
    assert mw.PRESET_ORDER[i + 1:i + 8] == list(IDS) and mw.PRESET_ORDER[-1] == 'custom'
    cat = {c['id']: c for c in mw.catalog('ru')}
    assert all(cat[w]['new'] for w in IDS) and not cat['stalker']['new']
    assert cat['closet']['name'] == 'Шкаф' and cat['no_rules']['emoji'] == '🌑' and cat['island']['emoji'] == '🏝'
    assert mw.world_name('lottery', 'en') == '🎲 The Lot'
    assert mw.WORLDS['pompeii']['historical'] and mw.WORLDS['no_rules']['dark']
    assert not any(mw.WORLDS[w]['historical'] for w in IDS if w != 'pompeii')
    assert 'Сталкер, Зимовка, Пекло +52, Остров, Помпеи, Шкаф, Ночь без правил' in HTML


def test_content_is_as_rich_as_the_other_worlds():
    for wid in IDS:
        w = mw.WORLDS[wid]
        assert len(w['locations']) == len(w['buttons']) == 10 and len(w['outfits']) >= 5, wid
        assert len(w['intros_ru']) == len(w['intros_en']) == 5 and mw.intro_text(wid) in w['intros_ru'], wid
        assert w['roles_ru'].startswith('Ты в этом мире') and 'NEVER' not in w['safety'] and 'Never' in w['safety']
        assert len(ww.HAIRSTYLES[wid]) == 6 and len(ww.WARDROBE[wid]) == 10 and len(ww.CHAPTER_WARDROBE[wid]) == 8
        assert [len(t) for t in ww.OUTFIT_TIERS[wid]] == [4, 4, 4]
        assert all(300 <= r[3] <= 500 and r[4].endswith('no bag') for r in ww.WARDROBE[wid]), wid
        assert all(2 <= c[0] <= 6 and 400 <= c[4] <= 500 for c in ww.CHAPTER_WARDROBE[wid]), wid
        names = [r[1] for r in ww.WARDROBE[wid]] + [c[2] for c in ww.CHAPTER_WARDROBE[wid]]
        assert len(names) == len(set(names)), wid
        assert [c[0] for c in mw.CHAPTERS[wid]] == [0, 15, 35, 60, 90, 125]
        assert all('«' not in c[1] for c in mw.CHAPTERS[wid])
        rows = ww.wardrobe_items(_w(wid, 20), 'ru')
        assert len(rows) == 18 and len({r['id'] for r in rows}) == 18, wid


def test_adult_rules_in_the_text():
    text = ' '.join(mw.WORLDS[w]['plot'] + mw.WORLDS[w]['safety'] for w in IDS).lower()
    for bad in ('student', 'school', 'teen', 'daughter', 'sister'):
        assert not re.search(r'\b' + bad, text), bad
    assert 'nobody in this story is a slave or owned' in text and text.count('slave') == 1   # only as a ban
    assert 'gore' in text and 'consent' in text and 'never describe the eruption' in mw.WORLDS['pompeii']['safety'].lower()
    for wid in IDS:
        for o in sum(ww.OUTFIT_TIERS[wid], []):
            assert not re.search(r'\b(bra|lingerie|panties|thong|naked|nude|topless)\b', o, re.I), (wid, o)
        for r in list(ww.WARDROBE[wid]) + [c[1:] for c in ww.CHAPTER_WARDROBE[wid]]:
            assert not re.search(r'\b(naked|nude|topless|nothing else|nothing under)\b', r[4], re.I), r


def test_plot_safety_and_rules_reach_both_prompts():
    for wid in IDS:
        w = _w(wid, 2, uid='77')
        pb, tb = mw.prompt_block(w), mw.top_block(w)
        assert mw.WORLDS[wid]['plot'][:60] in pb and mw.WORLDS[wid]['safety'] in pb and mw.WORLDS[wid]['safety'] in tb
        assert mw.WORLDS[wid]['roles_ru'] in tb and xw.HOT_START[wid] in pb
        assert 'CURRENT PLACE' in pb and wp.STORY[mw.PLACE_WORLDS[wid][1]] in pb
        ml = mw.mech_line(w)
        assert ml and ml[:50] in pb and ml[:50] in tb, wid
        everyday = wid in EVERYDAY
        assert (mw.EVERYDAY_RULE_EN in pb) == everyday and (mw.WORLD_RULE_EN in pb) == (not everyday)
        assert (mw.EVERYDAY_TOP_RU in tb) == everyday and ('бытовуху' in tb) == (not everyday)
        assert mw.NO_MODERN_LIFE_RULE not in pb   # the island is wild, but the world outside still exists
        assert ('отвечай внутри этого мира и его правила' in mw.reminder(w)) == everyday
        rule = npc_partner._world_rule(w)
        assert ('not in a modern flat' in rule) == (not everyday), wid


def test_mechanics_lot_night_husband_costume_island_rome():
    # 🎲 the lot: the same all day for one user, decided by the Moscow date
    day = [x2.lottery_boss('42', _utc(2026, 12, 17, h)) for h in (0, 8, 15, 20)]   # 03:00…23:00 MSK
    assert len(set(day)) == 1 and day[0] in ('she', 'he')
    users = {x2.lottery_boss(str(u), _utc(2026, 12, 17, 12)) for u in range(40)}
    assert users == {'she', 'he'}
    line = x2.mech_line('lottery', '42', 0, '', _utc(2026, 12, 17, 12))
    assert "TODAY'S LOT (17.12" in line and ('HER the boss' in line) == (day[0] == 'she') and '«стоп»' in line
    # 🌑 the Night: Sunday 22:00 → Monday 02:00 Moscow time
    assert x2.night_state(_utc(2026, 12, 20, 19, 30)) == (True, x2.timedelta(hours=3, minutes=30))   # Sun 22:30 MSK
    assert x2.night_state(_utc(2026, 12, 20, 22, 59))[0]                                           # Mon 01:59 MSK
    assert not x2.night_state(_utc(2026, 12, 20, 23, 0))[0]                                        # Mon 02:00 MSK
    on, left = x2.night_state(_utc(2026, 12, 17, 12))                                              # Thu 15:00 MSK
    assert not on and left == x2.timedelta(days=3, hours=7)
    assert 'THE NIGHT IS ON RIGHT NOW' in x2.mech_line('no_rules', now=_utc(2026, 12, 20, 19, 30))
    assert 'AN ORDINARY DAY' in x2.mech_line('no_rules', now=_utc(2026, 12, 17, 12)) and 'in 3 d 7 h' in \
        x2.mech_line('no_rules', now=_utc(2026, 12, 17, 12))
    # 📱 her husband by the real Moscow hour
    assert 'asleep' in x2.mech_line('wrong_number', now=_utc(2026, 12, 17, 22))   # 01:00 MSK
    assert 'at work' in x2.mech_line('wrong_number', now=_utc(2026, 12, 17, 9))   # 12:00 MSK
    assert 'next room' in x2.mech_line('wrong_number', now=_utc(2026, 12, 17, 17))   # 20:00 MSK
    # 🚪 a costume place puts the costume on; the flat shows the wardrobe
    assert 'медсестра' in x2.mech_line('closet', location_key='cl_clinic') and \
        'THE WARDROBE' in x2.mech_line('closet', location_key='cl_flat')
    assert x2.place_outfit('closet', 'cl_police') == x2.COSTUMES['cl_police'][1] and x2.place_outfit('closet', 'cl_flat') == ''
    assert x2.place_outfit('lottery', 'cl_police') == ''
    # 🏝 the clothes wear out chapter by chapter; 🏛 act II moves to Rome
    isl = [x2.mech_line('island', chapter_idx=i) for i in range(6)]
    assert len(set(isl)) == 6 and all(c in isl[i] for i, c in enumerate(x2.ISLAND_CLOTHES))
    assert 'ACT I' in x2.mech_line('pompeii', chapter_idx=3) and 'ROME' in x2.mech_line('pompeii', chapter_idx=4)
    assert 'держит лицо' in x2.mech_line('invisible') and x2.mech_line('stalker') == ''


def test_places_scenes_and_photo_tags():
    for wid in IDS:
        places = wp.PLACES[wid]
        assert len(places) == 8 and wp.DEFAULT[wid] == next(iter(places)) == mw.PLACE_WORLDS[wid][1]
        assert all(k.startswith(PFX[wid] + '_') for k in places)
        btns = mw.location_buttons(_w(wid), 'ru')
        assert [b['key'] for b in btns] == list(places) and btns[0]['active']
        sc = ww.scene_items(_w(wid), 'ru')
        assert len(sc) == 12 and sum(1 for s in sc if s['private']) == 6, wid
        assert all(s['id'].startswith('w_') and len(s['id']) <= 30 for s in sc)
        assert all(('(18+)' in s['name']) == s['private'] for s in sc), wid
        acts = wp.world_actions({'world_id': wid}, 'ru')
        assert acts[0]['text'] == xw.MASSAGE[wid][0] and 'массаж' in acts[0]['text']

        def run(priv, key=''):
            mw.PRIVATE_SCENE.set(priv)
            return mw.photo_tags(_w(wid, 30, key))
        pos, neg = contextvars.copy_context().run(run, False)
        assert any(o in pos for o in ww.OUTFIT_TIERS[wid][1]), wid   # dressed default place -> tier 2
        assert (mw.DARK_NEGATIVE in neg) == mw.WORLDS[wid]['dark']
        out_key = next((k for k, v in places.items() if v[4]), '')
        if out_key:
            assert wp.OUTDOOR_NEGATIVE in contextvars.copy_context().run(run, False, out_key)[1]


def test_closet_costume_and_worn_look_in_the_photo():
    def run(w, priv=False):
        mw.PRIVATE_SCENE.set(priv)
        return mw.photo_tags(w)[0]
    assert x2.COSTUMES['cl_clinic'][1] in contextvars.copy_context().run(run, _w('closet', 30, 'cl_clinic'))
    assert x2.COSTUMES['cl_clinic'][1] not in contextvars.copy_context().run(run, _w('closet', 30, 'cl_clinic'), True)
    worn = _w('lottery', 30, worn='w4')
    assert ww.WARDROBE['lottery'][4][4] in contextvars.copy_context().run(run, worn)
    assert ww.WARDROBE['lottery'][4][4] not in contextvars.copy_context().run(run, worn, True)   # 18+ frame: off
    assert 'SHE IS WEARING' in mw.mech_line(worn) and ww.WARDROBE['lottery'][4][4] in mw.prompt_block(worn)
    assert ww.wear_prompt('island', 'c1') == ww.CHAPTER_WARDROBE['island'][1][5]
    assert ww.wear_prompt('island', 'x9') == '' and ww.wear_prompt('island', 'w99') == ''


def test_body_fx_packs_for_the_seven_worlds():
    for wid in IDS:
        p = B.PACKS[wid]
        sold = [B.ITEMS[i] for i in p['items'] if B.ITEMS[i]['kind'] != 'antidote']
        assert len(sold) >= 4 and all(150 <= it['price'] <= 250 for it in sold), wid
        fx = {k for it in sold for k in it['fx']}
        assert {'bust', 'butt'} <= fx and p['antidote'] == PFX[wid] + '_antidote', wid
    blob = json.dumps([B.ITEMS[i] for w in IDS for i in B.PACKS[w]['items']], ensure_ascii=False).lower()
    assert not re.search(r'\b(bra|lingerie|panties|thong|legging)', blob)
    for wid, lab in (('island', '🌴 Находки'), ('pompeii', '🏺 Снадобья'), ('closet', '🎭 Гримёрка'),
                     ('no_rules', '🍸 Ночные штучки'), ('lottery', '💼 Бонусы')):
        assert f"{wid}: R('{lab}')" in HTML   # V3.116.70: shown through R()


# ── «🌍 Наряды мира» in Магазин → Одежда ────────────────────────────────────

def _user(tg, paid, bonus=0):
    from services.user_service import ensure_user
    ensure_user(tg)
    with SessionLocal() as s:
        u = s.query(User).filter(User.telegram_id == str(tg)).one()
        u.photo_credits, u.bonus_peaches = paid, bonus
        s.commit()


def _bal(tg):
    with SessionLocal() as s:
        u = s.query(User).filter(User.telegram_id == str(tg)).one()
        return int(u.photo_credits or 0), int(u.bonus_peaches or 0)


def test_world_look_is_bought_for_paid_peaches_only():
    tg = 99011726
    _user(tg, 100, 5000)   # plenty of bonus peaches — they never buy a world look
    r = ws.buy(tg, 'p_01', 'stalker', 'w2', 300)
    assert r['status'] == 'no_paid' and r['http'] == 402 and r['show_topup'] and _bal(tg) == (100, 5000)
    assert ws.owned_ids(tg, 'stalker') == set()
    _user(tg, 1000, 5000)
    r = ws.buy(tg, 'p_01', 'stalker', 'w2', 300)
    assert r['status'] == 'bought' and _bal(tg) == (700, 5000)
    assert ws.buy(tg, 'p_01', 'stalker', 'w2', 300)['status'] == 'already_owned' and _bal(tg) == (700, 5000)
    assert ws.owned_ids(tg, 'stalker') == {'w2'} and ws.owned_ids(tg, 'arctic') == set()
    from services import wardrobe180
    assert not any(i.startswith('wx:') for i in wardrobe180.unlocked_ids(tg))   # the 180 wardrobe ignores them
    assert ws.release(tg, 'stalker', 'w2') and ws.owned_ids(tg, 'stalker') == set()
    assert ws.buy(tg, 'p_01', 'stalker', 'c0', 400, free=True)['status'] == 'bought' and _bal(tg) == (700, 5000)
    assert ws.applies('stalker') and ws.applies('island') and ws.applies('medieval')
    assert not ws.applies('custom') and not ws.applies('new_world_colonies') and not ws.applies('default')


def test_owned_and_worn_marks_and_set_worn():
    tg = 99021726
    _user(tg, 2000)
    assert mw.set_world(tg, ['p_02'], 'closet')
    w = mw.get_world(tg, 'p_02')
    assert w['uid'] == str(tg) and w['worn_outfit'] == ''
    rows = ww.wardrobe_items(w)
    assert all(r['paid_only'] and not r['owned'] and not r['worn'] for r in rows)
    assert ws.buy(tg, 'p_02', 'closet', 'w1', 400)['status'] == 'bought'
    assert mw.set_worn(tg, ['p_02'], 'w1')
    w = mw.get_world(tg, 'p_02')
    rows = {r['id']: r for r in ww.wardrobe_items(w)}
    assert rows['w1']['owned'] and rows['w1']['worn'] and not rows['w0']['owned']
    assert w['worn_outfit'] == 'w1' and 'SHE IS WEARING' in mw.mech_line(w)
    assert mw.set_worn(tg, ['p_02'], '') and mw.get_world(tg, 'p_02')['worn_outfit'] == ''


def test_endpoint_and_shop_ui_wiring():
    assert 'world_wear_shop.applies(w)' in MAIN and "action == 'off'" in MAIN
    assert 'spend_peaches, telegram_id, price, paid_only=True' in MAIN   # pay-per-photo worlds: bought peaches too
    assert 'world_wear_shop.release(telegram_id, release[0], release[1])' in MAIN   # no photo — no purchase
    assert "'everyday': w['world_id'] in my_world.EVERYDAY_WORLDS" in MAIN
    assert "key: 'xw'" in HTML and 'Наряды мира' in HTML and "data-xw=" in HTML
    assert "if (inW && !WORLD.everyday) tlist = tlist.filter(t => t.key === 'world');" in HTML
    assert "apiPost('/webapp/api/world/outfit'" in HTML and 'waitForDatePhoto(CHAT.id, L.wd_wait)' in HTML
    assert 'только купленные 🍑' in HTML

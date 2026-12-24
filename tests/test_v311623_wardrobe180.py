"""V3.116.23: one wardrobe of 180 outfits (base / lingerie / shop for PAID peaches / 6 worlds × 20) and
«📸 Фото → Выбрать сцену» (20 scenes, each puts on the right clothes; in a world — only period looks)."""
import random
import re
import sys
from collections import Counter

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from data import scene_outfits as SO
from data import wardrobe_catalog as WC
from models.app_models import User, UserOutfitPersonal, UserUnlockedOutfit, WardrobeState
from models.waifu_models import Base
from services import db
import main  # noqa: E402  (imported before the fixture patches SessionLocal)

TG = 7311623
CID = 'anna_01'
INTERIOR = re.compile(r'(?i)\b(?:wall|walls|ceiling|room|bedroom|interior|sofa|bed|kitchen)\b')


@pytest.fixture
def env(monkeypatch):
    engine = create_engine('sqlite://', poolclass=StaticPool, connect_args={'check_same_thread': False})
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, expire_on_commit=False)
    original = db.SessionLocal
    from services import wardrobe180, wardrobe_service, my_world  # noqa: F401  (patched below)
    for name, module in list(sys.modules.items()):
        if name.startswith('services.') and getattr(module, 'SessionLocal', None) is original:
            monkeypatch.setattr(module, 'SessionLocal', sessions)
    # an earlier test may leave these modules on another session factory — point them here explicitly
    for module in (wardrobe180, wardrobe_service, my_world):
        monkeypatch.setattr(module, 'SessionLocal', sessions)
    monkeypatch.setattr(db, 'SessionLocal', sessions)
    monkeypatch.setattr(db, 'engine', engine)
    # V3.116.30: scene looks follow the closeness level; level 3 is the card look these tests were written for
    monkeypatch.setattr(wardrobe180, 'closeness_level', lambda *a, **k: 3)
    with sessions() as s:
        s.add(User(telegram_id=str(TG), photo_credits=0, bonus_peaches=5000))
        s.commit()
    return sessions


def _wallet(sessions):
    with sessions() as s:
        u = s.scalar(select(User).where(User.telegram_id == str(TG)))
        return int(u.photo_credits or 0), int(u.bonus_peaches or 0)


def _set_paid(sessions, n):
    with sessions() as s:
        u = s.scalar(select(User).where(User.telegram_id == str(TG)))
        u.photo_credits = n
        s.commit()


# ── catalog ───────────────────────────────────────────────────────────────

def test_catalog_has_180_unique_items_20_per_group():
    # V3.116.33: +25 per base / lingerie / shop group (data.wardrobe_more)
    # V3.116.75: +4 national costumes for each of the 18 nations (category 'nat', tests in test_v311675_nations)
    assert len(WC.WARDROBE_CATALOG) == 327
    groups = Counter(i['id'].rsplit('_', 1)[0] for i in WC.WARDROBE_CATALOG.values() if i['category'] != 'nat')
    assert groups == {**{g: 45 for g in ('base', 'lingerie', 'shop')},
                      **{g: 20 for g in ('med', 'nw', 'cyber', 'sci', 'vamp', 'asia')}}
    for it in WC.WARDROBE_CATALOG.values():
        assert set(it) >= {'id', 'category', 'world_id', 'button_label', 'price_peaches', 'paid_only',
                           'modest_sensual', 'prompt_en'}
        assert it['button_label'] and it['prompt_en'] and len(it['button_label']) <= 32
        assert not INTERIOR.search(it['prompt_en']), it['id']
    worlds = Counter(i['world_id'] for i in WC.WARDROBE_CATALOG.values() if i['category'] == 'world')
    assert worlds == {w: 20 for w in ('medieval', 'new_world_colonies', 'cyberpunk', 'scifi_space',
                                      'vampire_gothic', 'oriental_asia')}


def test_shop_is_paid_only_150_500_and_worlds_modest():
    # V3.116.25: all 180 are sold for paid peaches, 150–500
    for it in WC.WARDROBE_CATALOG.values():
        assert it['paid_only'] is True and 150 <= it['price_peaches'] <= 500
        assert it['modest_sensual'] is (it['category'] == 'world')
        if it['category'] == 'world':
            assert not re.search(r'(?i)\b(nude|naked|topless|nipples?)\b', it['prompt_en']), it['id']


# ── money: paid peaches only, one charge ─────────────────────────────────

def test_buy_with_bonus_only_is_402_and_touches_nothing(env):
    from services import wardrobe180 as W
    res = W.buy(TG, CID, 'shop_01')
    assert res['http'] == 402 and res['status'] == 'no_paid' and res['show_topup'] is True
    assert res['message'] == 'Этот образ продаётся только за платные персики 💎🍑. Сейчас доступно: 0'
    assert _wallet(env) == (0, 5000)
    assert W.unlocked_ids(TG) == set()


def test_buy_takes_paid_only_once_and_double_tap_is_already_owned(env):
    from services import wardrobe180 as W
    price = WC.WARDROBE_CATALOG['shop_05']['price_peaches']
    _set_paid(env, 1000)
    res = W.buy(TG, CID, 'shop_05')
    assert res['status'] == 'bought' and res['paid_peaches_balance'] == 1000 - price
    assert _wallet(env) == (1000 - price, 5000)          # bonus untouched
    again = W.buy(TG, CID, 'shop_05')
    assert again['status'] == 'already_owned' and again['http'] == 200
    assert _wallet(env) == (1000 - price, 5000)          # no double charge
    with env() as s:
        # V3.116.75: the default purchase is «Ей» — hers only
        row = s.get(UserOutfitPersonal, (TG, 'shop_05', CID))
        assert row.paid_amount == price and s.get(UserUnlockedOutfit, (TG, 'shop_05')) is None


def test_buy_short_by_one_paid_peach_fails(env):
    from services import wardrobe180 as W
    price = WC.WARDROBE_CATALOG['shop_20']['price_peaches']
    _set_paid(env, price - 1)
    res = W.buy(TG, CID, 'shop_20')
    assert res['status'] == 'no_paid' and str(price - 1) in res['message']
    assert _wallet(env) == (price - 1, 5000)


def test_free_and_unknown_items_are_not_for_sale(env):
    from services import wardrobe180 as W
    assert W.buy(TG, CID, 'base_01')['status'] == 'no_paid'          # V3.116.25: base looks are sold too
    assert W.buy(TG, CID, 'nope')['status'] == 'unknown'


def _own(sessions, *ids):
    with sessions() as s:
        for oid in ids:
            s.add(UserUnlockedOutfit(telegram_id=TG, outfit_id=oid, source='test'))
        s.commit()


# ── equip ────────────────────────────────────────────────────────────────

def test_equip_rules(env):
    from services import wardrobe180 as W
    assert W.equip(TG, CID, 'base_03', adult_ok=False) == 'locked'                     # V3.116.25: buy first
    _own(env, 'base_03', 'lingerie_02', 'med_04')
    assert W.equip(TG, CID, 'base_03', adult_ok=False) == 'ok'
    assert W.state(TG, CID)['current'] == 'base_03' and W.state(TG, CID)['current_today']
    assert W.equip(TG, CID, 'lingerie_02', adult_ok=False) == 'adult'
    assert W.equip(TG, CID, 'lingerie_02', adult_ok=True) == 'ok'
    assert W.equip(TG, CID, 'shop_01', adult_ok=True) == 'locked'
    assert W.equip(TG, CID, 'med_05', adult_ok=True, world={'world_id': 'medieval'}) == 'locked'  # no auto-grant
    assert W.equip(TG, CID, 'med_04', adult_ok=True) == 'ok'                          # bought = wearable anywhere
    assert W.equip(TG, CID, 'nw_12', adult_ok=True,
                   world={'world_id': 'new_world_colonies', 'msg_count': 0}) == 'locked'  # story world
    assert W.equip(TG, CID, '', adult_ok=True) == 'ok' and W.state(TG, CID)['current'] == ''


def test_equip_clears_old_gift_worn_item(env):
    from services import wardrobe180 as W
    with env() as s:
        s.add(WardrobeState(telegram_id=TG, character_id=CID, worn_item='x', worn_day='2026-12-17'))
        s.commit()
    _own(env, 'base_01')
    W.equip(TG, CID, 'base_01', adult_ok=False)
    with env() as s:
        st = s.get(WardrobeState, (TG, CID))
        assert st.worn_item is None and st.current_outfit_id == 'base_01'


def test_mode_switch(env):
    from services import wardrobe180 as W
    assert W.state(TG, CID)['mode'] == 'scene_auto'
    assert W.set_mode(TG, CID, 'keep_current') and W.state(TG, CID)['mode'] == 'keep_current'
    assert not W.set_mode(TG, CID, 'weird')


# ── New World story unlocks ───────────────────────────────────────────────

def test_new_world_unlocks_are_persisted(env):
    from services import wardrobe180 as W
    world = {'world_id': 'new_world_colonies', 'location_key': 'havana_tavern', 'msg_count': 0}
    assert set(W.sync_world_unlocks(TG, CID, world)) == {'nw_01', 'nw_02'}
    assert W.sync_world_unlocks(TG, CID, world) == []                                 # idempotent
    assert set(W.unlock_place(TG, CID, 'tortuga_port')) == {'nw_05', 'nw_14'}
    from services import new_world as nw
    late = dict(world, msg_count=nw.CHAPTERS[WC.NEW_WORLD_FINAL_CHAPTER - 1][0])
    assert 'nw_20' in W.sync_world_unlocks(TG, CID, late)
    with env() as s:
        rows = {r.outfit_id: r.source for r in s.scalars(select(UserUnlockedOutfit))}
    assert rows == {'nw_01': 'chapter', 'nw_02': 'chapter', 'nw_05': 'location', 'nw_14': 'location',
                    'nw_20': 'chapter'}


def test_set_location_hook_opens_the_shore(env, monkeypatch):
    from services import my_world as mw
    assert mw.set_world(TG, [CID], 'new_world_colonies') is not False
    mw.set_location(TG, [CID], 'curacao_harbor')
    from services import wardrobe180 as W
    assert {'nw_07', 'nw_09'} <= W.unlocked_ids(TG)


# ── scenes ────────────────────────────────────────────────────────────────

def test_twenty_scenes_with_all_fields_and_map_ids_exist():
    assert len(SO.SCENE_PHOTO_OUTFITS) == 46   # V3.116.33: +26 scenes (data.scene_outfits_more)
    for sid, sc in SO.SCENE_PHOTO_OUTFITS.items():
        assert sc['scene_id'] == sid and sc['archetype'] in SO.ARCHETYPES
        for k in ('button_label', 'outfit_name_ru', 'outfit_prompt_en', 'outfit_prompt_spicy_en', 'scene_bg_en'):
            assert sc[k], (sid, k)
        assert isinstance(sc['is_outdoor'], bool) and isinstance(sc['is_wet_scene'], bool)
    assert set(SO.WORLD_SCENE_OUTFIT_MAP) == set(WC.WORLD_IDS)
    for wid, row in SO.WORLD_SCENE_OUTFIT_MAP.items():
        assert set(row) == set(SO.ARCHETYPES)
        for oid in row.values():
            assert WC.WARDROBE_CATALOG[oid]['world_id'] == wid
    for oid in SO.WORLD_SPICY_OVERRIDE.values():
        assert oid in WC.WARDROBE_CATALOG


def test_resolve_priority():
    r = SO.resolve_scene_outfit
    # force nude beats everything, wet suffix on water scenes
    assert 'nude' in r('shower_steam', 'uncensored_18', 'keep_current', 'base_01', None, set(), True)[0]
    # keep current (free) + wet
    out, label, _ = r('pool_day', 'romance', 'keep_current', 'base_01', None, {'base_01'})
    assert out.startswith(WC.WARDROBE_CATALOG['base_01']['prompt_en']) and out != WC.WARDROBE_CATALOG['base_01']['prompt_en']
    # an unbought shop item falls back to the scene outfit
    out, _, _ = r('gym_workout', 'romance', 'keep_current', 'shop_02', None, set())
    assert out == SO.SCENE_PHOTO_OUTFITS['gym_workout']['outfit_prompt_en']
    out, _, _ = r('restaurant_date', 'romance', 'keep_current', 'shop_02', None, {'shop_02'})
    assert out == WC.WARDROBE_CATALOG['shop_02']['prompt_en']
    # romance vs uncensored in the ordinary chat
    assert r('hotel_night', 'romance', 'scene_auto')[0] == SO.SCENE_PHOTO_OUTFITS['hotel_night']['outfit_prompt_en']
    assert r('hotel_night', 'uncensored_18', 'scene_auto')[0] == SO.SCENE_PHOTO_OUTFITS['hotel_night']['outfit_prompt_spicy_en']
    # in a world only that world's looks
    for wid in WC.WORLD_IDS:
        for sid in SO.SCENE_PHOTO_OUTFITS:
            out, _, _ = r(sid, 'romance', 'scene_auto', None, wid, set())
            assert any(out.startswith(WC.WARDROBE_CATALOG[o]['prompt_en'])
                       for o in WC.WARDROBE_CATALOG if WC.WARDROBE_CATALOG[o]['world_id'] == wid), (wid, sid)


def test_compose_world_is_modest_historical_and_hides_modern_scenes(env):
    from services import wardrobe180 as W
    world = {'world_id': 'medieval', 'location_key': ''}
    spec = W.compose(TG, CID, 'shower_steam', world=world, rng=random.Random(1))
    assert spec['world'] == 'medieval' and spec['modest'] and not spec['nude']
    assert spec['location'] == ''                                   # the world's own place is the background
    assert 'nude' in spec['negative'] and 'smartphone' in spec['negative'] and 'two people' in spec['negative']
    assert spec['scene'] == 'selfie'
    head = W.prompt_head(spec)
    assert 'no nudity' in head and 'Period-correct' in head and not re.search(r'(?i)\bnude\b', head)
    for sid in SO.MODERN_ONLY_SCENES:
        assert W.compose(TG, CID, sid, world=world) == {'error': 'bad_scene'}
    assert W.compose(TG, CID, 'home_sofa', world={'world_id': 'pirates'}) == {'error': 'world_unsupported'}
    view = W.scenes_view(TG, CID, world)
    assert view['supported'] and len(view['scenes']) == len(SO.SCENE_PHOTO_OUTFITS) - len(SO.MODERN_ONLY_SCENES)
    assert not W.scenes_view(TG, CID, {'world_id': 'zombie'})['supported']


def test_compose_gates_and_nude_only_for_adults_in_explicit_mode(env):
    from services import wardrobe180 as W
    assert W.compose(TG, CID, 'beach_sunset')['scene'] == 'beach'
    assert W.compose(TG, CID, 'private_bedroom')['scene'] == 'lingerie'
    s = W.compose(TG, CID, 'shower_steam', force_nude=True)                       # not adult -> no nude
    assert not s['nude'] and s['scene'] == 'spa'
    s = W.compose(TG, CID, 'shower_steam', force_nude=True, uncensored=True, adult_ok=False)
    assert not s['nude']
    s = W.compose(TG, CID, 'shower_steam', uncensored=True, adult_ok=True)
    assert s['nude'] and s['scene'] == 'personal' and 'nude' not in s['negative']
    s = W.compose(TG, CID, 'foam_bath', world={'world_id': 'japan'}, uncensored=True, adult_ok=True)
    assert s['nude'] and s['scene'] == 'personal'                                   # 18+ water in a world


def test_compose_outdoor_seed_and_keep_current(env):
    from services import wardrobe180 as W
    a = W.compose(TG, CID, 'beach_sunset')
    b = W.compose(TG, CID, 'beach_sunset')
    assert a['outdoor'] and a['seed'] != b['seed'] and 1 <= a['seed'] <= 2_147_483_647
    assert not W.compose(TG, CID, 'home_sofa')['outdoor']
    _own(env, 'base_07', 'lingerie_05')
    W.equip(TG, CID, 'base_07', adult_ok=False)
    s = W.compose(TG, CID, 'restaurant_date', outfit_mode='keep_current')
    assert s['outfit'] == WC.WARDROBE_CATALOG['base_07']['prompt_en'] and s['mode'] == 'keep_current'
    W.equip(TG, CID, 'lingerie_05', adult_ok=True)
    assert W.compose(TG, CID, 'home_sofa', outfit_mode='keep_current', adult_ok=True)['scene'] == 'lingerie'
    # lingerie never leaks to a non-adult account
    s = W.compose(TG, CID, 'home_sofa', outfit_mode='keep_current', adult_ok=False)
    assert s['outfit'] == SO.SCENE_PHOTO_OUTFITS['home_sofa']['outfit_prompt_en']


def test_seedream_strips_indoor_words_for_outdoor_scene(env):
    from services import wardrobe180 as W, photo_builder as pb, seedream_prompt as sp
    spec = W.compose(TG, CID, 'park_walk', rng=random.Random(3))
    assert spec['outdoor']
    head = pb.prompt_head(spec)
    assert head.startswith('PHOTO SCENE (') and 'LOCATION: ' + spec['location'] in head
    assert 'Outdoors' in head and 'she wears exactly ' + spec['outfit'] in head
    src = open('services/seedream_prompt.py', encoding='utf-8').read()
    assert "'PHOTO SCENE (' not in t" in src and "_mw2.strip_indoor(t)" in src and "_spec['negative']" in src


def test_chat_line_and_ordinary_photo_follow_todays_outfit(env):
    from services import wardrobe180 as W, wardrobe_service as ws
    assert ws.chat_line(TG, CID) == ''
    _own(env, 'base_02', 'lingerie_03')
    W.equip(TG, CID, 'base_02', adult_ok=False)
    line = ws.chat_line(TG, CID)
    assert line.startswith('СЕЙЧАС НА ТЕБЕ: ' + WC.label_ru('base_02'))
    assert ws.photo_overrides(TG, CID, 'cafe', 'day_casual')['clothing'] == WC.WARDROBE_CATALOG['base_02']['prompt_en']
    assert 'clothing' not in ws.photo_overrides(TG, CID, 'personal', 'personal')
    W.equip(TG, CID, 'lingerie_03', adult_ok=True)
    assert ws.photo_overrides(TG, CID, 'personal', 'personal')['underwear'] == WC.WARDROBE_CATALOG['lingerie_03']['prompt_en']
    assert 'clothing' not in ws.photo_overrides(TG, CID, 'cafe', 'day_casual')


def test_wardrobe_view_tabs(env):
    from services import wardrobe180 as W
    v = W.wardrobe_view(TG, CID, None, paid=300, bonus=900)
    assert [t['key'] for t in v['tabs']] == ['base', 'lingerie', 'shop', 'world', 'nat']
    assert [t['title'] for t in v['tabs']] == ['Одежда', 'Бельё', 'Магазин 💎', 'Наряды мира', 'Национальное']
    shop = v['tabs'][2]['items']
    assert len(shop) == 45 and all(i['note'].startswith('💎 ') and not i['unlocked'] for i in shop)
    assert v['tabs'][3]['items'] == [] and v['tabs'][3]['hint']
    nw = W.wardrobe_view(TG, CID, {'world_id': 'new_world_colonies', 'location_key': 'havana_tavern',
                                    'msg_count': 0})
    items = {i['id']: i for i in nw['tabs'][3]['items']}
    assert len(items) == 20 and items['nw_01']['unlocked'] and not items['nw_05']['unlocked']
    assert items['nw_05']['note'].startswith('💎 ') and 'откроется' in items['nw_05']['note']


def test_routes_and_scene_pick_are_wired():
    src = open('main.py', encoding='utf-8').read()
    for route in ("'/webapp/api/wardrobe2'", "'/webapp/api/wardrobe2/buy'", "'/webapp/api/wardrobe2/equip'",
                  "'/webapp/api/wardrobe2/mode'", "'/webapp/api/photo/scenes'"):
        assert route in src
    assert "body.get('scene_pick')" in src and 'scene photo pick user=' in src
    assert "_scp_pick.start(builder.get('seed'))" in src


def test_buy_endpoint_answers_402_with_the_paid_text(env, monkeypatch):
    import asyncio
    import json as _json

    class _Req:
        query = {'init_data': 'x'}

        def __init__(self, body):
            self._b = body

        async def json(self):
            return self._b

    monkeypatch.setattr(main, '_wardrobe_auth', lambda request: {'id': TG})
    monkeypatch.setattr(main, 'track_event', lambda *a, **k: None)
    r = asyncio.run(main._webapp_api_wardrobe2_buy(_Req({'character_id': CID, 'outfit_id': 'shop_03'})))
    body = _json.loads(r.body)
    assert r.status == 402 and body['show_topup'] is True and body['message'].startswith('Этот образ продаётся только')
    _set_paid(env, 2000)
    r = asyncio.run(main._webapp_api_wardrobe2_buy(_Req({'character_id': CID, 'outfit_id': 'shop_03'})))
    assert r.status == 200 and _json.loads(r.body)['status'] == 'bought'
    r = asyncio.run(main._webapp_api_wardrobe2_buy(_Req({'character_id': CID, 'outfit_id': 'shop_03'})))
    assert _json.loads(r.body)['status'] == 'already_owned'
    assert _wallet(env) == (2000 - WC.WARDROBE_CATALOG['shop_03']['price_peaches'], 5000)
    monkeypatch.setattr(main, 'is_adult_confirmed', lambda tid: False)
    r = asyncio.run(main._webapp_api_wardrobe2_equip(_Req({'character_id': CID, 'outfit_id': 'lingerie_01'})))
    assert r.status == 403 and _json.loads(r.body)['error'] == 'adult'
    r = asyncio.run(main._webapp_api_wardrobe2_equip(_Req({'character_id': CID, 'outfit_id': 'shop_03'})))
    assert r.status == 200 and _json.loads(r.body)['current_outfit_id'] == 'shop_03'


def test_mini_app_wardrobe_tabs_and_scene_sheet():
    html = open('webapp/index.html', encoding='utf-8').read()
    for s in ("'/webapp/api/wardrobe2'", "'/webapp/api/wardrobe2/' + path", "/webapp/api/photo/scenes",
              "/webapp/api/wardrobe2/mode", 'scene_pick: opts.scene_pick || null', 'data-wd2tab="shop"',
              "'✨ Одежда под сцену'", "'👗 Мой текущий наряд'", "'🧩 Собрать своё фото'", "'Образ: '",
              "'В наряде: '", "' 💧'", "toast(j.message || needPeaches(it.price))", "'Магазин 💎'",
              "'💝 Подарки'"):
        assert s in html, s
    assert '.wd2-grid { display: grid; grid-template-columns: 1fr 1fr;' in html
    assert '.ps-grid { display: grid; grid-template-columns: 1fr 1fr;' in html

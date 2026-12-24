"""V3.116.25: «🛍 Магазин» (Одежда · Фигура · Подарки · 🍑), «🎒» in the header, the body-effects engine
(ordinary underwear / fitness / salon / clinic and 13 worlds' traders with «🔦 Вылазка»), the photo «BODY CHANGE»
line with no visible underwear, the 💇 hair step, all 180 wardrobe looks paid 150–500 and the «Пульт мира»."""
import asyncio
import contextvars
import json
import random
import re
import sys
from datetime import timedelta

import pytest
from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from data import wardrobe_catalog as WC
from models.app_models import BodyEffect, User, UserBodyItem, UserUnlockedOutfit, WardrobeState
from models.waifu_models import Base
from services import db
import main  # noqa: E402

TG = 7311625
CID = 'zhanna_01'
STALKER = {'world_id': 'stalker', 'msg_count': 0}
ROOT_HTML = open('webapp/index.html', encoding='utf-8').read()
MAIN_SRC = open('main.py', encoding='utf-8').read()


@pytest.fixture
def env(monkeypatch):
    engine = create_engine('sqlite://', poolclass=StaticPool, connect_args={'check_same_thread': False})
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, expire_on_commit=False)
    original = db.SessionLocal
    from services import body_fx, wardrobe180, wardrobe_service, my_world  # noqa: F401
    for name, module in list(sys.modules.items()):
        if name.startswith('services.') and getattr(module, 'SessionLocal', None) is original:
            monkeypatch.setattr(module, 'SessionLocal', sessions)
    for module in (body_fx, wardrobe180, wardrobe_service, my_world):
        monkeypatch.setattr(module, 'SessionLocal', sessions)
    monkeypatch.setattr(db, 'SessionLocal', sessions)
    monkeypatch.setattr(db, 'engine', engine)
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
        s.scalar(select(User).where(User.telegram_id == str(TG))).photo_credits = n
        s.commit()


# ── catalogue ─────────────────────────────────────────────────────────────

def test_every_world_has_a_bag_trader_raid_four_items_and_an_antidote():
    from services import body_fx as B, my_world as mw
    worlds = [w for w in mw.PRESET_ORDER if w != 'default']
    assert set(B.PACKS) == set(worlds)
    for wid, pk in B.PACKS.items():
        assert pk['bag'] and pk['trader'] and pk['where'] and pk['raid'], wid
        items = [B.ITEMS[i] for i in pk['items']]
        assert sum(1 for i in items if i['kind'] == 'antidote') == 1, wid
        sold = [i for i in items if i['kind'] != 'antidote']
        assert len(sold) >= 4 and all(150 <= i['price'] <= 300 for i in sold), wid
        assert {p for i in sold for p in i['fx']} >= {'bust', 'butt'}, wid
        assert all(i['world'] == wid for i in items)
    ordinary = {i['id']: i for i in B.ORDINARY}
    assert set(ordinary) == {'push_bra', 'corset', 'push_shorts', 'fitness', 'salon', 'clinic_lips', 'clinic_bust', 'clinic_butt'}
    assert 'legging' not in json.dumps(B.ITEMS, ensure_ascii=False).lower()       # шортики, not leggings
    assert B.CAP == 4 and B.MAX_TEMP == 2   # V3.116.35: clinic +3, worn +1 on top


def test_world_bag_names():
    from services import body_fx as B
    assert B.pack(STALKER)['bag'] == '🎒 Рюкзак' and B.pack({'world_id': 'medieval'})['bag'] == '👝 Сумка'
    assert B.pack({'world_id': 'cyberpunk'})['bag'] == '💾 Имплант-кейс'
    assert B.pack(None)['bag'] == '🎒 Инвентарь' and B.pack({'world_id': 'default'})['bag'] == '🎒 Инвентарь'
    assert 'Сотка' in B.pack(STALKER)['where']


# ── money: paid peaches only ──────────────────────────────────────────────

def test_buy_takes_paid_only_and_leaves_bonus(env):
    from services import body_fx as B
    res = B.buy(TG, 'push_bra')
    assert res['http'] == 402 and res['status'] == 'no_paid' and res['show_topup']
    assert _wallet(env) == (0, 5000) and B.owned(TG) == {}
    _set_paid(env, 1000)
    assert B.buy(TG, 'push_bra')['status'] == 'bought'
    assert _wallet(env) == (750, 5000)
    assert B.buy(TG, 'push_bra')['status'] == 'already_owned'                 # one-time item
    assert _wallet(env) == (750, 5000)
    with env() as s:
        row = s.get(UserBodyItem, (TG, 'push_bra'))
        assert row.qty == 1 and row.paid_total == 250


def test_world_items_stack_and_are_sold_only_in_their_world(env):
    from services import body_fx as B
    _set_paid(env, 1000)
    assert B.buy(TG, 'st_peach')['status'] == 'not_here'                       # ordinary world
    assert B.buy(TG, 'push_bra', STALKER)['status'] == 'not_here'
    assert B.buy(TG, 'st_peach', STALKER)['status'] == 'bought'
    assert B.buy(TG, 'st_peach', STALKER)['status'] == 'bought'
    assert B.owned(TG)['st_peach'] == 2 and _wallet(env) == (600, 5000)
    assert B.buy(TG, 'st_antidote', STALKER)['status'] == 'unknown'           # antidote is never sold
    assert B.count(TG) == 2


def test_phoenix_waits_for_chapter_three(env, monkeypatch):
    from services import body_fx as B
    _set_paid(env, 1000)
    z = {'world_id': 'zombie', 'msg_count': 0}
    assert B.buy(TG, 'zb_phoenix', z)['status'] == 'locked'
    monkeypatch.setattr(B, '_chapter', lambda w: 3)
    assert B.buy(TG, 'zb_phoenix', z)['status'] == 'bought'


# ── using ─────────────────────────────────────────────────────────────────

def test_worn_underwear_toggles_and_only_in_the_ordinary_world(env):
    from services import body_fx as B
    assert B.use(TG, CID, 'push_bra')['status'] == 'none'
    B.give(TG, 'push_bra')
    assert B.use(TG, CID, 'push_bra', STALKER)['status'] == 'not_here'
    on = B.use(TG, CID, 'push_bra')
    assert on['status'] == 'on' and on['say']
    assert B.current(TG, CID)['steps'] == {'bust': 1} and B.current(TG, CID)['worn_parts'] == {'bust'}
    assert B.current(TG, CID, STALKER)['steps'] == {}                         # underwear stays at home
    assert B.use(TG, CID, 'push_bra')['status'] == 'off'
    assert B.current(TG, CID)['steps'] == {}
    assert B.owned(TG)['push_bra'] == 1                                       # wearing never consumes it


def test_temp_items_24h_max_two_cap_two_and_antidote(env, monkeypatch):
    from services import body_fx as B
    for iid in ('st_peach', 'st_liquor', 'st_hourglass'):
        B.give(TG, iid)
    assert B.use(TG, CID, 'st_peach')['status'] == 'not_here'                 # needs its world
    assert B.use(TG, CID, 'st_peach', STALKER)['status'] == 'given'
    assert B.use(TG, CID, 'st_peach', STALKER)['status'] == 'active'
    assert B.use(TG, CID, 'st_liquor', STALKER)['status'] == 'given'
    assert B.use(TG, CID, 'st_hourglass', STALKER)['status'] == 'too_many'
    steps = B.current(TG, CID, STALKER)['steps']
    assert steps and all(v <= B.CAP for v in steps.values())
    assert B.current(TG, CID)['steps'] == {}                                  # not outside the Zone
    cleared = B.use(TG, CID, 'st_antidote', STALKER)
    assert cleared['status'] == 'cleared' and cleared['cleared'] == 2
    assert B.current(TG, CID, STALKER)['steps'] == {}
    assert B.use(TG, CID, 'st_hourglass', STALKER)['status'] == 'given'
    later = B._now() + timedelta(hours=B.TEMP_HOURS + 1)
    monkeypatch.setattr(B, '_now', lambda: later)
    assert B.current(TG, CID, STALKER)['steps'] == {}                         # 24h are over


def test_cap_two_per_part_whatever_is_stacked(env):
    from services import body_fx as B
    effs = [BodyEffect(telegram_id=TG, character_id=CID, item_id=i, world_id='', kind=k, started_at=B._now())
            for i, k in (('push_shorts', 'worn'), ('clinic_butt', 'perm'))]
    effs.append(BodyEffect(telegram_id=TG, character_id=CID, item_id='fitness', world_id='', kind='course',
                           started_at=B._now() - timedelta(days=10)))
    steps, _extra, worn = B.steps_of(effs, '')
    assert steps['butt'] == B.CAP and worn == {'butt'}


def test_fitness_counts_after_seven_days_and_clinic_reverts_free(env, monkeypatch):
    from services import body_fx as B
    B.give(TG, 'fitness')
    B.give(TG, 'clinic_lips')
    assert B.use(TG, CID, 'fitness')['status'] == 'started'
    assert B.current(TG, CID)['steps'] == {}
    assert 'день 1 из' in B.chat_line(TG, CID, None)
    assert B.use(TG, CID, 'clinic_lips')['status'] == 'given'
    assert B.current(TG, CID, STALKER)['steps'] == {'lips': 3}                # her own body — every world (V3.116.35: +3)
    week = B._now() + timedelta(days=B.COURSE_DAYS)
    monkeypatch.setattr(B, '_now', lambda: week)
    cur = B.current(TG, CID, STALKER)['steps']
    assert cur.get('butt') and cur.get('lips') == 3
    assert B.revert(TG, CID, 'clinic_lips') is True
    assert 'lips' not in B.current(TG, CID)['steps']
    assert B.revert(TG, CID, 'push_bra') is False                             # underwear is taken off, not reverted


def test_salon_works_at_home_only_for_seven_days(env, monkeypatch):
    from services import body_fx as B
    B.give(TG, 'salon')
    assert B.use(TG, CID, 'salon')['status'] == 'given'
    assert B.current(TG, CID)['steps'] == {'lips': 1}
    assert B.current(TG, CID, STALKER)['steps'] == {}
    later = B._now() + timedelta(days=B.SALON_DAYS, hours=1)
    monkeypatch.setattr(B, '_now', lambda: later)
    assert B.current(TG, CID)['steps'] == {}


# ── «🔦 Вылазка» — free, daily, guaranteed per chapter ────────────────────

def test_raid_first_is_guaranteed_then_once_a_day(env, monkeypatch):
    from services import body_fx as B
    assert B.raid(TG, CID, None)['status'] == 'no_world'
    assert B.raid_ready(TG, CID, STALKER) is True
    first = B.raid(TG, CID, STALKER, rng=random.Random(0))
    assert first['status'] == 'found' and first['guaranteed'] and first['item']['id'] in B.PACKS['stalker']['items']
    assert first['item']['id'] != 'st_antidote' and B.count(TG) == 1 and _wallet(env) == (0, 5000)
    assert B.raid(TG, CID, STALKER)['status'] == 'done_today' and B.raid_ready(TG, CID, STALKER) is False
    monkeypatch.setattr(B, '_today', lambda: '2099-01-01')
    class _Never(random.Random):
        def random(self):
            return 0.999
    assert B.raid(TG, CID, STALKER, rng=_Never(1))['status'] == 'empty'       # same chapter, unlucky
    monkeypatch.setattr(B, '_today', lambda: '2099-01-02')
    monkeypatch.setattr(B, '_chapter', lambda w: 2)
    assert B.raid(TG, CID, STALKER, rng=_Never(1))['status'] == 'found'       # a new chapter always finds


# ── views ─────────────────────────────────────────────────────────────────

def test_shop_and_backpack_views(env):
    from services import body_fx as B
    v = B.shop_view(TG)
    assert v['world_id'] == '' and [i['id'] for i in v['items']] == [i['id'] for i in B.ORDINARY]
    st = B.shop_view(TG, STALKER)
    assert st['trader'] and 'st_antidote' not in [i['id'] for i in st['items']]
    B.give(TG, 'push_bra')
    B.give(TG, 'clinic_butt')
    B.use(TG, CID, 'clinic_butt')
    bp = B.backpack_view(TG, CID)
    rows = {r['id']: r for r in bp['items']}
    assert rows['push_bra']['action'] == 'wear' and rows['clinic_butt']['action'] == 'revert'
    assert bp['raid'] is None and bp['figure'] == [{'part': 'butt', 'step': 3, 'text': B.STEP_RU['butt'][3]}]
    w = B.backpack_view(TG, CID, STALKER)
    wrows = {r['id']: r for r in w['items']}
    assert w['bag'] == '🎒 Рюкзак' and w['raid'] == {'ready': True, 'where': B.PACKS['stalker']['raid']}
    assert wrows['st_antidote']['action'] == 'antidote' and 'clinic_butt' in wrows and 'push_bra' not in wrows


# ── prompts: the figure holds, underwear never shows ─────────────────────

PROMPT = ('Photo of the same woman.\nBODY IDENTITY: bust size C, never flatten, reduce or enlarge the bust, '
          'never widen the waist.\nOUTFIT: she wears a fitted white blouse and a pencil skirt.\nAvoid: blur')


def test_apply_prompt_body_change_and_hidden_underwear():
    from services import body_fx as B
    fx = {'steps': {'bust': 1, 'waist': 1}, 'extra': [], 'worn_parts': {'bust', 'waist'}}
    out, neg = B.apply_prompt(PROMPT, fx)
    lines = out.split('\n')
    assert lines[2].startswith('BODY CHANGE (') and lines[1].startswith('BODY IDENTITY:')
    assert B.STEP_EN['bust'][1] in lines[2] and B.STEP_EN['waist'][1] in lines[2]
    assert 'never flatten or reduce the bust' in out and 'never flatten, reduce or enlarge' not in out
    assert 'opaque fabric' in out and 'under the clothes' in out
    # never named in the prompt, not even as «no bra» — image models draw the noun
    assert not re.search(r'(?i)\b(push-?up|corset|bra|bras|shapewear|underwear|lingerie|see-through)\b', lines[2])
    assert 'balloon' in neg or 'cartoon' in neg
    assert 'visible bra' in neg or 'bra' in neg
    assert B.apply_prompt(out, fx) == (out, '')                               # idempotent
    assert B.apply_prompt(PROMPT, None)[0] == PROMPT or B.FX_CTX.get() is None


def test_apply_prompt_skips_the_under_clause_when_lingerie_is_shown():
    from services import body_fx as B
    shown = PROMPT.replace('a fitted white blouse and a pencil skirt', 'a black lace bra and panties')
    fx = {'steps': {'bust': 1}, 'extra': [], 'worn_parts': {'bust'}}
    out, neg = B.apply_prompt(shown, fx)
    assert 'BODY CHANGE (' in out and 'under the clothes' not in out
    no_worn = {'steps': {'butt': 2}, 'extra': [], 'worn_parts': set()}
    out2, _ = B.apply_prompt(PROMPT, no_worn)
    assert B.STEP_EN['butt'][2] in out2 and 'under the clothes' not in out2
    assert 'never flatten, reduce or enlarge the bust' in out2                # bust untouched -> rule stays


def test_nude_as_a_colour_does_not_count_as_nudity():
    """«nude-pink lips» (Жанна's passport), «nude heels» are colours — the under-clause must stay."""
    from services import body_fx as B
    fx = {'steps': {'bust': 1, 'butt': 1}, 'extra': [], 'worn_parts': {'bust', 'butt'}}
    colour = PROMPT.replace('a pencil skirt', 'a pencil skirt, nude heels; nude-pink lips, nude satin slip dress over')
    out, neg = B.apply_prompt(colour, fx)
    assert 'under the clothes' in out and 'visible bra' in neg
    for naked in ('she is nude on the bed', 'fully nude, lying on silk sheets', 'naked by the window'):
        o, _ = B.apply_prompt(PROMPT.replace('she wears a fitted white blouse and a pencil skirt', naked), fx)
        assert 'BODY CHANGE (' in o and 'under the clothes' not in o, naked
    assert not B._SHOWN_RE['bust'].search('no lingerie visible, never naked, without bra')


def test_activate_feeds_finalize_through_the_context(env):
    from services import body_fx as B, seedream_prompt as sp
    B.give(TG, 'push_shorts')
    B.use(TG, CID, 'push_shorts')

    def _run():
        assert B.activate(TG, CID, None)['steps'] == {'butt': 1}
        return B.apply_prompt(PROMPT)
    out, neg = contextvars.copy_context().run(_run)
    assert 'BODY CHANGE (' in out and neg
    src = open('services/seedream_prompt.py', encoding='utf-8').read()
    assert 'body_fx.apply_prompt(t)' in src or '_bfx.apply_prompt(t)' in src
    assert src.count('apply_prompt(') == 1
    mw = open('services/my_world.py', encoding='utf-8').read()
    assert mw.count('body_fx.activate(') == 1


def test_chat_line_tells_her_what_acts_now(env):
    from services import body_fx as B
    assert B.chat_line(TG, CID, None) == ''
    B.give(TG, 'st_peach')
    B.use(TG, CID, 'st_peach', STALKER)
    line = B.chat_line(TG, CID, STALKER)
    assert line.startswith('ТВОЯ ФИГУРА СЕЙЧАС: ') and 'без анатомических подробностей' in line
    assert B.chat_line(TG, CID, None) == ''
    cs = open('services/chat_service.py', encoding='utf-8').read()
    assert cs.count('_bfx.chat_line(') == 1


# ── wardrobe: all 180 paid 150–500, owned only, legacy kept ───────────────

def test_wardrobe_all_paid_150_500_varied_and_stable():
    prices = [it['price_peaches'] for it in WC.WARDROBE_CATALOG.values()]
    assert len(prices) == 327 and min(prices) >= 150 and max(prices) <= 500 and len(set(prices)) >= 20
    assert all(it['paid_only'] for it in WC.WARDROBE_CATALOG.values())
    assert all(p % 10 == 0 for p in prices)
    assert WC._price('base_01') == WC._price('base_01')


def test_wardrobe_lingerie_purchase_needs_18(env):
    from services import wardrobe180 as W
    _set_paid(env, 1000)
    res = W.buy(TG, CID, 'lingerie_01', adult_ok=False)
    assert res['status'] == 'adult' and res['http'] == 403 and _wallet(env) == (1000, 5000)
    assert W.buy(TG, CID, 'lingerie_01', adult_ok=True)['status'] == 'bought'


def test_legacy_grant_keeps_what_she_wears(env):
    with env() as s:
        s.add(WardrobeState(telegram_id=TG, character_id=CID, current_outfit_id='base_04'))
        s.add(WardrobeState(telegram_id=TG, character_id='anna_01', current_outfit_id='base_04'))
        s.commit()
    with db.engine.begin() as conn:
        db._ensure_migration_ledger(conn)
    db._grant_legacy_outfits()
    db._grant_legacy_outfits()                                               # marker: once
    with env() as s:
        rows = s.scalars(select(UserUnlockedOutfit)).all()
        assert [(r.outfit_id, r.source, r.paid_amount) for r in rows] == [('base_04', 'legacy', 0)]
    from services import wardrobe180 as W
    assert W.equip(TG, CID, 'base_04', adult_ok=False) == 'ok'


# ── 💇 hair step ──────────────────────────────────────────────────────────

def test_hair_step_keeps_colour_and_length():
    from services import photo_builder as pb
    assert len(pb.HAIRSTYLES) == 20 and pb.HAIRSTYLES[0][0] == 'own' and pb.HAIRSTYLES[0][2] == ''
    clause = pb.hair_clause(pb._HAIR['braid'])
    assert 'HAIR STYLING: ' in clause and 'same hair colour' in clause and 'same hair length' in clause
    assert pb.hair_clause('') == ''
    # V3.116.33: the builder's own hair step first, then the 24 h «💇 Причёска» pick
    assert "_bhair = str(_builder.get('hair') or '')[:24]" in MAIN_SRC and 'hair_id=_bhair' in MAIN_SRC


# ── endpoints ─────────────────────────────────────────────────────────────

class _Req:
    def __init__(self, body=None, query=None):
        self._b = body or {}
        self.query = dict({'init_data': 'x'}, **(query or {}))

    async def json(self):
        return self._b


def test_routes_are_wired():
    for r in ("'/webapp/api/backpack'", "'/webapp/api/backpack/count'", "'/webapp/api/body/shop'",
              "'/webapp/api/body/buy'", "'/webapp/api/body/use'", "'/webapp/api/body/revert'", "'/webapp/api/body/raid'"):
        assert r in MAIN_SRC, r


def test_endpoints_buy_use_backpack(env, monkeypatch):
    monkeypatch.setattr(main, '_wardrobe_auth', lambda request: {'id': TG})
    monkeypatch.setattr(main, 'track_event', lambda *a, **k: None)
    monkeypatch.setattr(main, 'ensure_user', lambda *a, **k: None)
    r = asyncio.run(main._webapp_api_body_buy(_Req({'character_id': CID, 'item_id': 'corset'})))
    assert r.status == 402 and json.loads(r.body)['show_topup'] is True
    _set_paid(env, 500)
    r = asyncio.run(main._webapp_api_body_buy(_Req({'character_id': CID, 'item_id': 'corset'})))
    assert r.status == 200 and json.loads(r.body)['status'] == 'bought' and _wallet(env) == (200, 5000)
    r = asyncio.run(main._webapp_api_body_use(_Req({'character_id': CID, 'item_id': 'corset'})))
    j = json.loads(r.body)
    assert r.status == 200 and j['status'] == 'on' and j['say']
    r = asyncio.run(main._webapp_api_backpack(_Req(query={'character_id': CID})))
    j = json.loads(r.body)
    assert j['ok'] and j['bag'] == '🎒 Инвентарь' and j['figure']['figure'][0]['part'] == 'waist'
    assert j['paid_peaches_balance'] == 200 and j['bonus_peaches_balance'] == 5000
    r = asyncio.run(main._webapp_api_backpack_count(_Req(query={'character_id': CID})))
    assert json.loads(r.body)['count'] >= 1
    r = asyncio.run(main._webapp_api_body_shop(_Req(query={'character_id': CID})))
    j = json.loads(r.body)
    assert j['ok'] and next(i for i in j['items'] if i['id'] == 'corset')['owned'] is True
    r = asyncio.run(main._webapp_api_body_raid(_Req({'character_id': CID})))
    assert r.status == 400 and json.loads(r.body)['status'] == 'no_world'


# ── Mini App ──────────────────────────────────────────────────────────────

def test_mini_app_header_chips_sheets_and_pult():
    h = ROOT_HTML
    # header: 🎒 with a counter instead of «👥 50»
    assert "document.getElementById('chatAll').textContent = '🎒';" in h and "'👥 50'" not in h
    assert "'/webapp/api/backpack/count?init_data='" in h and 'class="dot"' in h
    # chips «📸 Фото · 🛍 Магазин · ⚡ Ещё»
    for s in ("g('chipFantasy').textContent = '📸 '", "g('chipGifts').textContent = '🛍 '", "g('chipMore').textContent = '⚡ '"):
        assert s in h, s
    # Фото: ✨ Фантазия first, then the list
    pane = h.split('id="capPaneFantasy"', 1)[1].split('id="capPaneGifts"', 1)[0]
    order = [pane.index(x) for x in ('id="phFantasyTile"', 'id="fanBlock"', 'id="phScenes"', 'id="phBuild"', 'id="phHot"', 'id="phCosplay"')]
    assert order == sorted(order)
    # Ещё: «👥 Все девушки · 50» first; Раздеть / Гардероб / Подарки gone from it
    more = h.split('id="capPaneMore"', 1)[1]
    assert more.index('id="featAll"') < more.index('id="featDuo"') < more.index('id="featWorld"')
    for gone in ('featUndress', 'featWardrobe', 'featGifts', 'featMoodGift', 'mediaPhoto', 'featCosplay', 'featHot'):
        line = next(l for l in more.splitlines() if f'id="{gone}"' in l)
        assert re.search(r'class="[^"]*\bgone\b', line), gone
    assert "'👥 ' + (ru ? 'Все девушки · 50'" in h
    # Магазин tabs and paid-only buy (second tap confirms)
    for s in ("['clothes', '👗 '", "['fig', figTabLabel(", "['gifts', '🎁 '", "['peach', '🍑']", "'/webapp/api/body/buy'",
              "wd2Post('buy', { outfit_id: it.id, scope })", "SHOP_ASK !== 'f:' + it.id", "quickBuy('peaches')"):
        assert s in h, s
    # 🎒 sheet and world labels
    for s in ('id="invSheet"', 'id="invTabs"', "stalker: R('☢️ Артефакты')", "zombie: R('💊 Припасы')", "'/webapp/api/body/revert'",
              "'/webapp/api/body/raid'", 'sendChat(j.say)'):
        assert s in h, s
    # «Пульт мира» (variant A)
    for s in ('id="pultSheet"', 'function openPult()', 'function pultRender()', "'Мир \\u25be'", 'data-praid', 'data-pexit',
              "q.style.display = 'none';", 'invBadge(cid);'):
        assert s in h, s
    # 💇 hair step
    assert 'function pbStepHair()' in h and "hair: PB_SEL.hair || ''" in h and '💇 Причёска' in h

"""V3.116.75: nationalities (temper, manner, four national costumes) and «Ей / Всем» in the
wardrobe — a bought look is hers alone at its price, or every heroine's at ×2.5 (the upgrade pays the difference)."""
import json
import re

import pytest
from sqlalchemy import select

from data import nation_talk as T
from data import nationalities as N
from data import wardrobe_catalog as WC
from models.app_models import User, UserOutfitPersonal, UserUnlockedOutfit
from services.character_card_service import DEFAULT_CARDS
import main  # noqa: E402,F401  (imported before the fixture patches SessionLocal)
from tests.test_v311623_wardrobe180 import TG, env  # noqa: F401  (the same in-memory DB fixture)

ANNA, SONYA = 'anna_01', 'sonya_01'          # both русские
LANGS = ('en', 'es', 'it', 'fr', 'zh', 'ja', 'bn')


def _paid(sessions, n=None):
    with sessions() as s:
        u = s.scalar(select(User).where(User.telegram_id == str(TG)))
        if n is not None:
            u.photo_credits = n
            s.commit()
        return int(u.photo_credits or 0)


# ── data ──────────────────────────────────────────────────────────────────

def test_every_preset_heroine_has_a_nation_and_an_adult_job():
    women = {cid for cid, c in DEFAULT_CARDS.items() if c.get('gender') == 'female'}
    assert women <= set(N.HEROINES), sorted(women - set(N.HEROINES))
    assert not {cid for cid, c in DEFAULT_CARDS.items() if c.get('gender') == 'male'} & set(N.HEROINES)
    for cid, (code, job) in N.HEROINES.items():
        assert code in N.NATIONS and job
    assert N.nation('custom_123') is None and N.prompt_block('custom_123') == '' and N.costume_ids(None) == ()


def test_four_costumes_per_nation_in_the_catalog():
    rows = [it for it in WC.WARDROBE_CATALOG.values() if it['category'] == 'nat']
    assert len(rows) == 4 * len(N.NATIONS)
    for code in N.NATIONS:
        mine = [it for it in rows if it['nation'] == code]
        assert [it['id'] for it in mine] == [f'nat_{code}_{i}' for i in range(1, 5)]
        assert all(it['paid_only'] and 150 <= it['price_peaches'] <= 500 and len(it['button_label']) <= 32 for it in mine)
    assert N.costume_ids(ANNA) == ('nat_ru_1', 'nat_ru_2', 'nat_ru_3', 'nat_ru_4')


def test_nation_reaches_the_prompt_and_survives_the_trim():
    from services import deepseek_prompt as dp
    block = N.prompt_block(ANNA)
    assert block.startswith('НАЦИОНАЛЬНОСТЬ\n') and 'русская' in block and N.job(ANNA) in block
    assert 'НАЦИОНАЛЬНОСТЬ' in dp._KEEP_PARA and len(block) <= dp._PARA_CAP['НАЦИОНАЛЬНОСТЬ']
    for cid in N.HEROINES:
        b = N.prompt_block(cid)
        assert len(b) <= dp._PARA_CAP['НАЦИОНАЛЬНОСТЬ'], cid
        assert b in dp.build_system(f'Ты — героиня. Тебе 25.\n\n{b}\n\nХАРАКТЕР: тёплая.', unc_on=False), cid
    talk = T.TALK['ru']
    assert talk['voice'] in block and talk['fight'] in block
    src = open('services/character_service.py', encoding='utf-8').read()
    assert 'nationalities.prompt_block(character_id)' in src and '{nation_block}' in src


def test_nationality_is_for_the_system_only():
    """V3.116.78 (owner: «флаги убери, я имел в виду для системы прописать героинь»)."""
    from services import webapp_service as W
    assert not hasattr(W, '_card_nation')
    h = open('webapp/index.html', encoding='utf-8').read()
    assert 'natText' not in h and 'c.nation' not in h and 't.flag' not in h
    assert all('flag' not in info for info in N.NATIONS.values())


def test_nothing_folkloric_reaches_the_prompt():
    """V3.116.78 (owner: «про чак-чак и җаным так не говорят татары»): behaviour only, no dishes or native words."""
    folk = re.compile(r'чак-чак|эчпочм|җаным|жаным|джаным|салям|пахлав|хачапур|долм|паст[аой]\b|круассан|фика|сальс|'
                      r'«(оппа|джан|ачча|аморе|белло|гуапо|генацвале|ваймэ|папи)', re.I)
    for cid in N.HEROINES:
        block = N.prompt_block(cid)
        assert 'Без национальных словечек' in block and not folk.search(block.split('Работа:')[0]), cid
        for text in ('привет', 'прости, пропал', 'я устал', 'спокойной ночи', 'какая ты красивая', 'что делаешь'):
            note = N.turn_note(cid, text)
            assert not folk.search(note['voice'] + note['move']), (cid, note)


# ── «Ей» / «Всем» ─────────────────────────────────────────────────────────

def test_all_price_is_two_and_a_half_rounded():
    from services import wardrobe180 as W
    assert WC.price_all(200) == 500 and WC.price_all(150) == 380 and WC.price_all(330) == 830
    assert W.all_price(200) == 500 and W.all_price(200, 200) == 300 and W.all_price(200, 900) == 0


def test_for_her_stays_hers_and_upgrade_pays_the_difference(env):
    from services import wardrobe180 as W
    price = WC.WARDROBE_CATALOG['shop_05']['price_peaches']
    _paid(env, 5000)
    res = W.buy(TG, ANNA, 'shop_05')                       # no scope sent = «Ей», never more than shown
    assert res['status'] == 'bought' and res['scope'] == 'one' and res['cost'] == price
    assert 'shop_05' in W.unlocked_ids(TG, ANNA) and 'shop_05' not in W.unlocked_ids(TG, SONYA)
    assert 'shop_05' in W.unlocked_ids(TG)                 # counted among his things
    assert W.equip(TG, SONYA, 'shop_05', adult_ok=True) == 'locked'
    row = next(i for i in W.wardrobe_view(TG, ANNA, None)['tabs'][2]['items'] if i['id'] == 'shop_05')
    assert row['owned'] and row['owned_all'] is False and row['price_all'] == WC.price_all(price) - price
    res = W.buy(TG, ANNA, 'shop_05', scope='all')
    assert res['status'] == 'bought' and res['cost'] == WC.price_all(price) - price
    assert _paid(env) == 5000 - WC.price_all(price)
    assert 'shop_05' in W.unlocked_ids(TG, SONYA)
    for cid in (ANNA, SONYA):
        assert W.buy(TG, cid, 'shop_05')['status'] == 'already_owned'
        assert W.buy(TG, cid, 'shop_05', scope='all')['status'] == 'already_owned'
    assert _paid(env) == 5000 - WC.price_all(price)


def test_bought_for_two_then_for_all(env):
    from services import wardrobe180 as W
    price = WC.WARDROBE_CATALOG['base_02']['price_peaches']
    _paid(env, 5000)
    W.buy(TG, ANNA, 'base_02')
    W.buy(TG, SONYA, 'base_02')
    res = W.buy(TG, ANNA, 'base_02', scope='all')
    assert res['status'] == 'bought' and res['cost'] == WC.price_all(price) - 2 * price
    assert _paid(env) == 5000 - WC.price_all(price)


def test_short_of_peaches_for_all_takes_nothing(env):
    from services import wardrobe180 as W
    _paid(env, 10)
    res = W.buy(TG, ANNA, 'shop_01', scope='all')
    assert res['http'] == 402 and res['cost'] == WC.price_all(WC.WARDROBE_CATALOG['shop_01']['price_peaches'])
    assert _paid(env) == 10 and W.unlocked_ids(TG) == set()
    with env() as s:
        assert s.get(UserUnlockedOutfit, (TG, 'shop_01')) is None
        assert s.get(UserOutfitPersonal, (TG, 'shop_01', ANNA)) is None


def test_national_costumes_are_the_owners_only_for_now(env, monkeypatch):
    import config
    from services import wardrobe180 as W
    _paid(env, 5000)
    assert config.NAT_WARDROBE == 'admin'
    monkeypatch.setattr(config, 'ADMIN_TELEGRAM_IDS', set())
    tab = next(t for t in W.wardrobe_view(TG, ANNA, None)['tabs'] if t['key'] == 'nat')
    assert tab['items'] == []                       # the app hides an empty tab
    assert W.buy(TG, ANNA, 'nat_ru_1')['status'] == 'not_for_sale' and _paid(env) == 5000
    monkeypatch.setattr(config, 'ADMIN_TELEGRAM_IDS', {TG})
    tab = next(t for t in W.wardrobe_view(TG, ANNA, None)['tabs'] if t['key'] == 'nat')
    assert [i['id'] for i in tab['items']] == list(N.costume_ids(ANNA))
    assert W.buy(TG, ANNA, 'nat_ru_1')['status'] == 'bought'


def test_national_costume_only_for_her_nation(env, monkeypatch):
    import config
    from services import wardrobe180 as W
    monkeypatch.setattr(config, 'NAT_WARDROBE', 'all')
    _paid(env, 5000)
    assert W.buy(TG, ANNA, 'nat_tt_1')['status'] == 'not_for_sale'
    v = W.wardrobe_view(TG, ANNA, None)
    tab = next(t for t in v['tabs'] if t['key'] == 'nat')
    assert 'flag' not in tab and [i['id'] for i in tab['items']] == list(N.costume_ids(ANNA))
    assert W.buy(TG, ANNA, 'nat_ru_1', scope='all')['status'] == 'bought'
    other = next(c for c, (code, _) in N.HEROINES.items() if code == 'tt')
    tab = next(t for t in W.wardrobe_view(TG, other, None)['tabs'] if t['key'] == 'nat')
    assert [i['id'] for i in tab['items']] == list(N.costume_ids(other)) + ['nat_ru_1']   # owned for all
    assert W.equip(TG, other, 'nat_ru_1', adult_ok=True) == 'ok'


def test_old_purchases_stay_for_everyone(env):
    from services import wardrobe180 as W
    with env() as s:
        s.add(UserUnlockedOutfit(telegram_id=TG, outfit_id='shop_07', character_id=ANNA, source='purchase',
                                 paid_amount=200))
        s.commit()
    assert 'shop_07' in W.unlocked_ids(TG, SONYA)


# ── app and server wiring ─────────────────────────────────────────────────

def test_app_offers_her_or_all():
    h = open('webapp/index.html', encoding='utf-8').read()
    for s in ("const WD2_TABS = ['base', 'lingerie', 'shop', 'world', 'nat'];", 'id="wdTab2nat"', 'id="wd2All"',
              "wardrobe2Buy(it, 'all')", "wd2Post('buy', { outfit_id: it.id, scope: all ? 'all' : 'one' })",
              "R('Ей · {0} 🍑', it.price)", "R('Всем · {0} 🍑', it.price_all)", "R('✓ Только ей')", 'data-w2pay'):
        assert s in h, s
    ruk = json.loads(re.search(r'^const RUK = (.*);$', h, re.M).group(1))
    ruv = json.loads(re.search(r'^const RUV = (.*);$', h, re.M).group(1))
    assert all(len(v) == len(ruk) for v in ruv.values())
    used = re.findall(r"R\('((?:Ей|Всем|Открыть всем|Теперь этот|Национальные|👘|✓ Только|Костюмы её|«Ей»)[^']*)'", h)
    assert len(set(used)) >= 10 and set(used) <= set(ruk), sorted(set(used) - set(ruk))
    src = open('main.py', encoding='utf-8').read()
    assert "scope = 'all' if" in src


@pytest.mark.parametrize('lang', LANGS)
def test_costumes_and_nations_are_translated(lang):
    d = json.load(open(f'data/i18n/{lang}.json', encoding='utf-8'))
    want = [it['button_label'] for it in WC.WARDROBE_CATALOG.values() if it['category'] == 'nat']
    want += [n['one'] for n in N.NATIONS.values()] + ['Национальное']
    want += [c['short_bio'] for c in DEFAULT_CARDS.values() if c.get('short_bio')]
    missing = [w for w in want if w not in d]
    assert not missing, missing[:5]


# ── how she talks (owner: «не 2 фразами, а по-настоящему») ───────────────

def test_every_nation_has_a_manner_for_every_moment():
    assert set(T.TALK) == set(N.NATIONS)
    for code, talk in T.TALK.items():
        assert all(len(talk[k]) > 60 for k in ('voice', 'love', 'fight')), code
        assert set(talk['moves']) == set(T.MOMENTS), code
        # descriptions, no whole sample lines: a quoted line next to his message got answered as him
        assert all(isinstance(how, str) and not re.search(r'«[^»]{20,}»', how) for how in talk['moves'].values()), code


@pytest.mark.parametrize('text,kind', [
    ('привет', 'hello'),
    ('ты такая красивая на фото', 'compliment'),
    ('прости, пропал на три дня, замотался', 'missed'),
    ('вчера гулял с коллегой по работе, весёлая девчонка', 'jealousy'),
    ('что-то я совсем вымотался, всё бесит', 'bad_day'),
    ('меня повысили, поздравь!', 'good_news'),
    ('ладно, спокойной ночи', 'night'),
    ('хочу тебя обнять', 'flirt'),
    ('приезжай ко мне в субботу', 'invite'),
    ('отстань, бесишь', 'argue'),
    ('какой фильм посмотреть?', 'talk'),
])
def test_the_moment_of_his_message(text, kind):
    assert N.moment(text) == kind


def test_the_turn_note_sits_before_the_samples():
    from services import deepseek_style as ds
    note = N.turn_note(SONYA, 'прости, пропал на три дня')
    ru = T.TALK['ru']
    assert ru['voice'] in note['voice'] and ru['moves']['missed'] in note['move']
    ds.set_turn_extras()
    ds.set_nation(note)
    block = ds.block('hot', 'playful')
    assert block.index(note['voice']) < block.index('Образцы манеры') and note['move'] in block
    assert note['move'] in ds.block('talk', 'playful')
    ds.set_nation(None)
    assert note['voice'] not in ds.block('talk', 'playful')
    assert N.turn_note('custom_1', 'привет') is None


def test_chat_hands_the_turn_note_to_the_live_voice():
    src = open('services/chat_service.py', encoding='utf-8').read()
    assert '_dss.set_nation(nationalities.turn_note(character_id, user_text))' in src

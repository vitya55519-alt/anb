"""V3.77.6: four-tab bottom nav, Profile top (shop block, missions / partner cards), «Твой образ»."""
import asyncio
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / 'webapp/index.html').read_text()


def test_bottom_nav_is_exactly_four_tabs():
    nav = HTML.split('<nav id="bottomnav">', 1)[1].split('</nav>', 1)[0]
    assert re.findall(r'data-tab="(\w+)"', nav) == ['characters', 'chats', 'pictures', 'profile']
    assert "ru: ['Девушки','Чаты','Картинки','Профиль']" in HTML
    assert 'Магазин</span>' not in nav and 'Миссии</span>' not in nav and 'Партнёрка</span>' not in nav


def test_hidden_screens_still_light_up_profile():
    assert "const _NAV_OWNER = { shop: 'profile', missions: 'profile', partner: 'profile' };" in HTML
    assert 'id="tab-shop"' in HTML and 'id="tab-missions"' in HTML and 'id="tab-partner"' in HTML


def test_profile_top_has_shop_block_and_two_cards():
    body = HTML.split('function renderProfileBody()', 1)[1].split("wireProfileTop();", 1)[0]
    assert body.index('id="pfShop"') < body.index('id="pfMissions"') < body.index('id="pfPartner"') \
        < body.index('id="pfLooks"') < body.index('id="profileCreate"')
    assert "on('pfMissions', () => showTab('missions'))" in HTML
    assert "on('pfPartner', () => showTab('partner'))" in HTML


def test_balance_chip_opens_the_shop_and_gates_use_the_offer_popup():
    assert "chip.addEventListener('click', () => showTab('shop'))" in HTML
    assert 'function shopGate(kind)' in HTML and "quickBuy(kind || 'peaches')" in HTML
    assert 'maybeAutoShop();' in HTML.split('async function loadMe()', 1)[1].split('function ', 1)[0]
    for needle in ("toast(L.need_premium); shopGate('spicy')", "shopGate('photo')", "shopGate('peaches')"):
        assert needle in HTML, needle


def test_girl_of_the_day_banner_keeps_the_face():
    assert '.card.wide .photo img, .card.wide .photo video { object-fit: cover; object-position: center top; }' in HTML
    assert 'center 22%' not in HTML.split('.card.wide .photo {', 1)[1][:400]


def _user(tid, credits=0):
    from services import db
    from models.app_models import User
    with db.SessionLocal() as s:
        s.add(User(telegram_id=str(tid), name='Витя', photo_credits=credits))
        s.commit()


def test_looks_buy_activate_and_persist():
    from services import user_looks as ul
    _user(37760001, 500)
    st = ul.state(37760001)
    assert len(st['items']) == 6 and st['active'] == ''
    assert ul.buy(37760001, 'home') == 'ok'
    assert ul.buy(37760001, 'home') == 'owned'
    assert ul.state(37760001)['active'] == 'home'
    assert ul.activate(37760001, 'leather') == 'not_owned'
    assert ul.buy(37760001, 'luxury') == 'insufficient'   # 500 - 100 left 400 < 500
    

def test_looks_insufficient_unknown_and_take_off():
    from services import user_looks as ul
    _user(37760002, 120)
    assert ul.buy(37760002, 'home') == 'ok'             # 100
    assert ul.buy(37760002, 'luxury') == 'insufficient'
    assert ul.buy(37760002, 'nope') == 'unknown'
    assert ul.activate(37760002, '') == 'ok'
    assert ul.state(37760002)['active'] == ''
    assert ul.activate(37760002, 'home') == 'ok'
    assert 'Домашний' in ul.background_line(37760002)
    assert ul.background_line(999999) == ''


def test_active_look_rides_only_in_the_passive_background():
    from services import user_looks as ul, chat_service as cs
    from services.character_service import build_system_prompt, get_character
    _user(37760003, 300)
    assert ul.buy(37760003, 'leather') == 'ok'
    extra = cs._look_background(37760003)
    assert len(extra) == 1 and 'Чёрная кожанка' in extra[0] and 'не в каждом диалоге' in extra[0]
    prompt = build_system_prompt(get_character('anna_01'), 'rel', ['факт'] + extra, character_id='anna_01')
    before, mem = prompt.split('\nПАМЯТЬ\n', 1)
    assert 'Чёрная кожанка' in mem and 'Чёрная кожанка' not in before
    assert mem.startswith('[ПАССИВНЫЙ ФОН / АНКЕТА]')
    assert cs._look_background(999998) == []


def test_premium_lapsed_flag_and_endpoints_registered():
    from services import user_looks as ul
    _user(37760004)
    assert ul.lapsed_premium(37760004) is False
    main_src = (ROOT / 'main.py').read_text()
    for route in ("'/webapp/api/looks', _webapp_api_looks)", "'/webapp/api/looks/buy', _webapp_api_looks_buy)",
                  "'/webapp/api/looks/activate', _webapp_api_looks_activate)"):
        assert route in main_src
    assert "'premium_lapsed': _premium_lapsed(telegram_id)" in (ROOT / 'services/webapp_service.py').read_text()

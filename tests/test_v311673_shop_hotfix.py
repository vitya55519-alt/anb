"""V3.116.73 hotfix: the «Магазин» tab and the buy walls lost their catalogue on 18.12.

V3.116.25 named the «✨ Фигура» handler _webapp_api_shop — the name of the V3.57 catalogue — so the later def replaced
it and GET /webapp/api/shop?lang=… (no init_data) answered 401: SHOP stayed empty, the tab showed «…» and quickBuy
sent him there. The figure has its own name and path now (/webapp/api/body/shop).
"""
import asyncio
import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAIN_SRC = (ROOT / 'main.py').read_text(encoding='utf-8')
HTML = (ROOT / 'webapp' / 'index.html').read_text(encoding='utf-8')


class _Req:
    def __init__(self, query):
        self.query = query


def test_no_two_functions_share_a_name_in_main():
    # a later def silently replaces the earlier one — that is how both the shop and the voice messages broke
    seen, dup = set(), set()
    for node in ast.parse(MAIN_SRC).body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            (dup if node.name in seen else seen).add(node.name)
    assert dup <= {'_webapp_api_chat_voice'}, dup      # that one is fixed by V3.116.72 (PR #369)


def test_catalogue_and_figure_have_their_own_paths():
    assert MAIN_SRC.count('async def _webapp_api_shop(') == 1
    assert MAIN_SRC.count('async def _webapp_api_body_shop(') == 1
    assert MAIN_SRC.count("app.router.add_get('/webapp/api/shop',") == 1
    assert "app.router.add_get('/webapp/api/shop', _webapp_api_shop)" in MAIN_SRC
    assert "app.router.add_get('/webapp/api/body/shop', _webapp_api_body_shop)" in MAIN_SRC
    # the app: the catalogue without init_data, the figure with it on its own path
    assert "fetch('/webapp/api/shop?lang=' + LANG" in HTML
    assert "apiQ('/webapp/api/body/shop')" in HTML and "apiQ('/webapp/api/shop')" not in HTML


def test_the_catalogue_answers_without_auth():
    import main
    r = asyncio.run(main._webapp_api_shop(_Req({'lang': 'ru'})))
    assert r.status == 200
    j = json.loads(r.body)
    assert j['ok'] is True
    ids = {p['id'] for p in j['shop']['purchases']}
    assert {'premium_week', 'premium', 'peach_pack_10', 'peach_pack_100'} <= ids


def test_an_app_opened_before_the_update_still_gets_the_figure(monkeypatch):
    import main
    seen = []

    async def body_shop(request):
        seen.append(dict(request.query))
        return main.web.json_response({'ok': True, 'items': []})
    monkeypatch.setattr(main, '_webapp_api_body_shop', body_shop)
    asyncio.run(main._webapp_api_shop(_Req({'init_data': 'x', 'character_id': 'amira_01'})))
    assert seen == [{'init_data': 'x', 'character_id': 'amira_01'}]
    r = asyncio.run(main._webapp_api_shop(_Req({'lang': 'en'})))          # the catalogue call never goes there
    assert len(seen) == 1 and 'shop' in json.loads(r.body)

"""V3.116.58 (owner: «крипта, звёзды — выходим на мир»): the 15-minute package
after «Без цензуры» is sold abroad for Stars or crypto, in his language."""
from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path

import config
from services import uncensored_oto as oto
from services import webapp_service as ws

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / 'webapp' / 'index.html').read_text(encoding='utf-8')
MAIN = (ROOT / 'main.py').read_text(encoding='utf-8')


def test_texts_in_every_foreign_language_with_prices():
    for lang in ('en', 'es', 'it', 'fr', 'zh', 'ja', 'bn'):
        for key in ('card', 'stars', 'crypto', 'no', 'expired', 'title', 'paid'):
            line = oto.text(lang, key)
            assert line and '{' not in line, (lang, key)
        assert str(config.UNCENSORED_OTO_STARS) in oto.text(lang, 'stars')
        assert '₽' not in oto.text(lang, 'card')
    assert oto.text('de', 'no') == oto.text('en', 'no')


def test_payable_has_grace(monkeypatch):
    now = datetime.utcnow()
    monkeypatch.setattr(oto, 'expires_at', lambda tid: now - timedelta(minutes=5))
    assert oto.payable(1)
    monkeypatch.setattr(oto, 'expires_at', lambda tid: now - timedelta(minutes=11))
    assert not oto.payable(1)
    monkeypatch.setattr(oto, 'expires_at', lambda tid: None)
    assert not oto.payable(1)


def test_catalogue_sells_it_for_stars():
    item = next(p for p in ws.api_invoice_products('en') if p['id'] == 'uncensored_oto_149')
    assert item['stars'] == config.UNCENSORED_OTO_STARS and item['payload'] == 'uncensored_oto_149'
    assert 'credits' not in item


def test_bot_card_and_payments_wired():
    card = MAIN[MAIN.index('async def _send_oto_card('):MAIN.index('async def _after_oto_paid(')]
    assert "_oto_keyboard_abroad(lang)" in card and "if lang != 'ru':" in card
    assert "@dp.callback_query(F.data == 'oto:stars')" in MAIN and "@dp.callback_query(F.data == 'oto:crypto')" in MAIN
    pre = MAIN[MAIN.index('async def pre_checkout('):MAIN.index("elif payload=='uncensored_unlock'")]
    assert "payload=='uncensored_oto_149'" in pre and '_oto.payable(' in pre
    paid = MAIN[MAIN.index('async def successful_payment('):]
    paid = paid[:paid.index("if payload == 'uncensored_unlock':")]
    assert "record_payment(message.from_user.id, 'uncensored_oto_149'" in paid and '_after_oto_paid(' in paid
    assert "'uncensored_oto_149': 'uncensored_oto_149'}.get(product_id)" in MAIN
    assert MAIN.count("if product_id == 'uncensored_oto_149':") == 2


def test_sheet_abroad_has_stars_and_crypto():
    i = HTML.index('function openOtoSheet(j)')
    body = HTML[i:HTML.index('\nasync function loadMe()', i)]
    assert "payVia('uncensored_oto_149', 'stars', pay" in body
    assert "payVia('uncensored_oto_149', (SHOP && SHOP.wallet_pay) ? 'crypto' : 'platega_crypto', cr" in body
    for lang in ('en', 'es', 'it', 'fr', 'zh', 'ja', 'bn'):
        assert f'\n  {lang}: {{ h: ' in HTML

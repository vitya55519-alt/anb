"""V3.116.57 (owner): a user whose language is not Russian sees prices in
Telegram Stars, never rubles — and never the ruble-only Platega offers."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / 'webapp' / 'index.html').read_text(encoding='utf-8')
MAIN = (ROOT / 'main.py').read_text(encoding='utf-8')


def _fn(name: str, end: str) -> str:
    i = HTML.index(name)
    return HTML[i:HTML.index(end, i)]


def test_money_label_is_stars_abroad():
    body = _fn('function money(x)', '\n}\n')
    assert "if (LANG !== 'ru' && x.stars) return x.stars + ' ⭐';" in body
    assert body.index("LANG !== 'ru' && x.stars") < body.index("if (usd)") < body.index("if (rub) return rub + ' ₽'")


def test_pay_modal_has_no_ruble_row_abroad():
    body = _fn("const sbpRow = `", "document.getElementById('payRows').innerHTML")
    abroad = body[body.index("if (LANG !== 'ru') {"):body.index('} else {')]
    assert 'rows.push(sbpRow)' not in abroad and 'rows.push(starsRow)' in abroad
    assert "LANG === 'ru' ? esc(x.rub) + ' ₽' : '$'" in body


def test_custom_peaches_no_ruble_row_abroad():
    body = _fn('function openPayCustom(', '\n}\n')
    assert "if (rub && LANG === 'ru') rows.push(" in body
    assert "esc(LANG === 'ru' ? rub + ' ₽' : '$'" in body


def test_trial_wall_and_offer_abroad():
    assert "'🔥 Unlock Uncensored — ' + ((p && p.stars) || (ME && ME.uncensored_stars) || 75) + ' ⭐'" in HTML
    assert "Test drive: 10 messages (then 75 ⭐ or Premium)" in HTML
    oto = _fn('async function checkOto(retry)', '\n}\n')
    assert "if (LANG !== 'ru') return;" in oto
    card = MAIN[MAIN.index('async def _send_oto_card('):MAIN.index('oto.TEXT_RU')]
    assert "full_user_lang, telegram_id) != 'ru'" in card

"""V3.74.8: payment funnel, Day-1 return, blur tease, closed life experiment."""
import pathlib

import config
from services import abandoned_checkout as AC, blur_tease, d1_return, life_experiment, spicy_hooks

ROOT = pathlib.Path(__file__).resolve().parent.parent
MAIN = (ROOT / 'main.py').read_text(encoding='utf-8')
SCHED = (ROOT / 'services' / 'scheduler_service.py').read_text(encoding='utf-8')


def test_nudge_card_button_is_a_direct_link_and_goes_first(monkeypatch):
    monkeypatch.setattr(config, 'PLATEGA_ENABLED', True)
    text, rows = AC.build_message('uncensored_unlock', direct_link='https://pay.example/x')
    assert rows[0][1] == AC.URL_PREFIX + 'https://pay.example/x'
    assert 'СБП' in rows[0][0] and rows[0][0].startswith('🔓') and rows[1][1].endswith(':stars')
    assert text in AC.TEXT_VARIANTS['uncensored_unlock']
    _, rows = AC.build_message('uncensored_unlock')                  # no link: the old callback
    assert rows[0][1] == 'nudge:uncensored_unlock:platega'
    assert 'url:' not in ''.join(r[1] for r in rows)


def test_nudge_texts_are_live_and_the_scheduler_makes_the_link():
    for pool in AC.TEXT_VARIANTS.values():
        assert len(pool) >= 2 and all('Видела, ты заглянул' not in t for t in pool)
    assert 'ac.rub_amount' in SCHED and 'direct_link=link' in SCHED and 'url=d[len(ac.URL_PREFIX):]' in SCHED
    assert AC.rub_amount('uncensored_unlock') == str(config.UNCENSORED_UNLOCK_RUB)
    assert AC.rub_amount('nope') is None


def test_cancelled_invoices_log_the_reason():
    assert "'platega_order_closed'" in MAIN and 'reason=%s' in MAIN and "'expired'" in MAIN
    assert "'webapp_pay_link_failed'" in MAIN


def test_d1_evening_push_uses_a_spicy_teaser_and_opens_the_chat_first():
    assert len(spicy_hooks.SPICY_TEASERS) == len(spicy_hooks.SPICY_DAILY_HOOKS)
    t = d1_return.evening_text('ru', 424242)
    assert any(t.startswith(x) for x in spicy_hooks.SPICY_TEASERS)
    assert 'как дела' not in t.lower()
    assert d1_return.evening_text('en', 1) == d1_return.EVENING_TEXT['en']
    body = SCHED.split('async def _d1_return')[1].split('async def _heavy_offer')[0]
    assert body.index('_open_first.inline_keyboard') < body.index('d1.CALLBACK_PREFIX')
    assert 'FOLLOW_UP_TEXT' in MAIN


def test_blur_tease_card_button_is_one_tap_and_caption_varies():
    kb = MAIN.split('def _blur_keyboard')[1].split('async def _maybe_blur_tease')[0]
    assert 'url=pay_url' in kb and kb.index('[rub]') < kb.index('blur_unlock_peach')
    assert len(blur_tease.CAPTIONS) >= 3 and blur_tease.caption() in blur_tease.CAPTIONS
    assert 'pay_url = await platega_service.create_payment' in MAIN


def test_life_experiment_is_closed(monkeypatch):
    assert life_experiment.CLOSED is True and life_experiment.ENABLED is False
    assert life_experiment.assignment(1)['variant'] == 'outside'
    rep = (ROOT / 'services' / 'weekly_report.py').read_text(encoding='utf-8')
    assert 'None if _le.CLOSED' in rep

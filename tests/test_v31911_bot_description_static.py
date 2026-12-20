"""Static + runtime pins for v3.19.11: auto-applied storefront descriptions.

The bot profile description and short description are applied from code on
every startup (default EN + localized RU) so catalogs and the bot profile
always show the current pitch. Telegram hard limits: 512 / 120 chars.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAIN = (ROOT / 'main.py').read_text(encoding='utf-8')


def test_descriptions_within_telegram_limits_and_marked_18plus():
    from services import bot_description as bd
    for text in (bd.DESCRIPTION_DEFAULT, bd.DESCRIPTION_RU, bd.DESCRIPTION_EN):
        assert 0 < len(text) <= 512
        assert '18+' in text
    for text in (bd.SHORT_DESCRIPTION_DEFAULT, bd.SHORT_DESCRIPTION_RU, bd.SHORT_DESCRIPTION_EN):
        assert 0 < len(text) <= 120


def test_descriptions_pitch_the_catalog():
    from services import bot_description as bd
    # V3.171.5: rebrand «Амура · ИИ девушки», a catalog of 50 girls
    # V3.116.37: SEO copy — «ИИ девушка» opens the short text, the hook «пишет первой и помнит»
    assert bd.SHORT_DESCRIPTION_RU == 'ИИ девушка, которая пишет первой и помнит тебя. 50 героинь: флирт, ролевые сюжеты, голосовые и фото. На русском. 18+'
    assert 'ИИ девушки' in bd.DESCRIPTION_RU and '50 героинь' in bd.DESCRIPTION_RU
    assert 'Голосовые' in bd.DESCRIPTION_RU and 'фото' in bd.DESCRIPTION_RU
    assert '50 girls' in bd.DESCRIPTION_EN and 'Voice' in bd.DESCRIPTION_EN


def test_startup_applies_descriptions_before_polling():
    assert 'from services.bot_description import apply_bot_descriptions' in MAIN
    assert 'await apply_bot_descriptions(bot)' in MAIN
    # Non-fatal: a Bot API hiccup must never stop the bot from starting.
    assert 'bot description apply failed' in MAIN
    assert MAIN.index('await apply_bot_descriptions(bot)') < MAIN.index('await dp.start_polling(bot)')

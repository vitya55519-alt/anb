"""V3.171.5 — rebrand «Амура · ИИ девушки»: name and descriptions come from code."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAIN = (ROOT / 'main.py').read_text(encoding='utf-8')
HTML = (ROOT / 'webapp' / 'index.html').read_text(encoding='utf-8')
DESC = (ROOT / 'services' / 'bot_description.py').read_text(encoding='utf-8')

# V3.116.37: SEO name / copy (the webapp <title> keeps the brand)
NAME = 'ИИ девушка Амура 💋 виртуальная подруга'
SHORT = 'ИИ девушка, которая пишет первой и помнит тебя. 50 героинь: флирт, ролевые сюжеты, голосовые и фото. На русском. 18+'


def test_name_and_short_description_are_exact():
    from services import bot_description as bd
    assert f"BRAND_NAME = '{NAME}'" in MAIN
    assert bd.SHORT_DESCRIPTION_RU == SHORT
    assert len(bd.SHORT_DESCRIPTION_RU) <= 120 and len(bd.SHORT_DESCRIPTION_DEFAULT) <= 120
    assert len(bd.DESCRIPTION_RU) <= 512 and len(bd.DESCRIPTION_DEFAULT) <= 512
    assert not SHORT.startswith((' ', '\u200b'))


def test_env_name_vars_no_longer_override_the_code():
    body = MAIN.split('async def _apply_bot_name_overrides', 1)[1].split('async def _apply_bot_profile', 1)[0]
    assert 'BOT_NAME_DEFAULT' not in body and 'BOT_NAME_RU' not in body and 'BOT_NAME_EN' not in body
    assert "for code in ('', 'ru', 'en')" in body and 'set_my_name' in body
    assert 'BOT_DESCRIPTIONS_ENABLED' not in DESC.split('async def apply_bot_descriptions', 1)[1]


def test_old_name_is_gone_from_user_facing_code():
    assert 'ИИ Анна | Чат 18+' not in MAIN and 'Анна · AI-девушка' not in MAIN
    assert '<title>Амура · ИИ девушки</title>' in HTML
    assert 'AnnaBot' not in HTML
    seo = (ROOT / 'services' / 'seo_landing.py').read_text(encoding='utf-8')
    assert '| Анна' not in seo

import pathlib

from services import lang_guard, spicy_hooks, ui_lang

ROOT = pathlib.Path(__file__).resolve().parent.parent
HTML = (ROOT / 'webapp/index.html').read_text()


def test_lang_detection_ru_family_else_en():
    for c in ('ru', 'ru-RU', 'uk', 'be', 'kk', '', None):
        assert ui_lang.detect_lang(c) == 'ru', c
    for c in ('en', 'de', 'es', 'pt-BR', 'tr'):
        assert ui_lang.detect_lang(c) == 'en', c
    assert "/^(ru|uk|be|kk)/.test(_tgLang)" in HTML


def test_output_language_rules():
    assert lang_guard.OUTPUT_RULE_RU == 'OUTPUT STRICTLY IN RUSSIAN.'
    assert lang_guard.OUTPUT_RULE_EN.startswith('OUTPUT STRICTLY IN NATURAL, UNFILTERED SPOKEN ENGLISH')
    cs = (ROOT / 'services/chat_service.py').read_text()
    assert 'lang_guard.OUTPUT_RULE_EN' in cs and 'lang_guard.OUTPUT_RULE_RU' in cs


def test_english_hooks_parallel():
    assert len(spicy_hooks.SPICY_DAILY_HOOKS_EN) == len(spicy_hooks.SPICY_DAILY_HOOKS) == len(spicy_hooks.SPICY_TEASERS_EN)
    assert spicy_hooks.hook_en(spicy_hooks.SPICY_DAILY_HOOKS[2]) == spicy_hooks.SPICY_DAILY_HOOKS_EN[2]
    assert spicy_hooks.wants_day_talk('how was your day?')


def test_menu_layout_and_strings():
    assert "fet_cap: 'Игры по твоим правилам'" in HTML and "fet_cap: 'Secret Desires'" in HTML
    assert "world_cap: '🌍 Мой мир'" in HTML and "world_cap: '🌍 My World'" in HTML
    assert 'id="featHotCircle" class="gone"' in HTML
    i_photo, i_world = HTML.index('id="mediaPhoto"'), HTML.index('id="featWorld"')
    i_undress, i_cos = HTML.index('id="featUndress"'), HTML.index('id="featCosplay"')
    i_ward = HTML.index('id="featWardrobe"')
    assert i_photo < i_world < i_undress < i_cos < i_ward
    assert 'class="hot full"><span class="ic">🌍' in HTML
    assert HTML.index('id="charPlots"') < HTML.index('id="charWorld"') < HTML.index('id="charTrophies"')
    assert "world_back: 'Выйти в наш мир'" in HTML and "world_back: 'Back to Real World'" in HTML
    assert 'id="worldBar"' in HTML and "'/webapp/api/world?init_data='" in HTML

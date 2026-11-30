"""V3.165.0 (#107, владелец): лист «🔥 Только 18+» — только название и цена числом.

ТЗ: «только название и цена числом (300 🍑, 2 000 🍑), без пояснений и без
„за 🍑"; строку „Горячий кружок" убрать как дубль, „Тайное видео" переименовать
в „Горячее видео"; в обычном режиме лист оставляем как есть, во всех строках».
Цифры на экран никогда не кладём руками — лист читает их из /webapp/api/me
(PP()), как и остальные экраны V3.165.0.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = (ROOT / 'webapp' / 'index.html').read_text(encoding='utf-8')

SHEET = INDEX[INDEX.index('function openHot18('):INDEX.index('async function openCharTune(')]


def test_the_sheet_knows_his_mode():
    assert 'const spicy = !!(ME && ME.spicy_mode);' in SHEET
    # подписи строк лист показывает только в обычном режиме
    assert "(spicy ? '' : '<span class=\"ds\">' + esc(r[2]) + '</span>')" in SHEET


def test_the_price_is_a_number_not_a_caption():
    assert ("const peach = n => '<span class=\"pr\">' + esc(peachNum(n)) + ' 🍑</span>';") in SHEET
    # «Раздеть» и «Горячее видео» — обе цены из таблицы /me, никаких чисел в разметке
    assert "peach(undressPeaches)" in SHEET
    for stale in ('300 🍑', '2 000 🍑', '400 🍑', '4 000 🍑'):
        assert stale not in SHEET, stale
    # цена «Раздеть» по-прежнему берётся из me, а не придумывается на странице
    assert "const undressPeaches = (ME && ME.undress_peaches) || PP('undress');" in SHEET


def test_the_unpriced_video_rows_are_replaced_by_the_fantasy_row():
    # V3.72.0: «Горячий кружок»/«Горячее видео» без цены ушли — одна строка ведёт в «✨ Фантазия»
    assert "['circle', L.hot_circle" not in SHEET and "['video', L.hot_video" not in SHEET
    assert "rows.push(['fantasy', L.wish_title, L.fan_hot_ds," in SHEET
    assert 'return inChat(openFantasy);' in SHEET


def test_the_normal_sheet_still_carries_the_other_old_rows_and_captions():
    for key in ('L.hot_undress_ds', 'L.hot_fet_ds', 'L.hot_plots_ds', 'L.hot_call_ds'):
        assert key in SHEET, key


def test_no_peach_caption_survives_the_sheet():
    assert 'L.hot_peach' not in SHEET

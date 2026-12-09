"""V3.94.0: the photo light follows the real sun at the user's own clock."""
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from services import photo_service as ps


def _at(tz, y, m, d, hh, mm=0):
    return ps.light_for(datetime(y, m, d, hh, mm, tzinfo=ZoneInfo(tz)), tz)


def test_moscow_winter_evening_is_dark():
    assert _at('Europe/Moscow', 2026, 12, 9, 17).startswith('evening')
    assert _at('Europe/Moscow', 2026, 12, 9, 20).startswith('evening')
    assert _at('Europe/Moscow', 2026, 12, 9, 7).startswith('early dawn')
    assert _at('Europe/Moscow', 2026, 12, 9, 13) == 'bright daytime light'
    assert _at('Europe/Moscow', 2026, 12, 9, 0, 30).startswith('late night')


def test_moscow_summer_evening_is_still_light():
    assert _at('Europe/Moscow', 2026, 6, 20, 19) == 'bright daytime light'
    assert _at('Europe/Moscow', 2026, 6, 20, 20, 45).startswith('warm golden-hour')


def test_southern_hemisphere_has_its_own_summer():
    assert _at('Australia/Sydney', 2026, 12, 9, 19) in ('bright daytime light',) or _at('Australia/Sydney', 2026, 12, 9, 19).startswith('warm golden')


def test_dark_hours_scrub_sunny_scene_words():
    night = _at('Europe/Moscow', 2026, 12, 9, 21)
    park = ps.scrub_daylight(ps.SCENES['park'], night, 'park')
    assert 'sunlight' not in park.lower() and 'park' in park
    assert 'daylight' not in ps.scrub_daylight(ps.SCENES['car'], night, 'car').lower()
    assert 'sunset' in ps.scrub_daylight(ps.SCENES['sunset'], night, 'sunset').lower()
    assert ps.scrub_daylight(ps.SCENES['park'], 'bright daytime light', 'park') == ps.SCENES['park']
    src = Path('services/photo_service.py').read_text(encoding='utf-8')
    assert 'no sun, no daylight, no blue daytime sky' in src


def test_spicy_trim_keeps_time_of_day():
    from services import private_photo_service as pp
    assert 'TIME OF DAY:' not in pp._SPICY_DROP_ORDER
    assert 'TIME OF DAY:' in pp._SPICY_TIERS[0]


def test_no_dangling_words_after_scrub():
    night = 'late night: dark'
    assert ps.scrub_daylight(ps.SCENES['garden'], night, 'garden').endswith('flower garden')
    assert ps.scrub_daylight(ps.SCENES['cafe'], night, 'cafe').endswith('warm wooden interior')
    assert ps.scrub_daylight('premium full-body garden photo with sunlight', night, 'garden') == 'premium full-body garden photo'

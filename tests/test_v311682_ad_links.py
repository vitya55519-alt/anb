"""V3.116.82 (владелец: «надо рекламу»): an ad link opens the girl in the ad and keeps its channel in the stats."""
from pathlib import Path

from services import d1_growth
from services.referral_service import parse_source_payload

MAIN = (Path(__file__).resolve().parent.parent / 'main.py').read_text(encoding='utf-8')
OK = lambda c: c in {'anna_01', 'zhanna_01'}  # noqa: E731


def test_ad_link_pins_her_and_keeps_the_channel():
    link = 'src_tgchan1__anna_01'
    assert d1_growth.pinned_girl(link, OK) == 'anna_01'
    assert d1_growth.pick_auto_character(1, link, OK) == 'anna_01'
    assert parse_source_payload(link) == ('tgchan1__anna_01', None)


def test_other_links_work_as_before():
    assert d1_growth.pinned_girl('char_anna_01', OK) == 'anna_01'
    assert d1_growth.pinned_girl('src_girlday_zhanna_01', OK) == 'zhanna_01'
    for payload in (None, '', 'ref_5', 'src_seo_main', 'src_tg__nobody', 'tg__anna_01'):
        assert d1_growth.pinned_girl(payload, OK) is None, payload
    assert d1_growth.pick_auto_character(1, 'src_tg__nobody', OK) in d1_growth.AUTO_POOL


def test_start_does_not_swap_her_for_the_default_heroine():
    assert 'd1_growth.pinned_girl(command.args' in MAIN

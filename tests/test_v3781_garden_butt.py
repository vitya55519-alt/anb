"""V3.78.1: the heroines of «Персиковый сад» carry the juicy round athletic butt lock in every photo prompt."""
from services import photo_service as ps


def test_garden_heroines_get_the_butt_lock_next_to_the_bust_lock():
    for cid in ('anna_01', 'milana_01', 'zlata_01', 'lexi_01'):
        line = ps.bust_lock_line(cid)
        assert 'BUTT LOCK' in line and 'bubble butt' in line and 'round' in line, cid
    assert 'BUST LOCK' in ps.bust_lock_line('zlata_01')


def test_constructor_builds_do_not_get_it():
    assert ps.garden_butt_line('custom_123_abc') == ''
    assert ps.garden_butt_line('') == ''

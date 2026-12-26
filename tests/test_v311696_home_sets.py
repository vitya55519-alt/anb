"""V3.116.96 (owner sent a picture: «вот пример домашней одежды»): a sleeveless high-neck crop top,
snug knit shorts and white ankle socks are how she looks at home."""
from data import scene_outfits as SO
from services import photo_service as ps
from services import scene_variety as sv


def test_home_sofa_card_shows_the_set_and_keeps_the_sweater_on_a_later_level():
    for step, title in ((1, 'Серый топ и шортики'), (SO.look_step(None), 'Белый топ и шортики')):
        en, name = SO.level_look('home_sofa', step)
        assert name == title and 'crew-neck' in en and 'stretch-knit shorts' in en and 'ankle socks' in en
    assert SO.level_look('home_sofa', 5)[1] == 'Свитер с плеча и шорты'


def test_home_sets_are_in_every_level_and_keep_their_own_colour():
    for level in range(1, 7):
        assert set(ps.HOME_SETS) <= set(ps._wardrobe_pool('home', level, 'winter'))
    assert set(ps.HOME_SETS) <= ps._ANY_LEVEL_POOLS          # no «in a navy color» on top of grey


def test_grown_up_exclusive_wardrobe_is_untouched():
    pool = ps._wardrobe_pool('home', 1, 'winter', character_id='zhanna_01')
    assert not set(ps.HOME_SETS) & set(pool)


def test_socks_stay_on_the_sofa_and_come_off_in_bed():
    look = ps.HOME_SETS[0]
    assert sv.lock_footwear(look, 'home') == look
    in_bed = sv.lock_footwear(look, 'morning')
    assert 'socks,' not in in_bed and 'ankle socks' not in in_bed and 'barefoot' in in_bed

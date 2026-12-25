"""V3.116.78 (owner: «при генерации готовое фото в зале у всех одинаковая одежда и цвет»): the built outfit had no
colour, so the image model painted the same one on every girl."""
import random

from services import scene_variety as sv


def test_every_built_sport_and_street_look_names_a_colour():
    for tag, scene in ((sv.TAG_SPORT, 'gym'), (sv.TAG_CASUAL, 'park'), (sv.TAG_WATER, 'beach'), (sv.TAG_EVENING, 'club')):
        for i in range(30):
            look = sv.build_outfit(scene, tag, 0, f'g{i}', rng=random.Random(i))
            assert any(c in look for c in sv._COLORS + ['red', 'blue', 'pink']), look
            assert not look.startswith(('a a', 'a e', 'a o', 'an b')), look


def test_gym_colours_do_not_repeat_shot_after_shot():
    rng = random.Random(1)
    looks = [sv.build_outfit('gym', sv.TAG_SPORT, 7, 'colour_girl', rng=rng) for _ in range(6)]
    colours = [next(c for c in sorted(sv._COLORS, key=len, reverse=True) if c in look) for look in looks]
    assert len(set(colours)) == 6, looks


def test_gym_scene_does_not_force_leggings_on_everyone():
    from services import photo_service as ps
    assert 'leggings' not in ps.SCENES['gym']

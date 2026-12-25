"""V3.116.78 (owner: «В лесу кровать, ты тогда все промпты проверь»): a frame uses only what its place has."""
import random
import re

import pytest

from services import photo_builder as pb
from services import photo_service as ps
from services import place_fit, pov_photo, rear_poses, scene_variety, spicy_confidence, wardrobe180

FOREST = 'a narrow trail in a pine forest, tall trees and moss'
BED = re.compile(r'\b(?:bed|beds|bedroom|pillows?|duvet|sheets|sofa|couch)\b', re.I)


def _pose_lines(prompt: str) -> str:
    return '\n'.join(line for line in prompt.split('\n') if line.startswith(('POSE', 'CAMERA', 'THEME')))


@pytest.mark.parametrize('pose', ['lying on her stomach across the bed', 'sitting on the sofa', 'leaning against the pillows',
                                  'sitting at a table with a mug', 'standing by the window'])
def test_a_forest_has_no_furniture(pose):
    assert not place_fit.fits(pose, FOREST)


def test_car_shower_and_bath_have_positions_of_their_own():
    for place, kind in (('the front seat of a luxury car', 'car'), ('inside a glass walk-in shower', 'shower'),
                        ('lying in a bubble bath', 'bath')):
        assert place_fit.kind(place) == kind
        assert place_fit.fit_poses(['lying on the bed'], place) == place_fit._OWN_POSES[kind]


def test_rear_shot_reads_the_place_lines_not_the_boilerplate():
    prompt = (f'ADULT: nude is allowed, a warm personal boudoir mood.\nTIME SETTING: cozy bedroom or hotel mood.\n'
              f'SCENE: {FOREST}.')
    for _name, words in rear_poses.rear_pool(prompt):
        assert not BED.search(words), words


def test_scene_poses_and_slot_notes_fit_the_trail():
    for i in range(60):
        rng = random.Random(i)
        assert place_fit.fits(scene_variety.pick_pose('forest_walk', i, 'c', rng=rng, place=FOREST), FOREST)


@pytest.mark.parametrize('scene', sorted(ps.SCENES))
def test_no_bed_pose_where_there_is_no_bed(scene, monkeypatch):
    monkeypatch.setattr(spicy_confidence, 'current_level', lambda *a, **k: 10)
    monkeypatch.setattr(ps, 'get_relationship_level', lambda *a, **k: 6)
    for shot in range(3):
        random.seed(shot)
        request = ps._resolve_request(311678, ps.PhotoRequest(scene=scene, time_of_day='bright natural daytime light'),
                                      character_id='sabina_01')
        prompt = ps._build_prompt(request, shot, seedream=True, relationship_level=6, character_id='sabina_01')
        place = place_fit.place_of(prompt)
        if not place_fit.has_bed(place):
            assert not re.search(r'\b(?:on|across) the bed\b|\bedge of the bed\b', _pose_lines(prompt)), (place, prompt)


def test_world_background_takes_the_pillows_away():
    world = 'WORLD PLACE (the only background of this photo): a secluded clearing by a forest stream in daylight.\n'
    out = place_fit.fit_world_frame(world + 'POSE: reclining against pillows, natural for this place — one place.\n'
                                    'THEME: kneeling on a messy bed, warm bedroom light.')
    assert not BED.search(out), out
    kept = place_fit.fit_world_frame(world + 'POSE NOTE: standing with one hand on her hip. Use exactly this posture.')
    assert 'POSE NOTE: standing with one hand on her hip. Use exactly this posture.' in kept


def test_his_seat_pose_sits_on_what_is_there():
    seats = {i: pb.seat_pose(prompt) for i, _title, prompt in pb.LOCATIONS}
    assert 'bed' in seats['bedroom']
    assert not any('bed' in words for key, words in seats.items() if key != 'bedroom'), seats
    assert 'car seat' in seats['car']


def test_dark_clock_takes_the_sun_off_a_scene_card():
    text = 'PHOTO SCENE (x): a forest trail, sunbeams through the trees. Outdoors, open sky light.\nTIME OF DAY: late night.'
    out = wardrobe180.match_time(text, 'forest_walk')
    assert 'sunbeams' not in out and 'open sky light' not in out, out


def test_a_sweater_over_a_bralette_is_not_underwear():
    assert not wardrobe180.shows_underwear('a cream off-shoulder sweater over a lace bralette and green leggings')
    assert wardrobe180.shows_underwear('a black lace bra and panties')


@pytest.mark.parametrize('russian', ['дома', 'у окна', 'на улице', 'в городе', 'магазин', 'парк', 'ресторан', 'набережная',
                                     'бар', 'дома / в спальне', 'где-то ещё'])
def test_her_day_reaches_the_engine_in_english(russian):
    assert not re.search(r'[а-яё]', ps.day_place(russian), re.I)


def test_story_photo_keeps_its_dress(monkeypatch):
    monkeypatch.setattr(spicy_confidence, 'current_level', lambda *a, **k: 10)
    monkeypatch.setattr(ps, 'get_relationship_level', lambda *a, **k: 9)
    request = ps.PhotoRequest(customized=True, story_frame=True, scene='evening', clothing='a white wedding dress',
                              location='a wedding hall with flowers')
    request = ps._resolve_request(311678, request, character_id='sabina_01')
    prompt = ps._build_prompt(request, 0, seedream=True, relationship_level=9, character_id='sabina_01')
    assert 'white wedding dress' in prompt
    assert not re.search(r'silk robe|bikini|lingerie set IS the outfit', prompt), prompt


def test_pov_act_in_a_hayloft_has_no_bed():
    scene = {'act': 'she rides him on the bed, both hands gripping the pillow, cheek on the pillow', 'place': 'a hayloft'}
    out = pov_photo.build_act_prompt('WORLD PLACE: a wooden hayloft full of hay.', scene=scene, world_place='a hayloft')
    assert not re.search(r'on the bed|pillow', out.split('\nAvoid')[0]), out


def _new(pool, *words):
    return [p for p in pool if any(w in p for w in words)]


def test_new_home_poses_stay_at_home():
    """Owner's screenshots («вот сколько поз»): rug, stool, pool and floor poses appear only where those things are."""
    from services import private_photo_service as pps
    pools = tuple(ps.SPICY_POSE_POOL) + tuple(ps.PRIVATE_POSE_POOL) + tuple(pps.PRIVATE_POSE_POOL)
    new = _new(pools, 'soft rug', 'low stool', 'edge of the pool', 'on the floor')
    assert len(new) >= 8
    assert not [p for p in new if place_fit.fits(p, 'a forest trail')]
    assert not [p for p in place_fit.fit_poses(pools, 'her living room at home') if 'edge of the pool' in p]
    assert [p for p in place_fit.fit_poses(pools, 'by the hotel pool') if 'edge of the pool' in p]
    assert {'rug', 'rug_side'} <= {t for t, _ in rear_poses.rear_pool('SCENE: her bedroom at home.')}
    for place in ('a forest trail', 'a city park', 'a cosy cafe', 'the gym'):
        assert not {'rug', 'rug_side'} & {t for t, _ in rear_poses.rear_pool(f'SCENE: {place}.')}, place
    assert 'arms_wall' not in {t for t, _ in rear_poses.rear_pool('SCENE: a forest trail.')}

"""V3.116.79 (владелец: «Селфи в зеркале добавь»): в зеркале она снимает себя сама — телефон в одной руке,
вторая свободна. Это единственный кадр с телефоном: все остальные остаются «со стороны»."""
import random
import re
from dataclasses import replace

import services.my_world as my_world
import services.photo_builder as pb
import services.photo_service as ps
import services.private_photo_service as pps
from services.seedream_prompt import camera_free

MARK = ps.MIRROR_SELFIE_MARK
_PHONE = re.compile(r'\bphone\b', re.I)


def _build(request, level=3, shot=0):
    return ps._build_prompt(request, shot, seedream=True, relationship_level=level, character_id='anna_01')


def _sent(prompt):
    """What the private engine finally receives."""
    return pps._fit_spicy_prompt(camera_free(ps.no_phone_frame(prompt)))


def _mirror_line(prompt):
    lines = [line for line in prompt.split('\n') if line.startswith(MARK)]
    assert len(lines) == 1, prompt
    return lines[0]


def _assert_one_phone_two_hands(prompt):
    line = _mirror_line(prompt)
    assert 'one hand holds one black phone' in line and 'her other hand ' in line
    assert 'Two arms, two hands, one phone.' in line and 'face is seen clearly above it' in line
    assert 'VIEWPOINT:' not in prompt and 'SINGLE BODY POSITION:' not in prompt and 'POSE NOTE:' not in prompt
    assert not re.search(r'both (?:of )?(?:her )?hands (?:are )?(?:free|empty)', prompt, re.I)
    # nobody else in the prompt speaks of a second device
    others = [ln for ln in prompt.split('\n') if _PHONE.search(ln) and not ln.startswith((MARK, 'HANDS:'))]
    assert not others, others


def test_asking_for_a_mirror_photo_gives_a_mirror_selfie():
    for text in ('сфоткайся в зеркале', 'пришли селфи в зеркале', 'send me a mirror photo'):
        request = ps.parse_photo_request(text)
        assert request.mirror_selfie, text
        prompt = _build(request)
        _assert_one_phone_two_hands(prompt)
        _assert_one_phone_two_hands(_sent(prompt))


def test_every_pose_of_the_free_hand_is_one_hand():
    assert len(ps.MIRROR_SELFIE_POSES) == len(set(ps.MIRROR_SELFIE_POSES)) >= 6
    for pose in ps.MIRROR_SELFIE_POSES:
        assert not re.search(r'\bboth\b|\bhands\b|\bphone\b', pose), pose


def test_shots_of_one_set_move_the_free_hand():
    request = ps.PhotoRequest(scene='mirror', mirror_selfie=True, pose_rotation=('a', 'b', 'c'))
    hands = {_mirror_line(_build(request, shot=i)).split('her other hand ')[1] for i in range(3)}
    assert len(hands) == 3


def test_level_up_mirror_story_keeps_the_phone_and_a_calm_hand():
    request = ps.PhotoRequest(scene='selfie', location='her bedroom', clothing='a black silk robe',
                              angle='mirror selfie by the bed, her whole face in frame',
                              customized=True, story_frame=True)
    line = _mirror_line(_build(request, level=6))
    assert ps.MIRROR_SELFIE_POSES[0] in line


def test_other_frames_stay_without_a_phone():
    for text in ('сделай селфи', 'фото в кафе', 'пришли фото в зеркале сзади'):
        request = ps.parse_photo_request(text)
        assert not request.mirror_selfie, text
    for scene in ('selfie', 'cafe', 'car', 'lingerie'):
        random.seed(1)
        prompt = _build(ps.PhotoRequest(scene=scene), level=6)
        assert MARK not in prompt and ps.NO_PHONE_LOCK in prompt, scene


def test_two_women_and_worlds_without_phones_get_no_mirror_selfie():
    request = ps.parse_photo_request('сфоткайся в зеркале')
    assert MARK not in _build(replace(request, with_guest='kamila_01'))
    for world_id in ('medieval', 'victorian', 'vikings'):
        token = my_world.WORLD_CTX.set({'world_id': world_id})
        try:
            prompt = _build(request)
        finally:
            my_world.WORLD_CTX.reset(token)
        assert MARK not in prompt and ps.NO_PHONE_LOCK in prompt, world_id


def test_builder_offers_the_pose_only_where_phones_exist():
    ids = [p[0] for p in pb.poses(None)]
    assert 'mirror_selfie' in ids and ids[0] == 'random'
    for world_id in ('victorian', 'vikings'):
        assert 'mirror_selfie' not in [p[0] for p in pb.poses({'world_id': world_id})], world_id
    outfit = pb.outfits(None, 'anna_01')[0]['id']
    spec = pb.compose(None, 'anna_01', 3, False, 'mirror', outfit, 'mirror_selfie')
    assert spec['pose'] == 'mirror selfie in front of a tall mirror'
    for seed in range(60):
        random.seed(seed)
        assert 'selfie' not in pb.compose(None, 'anna_01', 3, False, 'mirror', outfit, 'random')['pose']

"""V3.95.0: «Наедине» — pose and camera steps, 36 lingerie sets, the hairstyle changes per request."""
from pathlib import Path

from services import photo_service as ps
from services import private_photo_service as pp

INDEX = Path('webapp/index.html').read_text(encoding='utf-8')
MAIN = Path('main.py').read_text(encoding='utf-8')


def test_lists_are_big_and_unique():
    ling = pp.PRIVATE_PHOTO_CATEGORIES['lingerie']['types']
    assert len(ling) >= 36 and len({t['id'] for t in ling}) == len(ling)
    assert len(pp.HOT_POSES) >= 15 and len(pp.HOT_ANGLES) >= 12
    ids = {p['id'] for p in pp.HOT_POSES}
    assert {'stand', 'bend', 'lie_back', 'sit'} <= ids
    assert {'top', 'low', 'side'} <= {a['id'] for a in pp.HOT_ANGLES}
    assert len(ps.HAIRSTYLE_POOL) >= 40


def test_picked_pose_and_angle_reach_the_prompt():
    req = pp.PrivatePhotoRequest(category='lingerie', type_id='babydoll', location_id='bedroom', mood_id='sensual',
                                 character_id='angelina_01', pose_id='bend', angle_id='low')
    prompt = pp.build_private_photo_prompt(req, '', use_reference=True)
    assert 'POSE (he chose it): bending forward' in prompt and 'CAMERA (he chose it): low angle' in prompt
    assert 'sheer chiffon babydoll' in prompt and 'HAIRSTYLE:' in prompt and 'BRA:' not in prompt


def test_hairstyle_does_not_repeat_back_to_back():
    style = ps._photo_style('angelina_01')
    picks = [ps._ordinary_hairstyle('angelina_01', style) for _ in range(6)]
    assert len(set(picks)) == 6


def test_wizard_and_api_wiring():
    assert "hotGridStep(R('Поза')" in INDEX and "hotGridStep(R('Ракурс')" in INDEX
    assert "_hotSel.pose || '', _hotSel.angle || ''" in INDEX
    assert "pose_id = parts[5]" in MAIN and "'poses': poses, 'angles': angles," in MAIN
    assert 'series or wish or pose_id or angle_id' in MAIN

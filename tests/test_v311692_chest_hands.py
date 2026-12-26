"""V3.116.92 — «Грудь» без третьей руки (владелец: «нажал на грудь», на кадре три руки).
V3.116.93 — a hand job in the crop still drew three; the «Грудь» edits have her arms behind her back now."""
import random
import re

from services import photo_service as ps
from services import private_photo_service as pps
from services import undress_stages as u
from services.seedream_prompt import finalize


def _sent(prompt: str) -> str:
    """What the engine receives: the same steps as private_photo_service._spicyapi_render."""
    return pps._fit_spicy_prompt(ps.no_phone_frame(finalize(prompt)))


def test_every_chest_job_stays_inside_a_chest_crop():
    for pool in u.CHEST_HANDS.values():
        for pose in pool:
            assert not re.search(r'hair|her head|face|thigh|hips', pose), pose
    line = u.chest_hands(rng=random.Random(1))
    assert 'these are the only hands in the picture' in line


def test_close_up_lock_has_no_distance_and_no_empty_hands():
    for kind in ('chest', 'butt'):
        for seed in range(6):
            out = _sent(u.closeup_prompt(kind, location='city park', explicit=True, rng=random.Random(seed)))
            assert out.startswith('EDIT THE REFERENCE'), out[:120]
            assert ps.KEEP_FRAME_LOCK in out and ps.NO_PHONE_LOCK not in out
            assert 'two metres in front' not in out and 'hands are empty' not in out
            assert ps.no_phone_frame(out) == out


def test_undress_under_the_close_up_keeps_the_lock():
    out = _sent(u.zone_prompt('chest', 1, location='bedroom', rng=random.Random(2)))
    assert ps.KEEP_FRAME_LOCK in out and 'hands are empty' not in out
    assert not [l for l in out.split('\n') if l.startswith('HANDS:')]


def test_an_ordinary_frame_keeps_the_old_lock():
    out = ps.no_phone_frame('PHOTO SCENE: she stands in the park.')
    assert ps.NO_PHONE_LOCK in out and ps.KEEP_FRAME_LOCK not in out

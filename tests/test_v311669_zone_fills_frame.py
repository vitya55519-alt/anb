"""V3.116.69 (owner): «Грудь» / «Попа» — the zone is the main subject, zoomed in, much bigger in the frame."""
import random

from services import undress_stages as u


def _positive(p):
    return p.split('\nAvoid')[0]


def test_framing_leads_and_the_zone_fills_the_frame():
    for kind, zone in (('chest', 'bust and cleavage'), ('butt', 'buttocks and hips')):
        for kw in ({}, {'explicit': True}, {'nude': True}, {'mood': 'angry'}):
            p = u.closeup_prompt(kind, location='a cafe', rng=random.Random(2), **kw)
            assert p.startswith('EDIT THE REFERENCE PHOTO')         # seedream_prompt / pov_photo key on it
            first = p.split('\n')[1]
            assert first.startswith('CLOSE-UP FRAME:'), (kind, kw)
            assert f'Her {zone} are the main subject' in first and 'three quarters of the frame' in first
            assert 'zoomed in several times' in first and 'nearest to the lens' in first
            assert 'wide shot' in p and f"the {'buttocks' if kind == 'butt' else 'bust'} small in the frame" in p
            assert 'softly blurred behind her' in p


def test_the_face_no_longer_pulls_the_viewpoint_back():
    for kind in ('chest', 'butt'):
        p = u.closeup_prompt(kind, mood='happy', rng=random.Random(1))
        assert 'jawline clearly visible' not in p and 'cropped face' not in p
        assert u.CLOSE_GUARD in p


def test_no_full_body_trigger_and_her_body_size_is_not_touched():
    for kind in ('chest', 'butt'):
        p = u.closeup_prompt(kind, rng=random.Random(1))
        assert 'FULL-BODY FRAME' not in p                       # seedream_prompt.finalize must not widen it
        assert 'full-body' not in _positive(p) and 'full body' not in _positive(p)
        assert 'BIGGER than in the reference' not in p          # size stays «✨ Фигура»'s (body_fx)

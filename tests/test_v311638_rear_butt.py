"""V3.116.38: «попа как на скрине» — the butt ladder (1–2 a little rounder, 3 = clinic like the owner's reference,
4 a little bigger, still natural) and the rear shot: while a butt effect acts, the first photo after it changes and
then every 3rd–4th photo is a three-quarter rear view with her face over her shoulder."""
import contextvars
import random
import sys

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from models.app_models import BodyShot, User
from models.waifu_models import Base
from services import db

TG = 7311638
CID = 'zhanna_01'


@pytest.fixture
def env(monkeypatch):
    engine = create_engine('sqlite://', poolclass=StaticPool, connect_args={'check_same_thread': False})
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, expire_on_commit=False)
    original = db.SessionLocal
    from services import body_fx  # noqa: F401
    for name, module in list(sys.modules.items()):
        if name.startswith('services.') and getattr(module, 'SessionLocal', None) is original:
            monkeypatch.setattr(module, 'SessionLocal', sessions)
    monkeypatch.setattr(body_fx, 'SessionLocal', sessions)
    monkeypatch.setattr(db, 'SessionLocal', sessions)
    monkeypatch.setattr(db, 'engine', engine)
    with sessions() as s:
        s.add(User(telegram_id=str(TG), photo_credits=0, bonus_peaches=5000))
        s.commit()
    return sessions


PLAIN = ('Photo of the same woman.\nOUTFIT: she wears tight light-wash jeans, a black crop top and white sneakers.\n'
         'Avoid: blur')


def _in_ctx(fn):
    return contextvars.copy_context().run(fn)


# ── wording ─────────────────────────────────────────────────────────────

def test_butt_ladder_is_natural_and_grows():
    from services import body_fx as B
    en, ru = B.STEP_EN['butt'], B.STEP_RU['butt']
    assert set(en) == set(ru) == {1, 2, 3, 4}
    for lv, line in en.items():
        low = line.lower()
        for bad in ('huge', 'enormous', 'dramatically', 'not inflated', 'not a cartoon'):
            assert bad not in low, (lv, bad)
    assert 'a little rounder' in en[1] and 'rounder and higher' in en[2]
    assert 'bubble butt' in en[3] and 'natural, real and believable' in en[3] and 'narrow waist into wide hips' in en[3]
    assert 'a little bigger still' in en[4] and 'natural, real and believable' in en[4]
    assert ru[1] == 'попа чуть круглее и выше' and 'клиники' in ru[3] and 'ещё чуть больше' in ru[4]


# ── rhythm ──────────────────────────────────────────────────────────────

def test_rear_rhythm_first_after_purchase_then_every_sixth_to_eighth(env):
    from services import body_fx as B
    B.give(TG, 'clinic_butt')
    B.use(TG, CID, 'clinic_butt')

    def run():
        assert B.activate(TG, CID, None)['steps'] == {'butt': 3}
        rng = random.Random(7)
        seq = [B.rear_pick(PLAIN, rng) for _ in range(30)]
        assert seq[0] is True                                   # the first photo after the clinic shows it
        rears = [i for i, r in enumerate(seq) if r]
        gaps = [b - a for a, b in zip(rears, rears[1:])]
        assert gaps and all(g in (6, 7, 8) for g in gaps), seq  # V3.116.49: 5–7 ordinary photos between rear ones
        with env() as s:
            row = s.get(BodyShot, (TG, CID))
            assert row.sig.startswith('3:') and row.gap in B.REAR_GAP and row.rear_at is not None
        # a new butt effect changes the signature -> the very next photo is a rear one again
        B.give(TG, 'push_shorts')
        B.use(TG, CID, 'push_shorts')
        B.activate(TG, CID, None)
        assert B.rear_pick(PLAIN, rng) is True
        return True

    assert _in_ctx(run)


def test_no_rear_without_a_butt_effect_or_on_special_frames(env, monkeypatch):
    from services import body_fx as B, pov_photo

    def no_fx():
        B.activate(TG, CID, None)
        return [B.rear_pick(PLAIN) for _ in range(5)]

    assert _in_ctx(no_fx) == [False] * 5

    B.give(TG, 'clinic_butt')
    B.use(TG, CID, 'clinic_butt')

    def special():
        B.activate(TG, CID, None)
        out = []
        for mark in ('EDIT THE REFERENCE image: keep her', 'TWO WOMEN IN FRAME: both', 'UNDRESS REVEAL: she',
                     'REAR VIEW FRAME (overrides): already'):
            out.append(B.rear_pick(mark + '\n' + PLAIN))
        tok = pov_photo.POV.set({'kind': 'pov'})
        try:
            out.append(B.rear_pick(PLAIN))
        finally:
            pov_photo.POV.reset(tok)
        with env() as s:
            assert s.get(BodyShot, (TG, CID)) is None           # skipped frames do not count
        out.append(B.rear_pick(PLAIN))                          # and the first real one is the rear shot
        return out

    assert _in_ctx(special) == [False] * 5 + [True]


def test_no_context_no_rear():
    from services import body_fx as B
    assert _in_ctx(lambda: B.rear_pick(PLAIN)) is False


# ── the frame ───────────────────────────────────────────────────────────

FRONT = '\n'.join([
    'PHOTO SCENE (overrides every other place, clothing and pose line): POSE: kneeling on the bed, facing the camera; '
    'soft smile. OUTFIT: she wears tight jeans. LOCATION: warm home kitchen.',
    'CAMERA/POSE: waist-up framing, she stands in front of the counter.',
    'POSE NOTE: hands on her chest.',
    'POSE: leaning forward towards the lens.',
    'CAMERA: waist-up framing',
    'VIEWPOINT: a third-person photo of her, seen from about two metres in front of her at chest height.',
    'BODY CHANGE (now part of her BODY IDENTITY): her butt is clearly BIGGER.',
    'Avoid: blur',
])


def test_rear_apply_replaces_every_front_camera_line():
    from services import body_fx as B
    out = B.rear_apply(FRONT, random.Random(1))
    lines = out.split('\n')
    assert lines[0].startswith('REAR VIEW FRAME (overrides every other camera, framing and pose line)')
    assert 'a rear view of her' in lines[0] and 'POSITION: ' in lines[0] and 'looks back' in lines[0]
    assert any(p in lines[0] for p in B.REAR_POSES)
    for gone in ('CAMERA/POSE:', 'POSE NOTE:', 'POSE: leaning', 'CAMERA: waist-up', 'kneeling', 'in front of her'):
        assert gone not in out, gone
    head = next(l for l in lines if l.startswith('PHOTO SCENE ('))
    assert 'OUTFIT: she wears tight jeans.' in head and 'LOCATION: warm home kitchen.' in head
    assert B.REAR_NO_PHONE in lines and 'BODY CHANGE (' in out and out.endswith('Avoid: blur')
    assert B.rear_apply(out) == out                             # idempotent
    builder = ('PHOTO BUILDER (he chose it): LOCATION: a beach bar. OUTFIT: a red bikini. POSE: sitting on a stool '
               'facing the lens.\nAvoid: x')
    ob = B.rear_apply(builder, random.Random(2))
    assert 'sitting on a stool' not in ob and 'OUTFIT: a red bikini.' in ob and 'LOCATION: a beach bar.' in ob


def test_finalize_does_not_crop_the_rear_frame(env):
    from services import body_fx as B, seedream_prompt as sp
    B.give(TG, 'clinic_butt')
    B.use(TG, CID, 'clinic_butt')
    src = ('CAMERA/POSE: waist-up framing, she stands at the bar.\n'
           'OUTFIT: she wears tight light-wash jeans and white sneakers.\n'
           'BODY IDENTITY: an hourglass body.\nAvoid: blur')

    def run():
        B.activate(TG, CID, None)
        first, second = sp.finalize(src), sp.finalize(src)
        return first, second

    first, second = _in_ctx(run)
    assert first.startswith('REAR VIEW FRAME') and 'white sneakers' in first and 'waist-up' not in first
    assert 'BODY CHANGE (' in first and B.STEP_EN['butt'][3] in first
    assert 'REAR VIEW FRAME' not in second and 'white sneakers' not in second   # an ordinary photo stays waist-up


def test_no_phone_frame_keeps_the_rear_lock():
    from services import body_fx as B, photo_service as ps
    rear = B.rear_apply(FRONT, random.Random(3))
    out = ps.no_phone_frame(rear)
    assert B.REAR_NO_PHONE in out and ps.NO_PHONE_LOCK not in out
    assert ps.no_phone_frame(out) == out
    bare = B.rear_apply(FRONT.replace(FRONT.split('\n')[5] + '\n', ''), random.Random(3))
    assert B.REAR_NO_PHONE not in bare
    out2 = ps.no_phone_frame(bare)
    assert out2.count(B.REAR_NO_PHONE) == 1 and ps.NO_PHONE_LOCK not in out2
    assert out2.split('\n')[0].startswith('REAR VIEW FRAME') and out2.split('\n')[1] == B.REAR_NO_PHONE
    assert ps.NO_PHONE_LOCK in ps.no_phone_frame(FRONT.replace(FRONT.split('\n')[5] + '\n', ''))


def test_spicy_trim_never_drops_the_rear_frame():
    from services import body_fx as B, private_photo_service as pps
    assert 'REAR VIEW FRAME' in pps._SPICY_NEVER_TRIM
    rear = B.rear_apply(FRONT, random.Random(4)) + '\n' + '\n'.join(f'DETAIL {i}: ' + 'x' * 300 for i in range(20))
    fit = pps._fit_spicy_prompt(rear, 1500)
    assert 'REAR VIEW FRAME (' in fit

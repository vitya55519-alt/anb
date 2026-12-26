"""V3.116.93 — «Рук сколько?»: three hands on «Грудь» again. The reference's hanging arm stayed and the hand job drew
two more; the prompt also named hands about thirty times (most of them in «Avoid:», which the engine reads as text).
The «Грудь» edits now take both arms behind her back and the prompt sent to the engine names no hand at all."""
import random
import re

import main
from services import body_fx
from services import photo_service as ps
from services import private_photo_service as pps
from services import undress_stages as u
from services.seedream_prompt import finalize

HAND = re.compile(r'(?i)\b(?:hands?|fingers?|fingertips|wrists?|forearms?|palms?)\b')


def _sent(prompt: str) -> str:
    """What the engine receives: the same steps as private_photo_service._spicyapi_render."""
    return pps._fit_spicy_prompt(ps.no_phone_frame(finalize(prompt)))


def _chest_frames(seed: int, mood):
    rng = random.Random(seed)
    for nude in (False, True):
        yield u.closeup_prompt('chest', location='city park', explicit=bool(seed % 2), nude=nude, mood=mood, rng=rng)
    for stage in (1, 2):
        p = u.zone_prompt('chest', stage, location='city park', outfit='a pink floral dress', mood=mood, rng=rng)
        yield p
        yield u.move_indoors(p)


def test_no_chest_frame_names_a_hand():
    for seed in range(12):
        for mood in (None, 'happy', 'neutral', 'aroused', 'offended', 'angry'):
            for prompt in _chest_frames(seed, mood):
                out = _sent(body_fx.keep_as_framed(1, 'karina_01', prompt))
                assert not HAND.search(out), (seed, mood, HAND.findall(out))
                assert 'two arms only' not in out
                arms = [l for l in out.split('\n') if l.startswith('ARMS BACK:')]
                assert len(arms) == 1 and 'behind her back' in arms[0], out


def test_the_arms_line_survives_the_length_cap():
    out = pps._fit_spicy_prompt(finalize(u.closeup_prompt('chest', location='city park', rng=random.Random(4))),
                                limit=900)
    assert u.arms_back(pose=u.CHEST_ARMS[0]).split(',')[0] in out


def test_butt_frames_keep_their_hands():
    out = _sent(u.closeup_prompt('butt', location='city park', rng=random.Random(4)))
    assert 'HANDS:' in out and 'two arms only' in out and 'ARMS BACK' not in out


def test_the_secret_line_adds_no_hands_to_a_chest_frame():
    full = main.UNDRESS_SECRET_NO_FINGER.format(who='husband')
    kept = full.split(' Both her hands')[0]
    assert kept != full and 'SECRET MOMENT' in kept and not HAND.search(kept)
    src = (main.__file__ and open(main.__file__, encoding='utf-8').read())
    assert "_extra = _extra.split(' Both her hands')[0]" in src

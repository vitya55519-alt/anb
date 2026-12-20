"""V3.116.41 (owner: «Все фото сзади сделай разные позиции», a screenshot of the same standing over-the-shoulder rear
shot again): every photo from behind — the auto rear shot, the «Попа» close-up and the strip game's butt final —
takes its own position, names what both hands do, and does not repeat within her last few rear photos."""
import contextvars
import random
import re

from services import body_fx as B
from services import rear_poses as rp
from services import strip_game as sg
from services import undress_stages as us

FRONT = '\n'.join(['PHOTO SCENE (x): POSE: kneeling. OUTFIT: tight jeans. LOCATION: office at night.',
                   'VIEWPOINT: a third-person photo of her, seen from about two metres in front of her at chest height.',
                   'HANDS: both hands are fully inside the frame', 'Avoid: blur'])
BOTH = re.compile(r'both (?:arms|hands|palms|forearms|thumbs)|one (?:hand|palm)\b.*\bthe other')


def test_every_position_says_what_both_hands_do_and_keeps_her_face():
    tags = set()
    for tag, text in rp.ANY + rp.BED:
        assert tag not in tags
        tags.add(tag)
        assert BOTH.search(text), tag
        assert 'over her shoulder' in text or 'profile' in text or 'face turned' in text, tag
    for tag, body, hands in rp.CLOSE:
        assert BOTH.search(hands), tag
        assert 'turned away' not in body               # the close-up line already says it
    for tag, act in rp.GAME:
        assert BOTH.search(act), tag
    assert len(rp.ANY) >= 10 and len(rp.CLOSE) >= 8 and len(rp.GAME) >= 4


def test_bed_positions_only_in_a_bedroom():
    assert rp.rear_pool('LOCATION: office at night.') == rp.ANY
    assert rp.rear_pool('LOCATION: her bedroom, warm lamp.') == rp.ANY + rp.BED
    assert rp.rear_pool('she lies in bed') == rp.ANY + rp.BED
    assert 'thumbs' not in {p[0] for p in rp.close_pool(nude=True)}
    assert 'thumbs' in {p[0] for p in rp.close_pool(nude=False)}


def test_no_repeat_within_her_last_four():
    key = ('t', 1)
    rp._LAST.pop(key, None)
    seq = [rp.pick(rp.ANY, key=key, rng=random.Random(i))[0] for i in range(40)]
    for i in range(len(seq)):
        assert seq[i] not in seq[max(0, i - rp.KEEP):i], (i, seq)
    rp._LAST.pop(key, None)


def test_auto_rear_shot_changes_position_every_time():
    def run():
        B._ACTIVE.set((7311641, 'anna_01'))
        rp._LAST.pop((7311641, 'anna_01', 'rear'), None)
        return [B.rear_apply(FRONT) for _ in range(6)]
    outs = contextvars.copy_context().run(run)
    poses = [o.split('POSITION: ', 1)[1].split('. Her face', 1)[0] for o in outs]
    for i in range(len(poses)):
        assert poses[i] in B.REAR_POSES
        assert poses[i] not in poses[max(0, i - rp.KEEP):i]
    for o in outs:
        assert o.startswith('REAR VIEW FRAME') and B.REAR_NO_PHONE in o and 'kneeling' not in o
        assert 'HANDS: both hands do exactly what the pose says' in o and o.count('\nHANDS:') == 1


def test_butt_closeup_takes_a_position_and_a_hands_line():
    rp._LAST.pop((1, 'zhanna_01', 'close'), None)
    seen = []
    for i in range(4):
        out = us.closeup_prompt('butt', location='office', outfit='a black pencil skirt', who=(1, 'zhanna_01'),
                                rng=random.Random(i))
        body = next(p for p in rp.CLOSE if p[1] in out)
        seen.append(body[0])
        assert f'turned away, {body[1]},' in out
        assert rp.hands_line(body[2]) in out and len(re.findall(r'^HANDS:', out, re.M)) == 1
        assert 'no bare breasts' in out
    assert len(set(seen)) == 4
    nude = us.closeup_prompt('butt', nude=True, rng=random.Random(3))
    assert 'waistband' not in nude.split('Avoid')[0]
    chest = us.closeup_prompt('chest', rng=random.Random(3))
    assert not any(p[1] in chest for p in rp.CLOSE)


def test_strip_game_butt_final_varies():
    b = {'look': 0}
    acts = set()
    for i in range(30):
        out = sg.stage_prompt(2, b, 'butt', 'top', rng=random.Random(i))
        assert out.startswith('REAR VIEW FRAME') and 'pulled down' in out and 'looking back over her shoulder' in out
        acts.add(next(a for t, a in rp.GAME if a in out))
    assert len(acts) == len(rp.GAME)

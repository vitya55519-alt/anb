from services import seedream_prompt as sp


def test_finalize_adds_hands_rule_once_and_negative():
    out = sp.finalize('Photo of a woman leaning on a window, one arm raised.\nFACE LOCK: same face.')
    assert out.count('HANDS: both hands are fully inside the frame') == 1
    assert sp.finalize(out).count('HANDS: both hands are fully inside the frame') == 1
    assert 'not cut by the image edge' in out
    neg = out.split('Avoid:')[-1]
    for w in ('cropped hand', 'hand cut off by the frame edge', 'hand growing out of the hip', 'hand without wrist'):
        assert w in neg


def test_undress_edit_keeps_hands_in_frame():
    from services import undress_stages as u
    assert 'no hand cut by the frame edge' in u.NO_LIMBS

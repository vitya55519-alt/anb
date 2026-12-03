"""V3.73.2: the mood block of the dialogue system prompt, one per state."""
from services import mood_service as mood

KEY = {
    'aroused': 'дразнящий', 'happy': 'встречные', 'calm': 'без перекосов',
    'offended': 'короткие сухие', 'angry': 'жёстко',
}


def _blk(state):
    return mood.prompt_block('anna_01', state, roleplay_ok=False)


def test_each_state_injects_its_own_block():
    for st, key in KEY.items():
        b = _blk(st)
        assert key in b, st
        assert mood.STATE_LINES[st] in b
    assert len({mood.STATE_LINES[s] for s in KEY}) == 5


def test_offended_and_angry_have_a_thaw_rule():
    for st in ('offended', 'angry'):
        b = _blk(st)
        assert 'Не зацикливайся' in b and 'извинения' in b and 'подарка' in b and 'оттай' in b
    assert 'оттай' not in mood.STATE_LINES['happy']


def test_offended_has_no_counter_questions_and_angry_rebuffs():
    assert 'без встречных вопросов' in mood.STATE_LINES['offended']
    assert 'отшивай' in mood.STATE_LINES['angry']


def test_unknown_or_missing_state_falls_back_to_neutral():
    for st in (None, '', 'weird'):
        assert mood.STATE_LINES['calm'] in _blk(st)


def test_block_stays_compact():
    for st in KEY:
        assert len(mood.STATE_LINES[st]) < 260  # ~60 tokens, no context bloat

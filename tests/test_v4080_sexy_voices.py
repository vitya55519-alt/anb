"""V3.108.0: ten sexy speech characters lead the «🎭 Характер» list; auto pick for existing girls is unchanged."""
from services import char_voice as cv


def test_sexy_voices_lead_the_list():
    ids = [o['id'] for o in cv.options()]
    assert len(ids) == 24 and len(set(ids)) == 24
    assert ids[:10] == ['v_' + k for k in cv.SEXY]
    assert len({o['emoji'] for o in cv.options()}) == 24
    for vid in cv.SEXY:
        assert '«Без цензуры»' in cv.VOICES[vid][3]
        assert cv.block(vid, 'Милана').startswith('ГОЛОС ХАРАКТЕРА — ' + cv.VOICES[vid][1])


def test_auto_voice_stays_in_the_old_fourteen():
    assert len(cv.BASE) == 14 and not set(cv.BASE) & set(cv.SEXY)
    for cid in ('milana_01', 'snezhana_01', 'rita_01', 'x'):
        assert cv.auto_voice(cid, {'personality': 'сексуальная соблазнительная'}) in cv.BASE
    assert cv.voice_id('v_dom', 'milana_01') == 'dom'

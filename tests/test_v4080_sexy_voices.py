"""V3.108.0: 22 sexy speech characters lead the «🎭 Характер» list; auto pick for existing girls is unchanged."""
from services import char_voice as cv


def test_sexy_voices_lead_the_list():
    ids = [o['id'] for o in cv.options()]
    assert len(ids) == 77 and len(set(ids)) == 77   # V3.116.3: +10, V3.116.4: +5 dirty, V3.116.5: stepmom, V3.116.18: +15
    assert ids[len(cv.VULGAR):len(cv.VULGAR) + len(cv.SEXY)] == ['v_' + k for k in cv.SEXY]
    assert len({o["emoji"] for o in cv.options()}) == 77
    for vid in cv.SEXY:
        assert '«Без цензуры»' in cv.VOICES[vid][3]
        assert cv.block(vid, 'Милана').startswith('ГОЛОС ХАРАКТЕРА — ' + cv.VOICES[vid][1])


def test_auto_voice_stays_in_the_old_fourteen():
    assert len(cv.BASE) == 14 and not set(cv.BASE) & set(cv.SEXY)
    for cid in ('milana_01', 'snezhana_01', 'rita_01', 'x'):
        assert cv.auto_voice(cid, {'personality': 'сексуальная соблазнительная'}) in cv.BASE
    assert cv.voice_id('v_dom', 'milana_01') == 'dom'


def test_vulgar_voices_come_first():
    ids = [o['id'] for o in cv.options()]
    assert ids[:len(cv.VULGAR)] == ['v_' + k for k in cv.VULGAR]
    assert len({o['emoji'] for o in cv.options()}) == len(ids)
    for vid in cv.VULGAR:
        assert '«Без цензуры»' in cv.VOICES[vid][3] and 'мат' in cv.VOICES[vid][3].split('«Без цензуры»')[1]


def test_picked_voice_replaces_card_style_and_leads_his_message():
    msgs = [{'role': 'system', 'content': 'Ты — Милана.\n\nСТИЛЬ ОБЩЕНИЯ (твой)\n- Тон: надменный\n\n'
                                          'КАК ТЫ ЗВУЧИШЬ (примеры)\nОн: привет\nМилана: добрый вечер\n\n'
                                          'ФЛИРТ И ЧУВСТВЕННОСТЬ (стиль)\nсдержанно\n\nПАМЯТЬ\nx\nГОЛОС ХАРАКТЕРА — Холодная королева'},
            {'role': 'assistant', 'content': 'ну привет'}, {'role': 'user', 'content': 'что делаешь?'}]
    out = cv.apply_pick(msgs, 'dirty', 'Милана')
    sysm = out[0]['content']
    assert 'СТИЛЬ ОБЩЕНИЯ' not in sysm and 'КАК ТЫ ЗВУЧИШЬ' not in sysm and 'ФЛИРТ' not in sysm
    assert 'ГОЛОС ХАРАКТЕРА — ' not in sysm and 'ПАМЯТЬ' in sysm and sysm.startswith('Ты — Милана.')
    assert out[-2]['content'].startswith(cv.PICK_HEAD + ': Грязный ротик]') and out[-1]['role'] == 'user'
    assert cv.apply_pick(out, 'tease')[-2]['content'].count(cv.PICK_HEAD) == 1
    assert sum(m['content'].startswith(cv.PICK_HEAD) for m in cv.apply_pick(out, 'tease')) == 1
    assert cv.picked('v_dirty') == 'dirty' and cv.picked('passionate') == '' and cv.picked(None) == ''
    assert cv.apply_pick(msgs, '') is msgs


def test_chat_service_applies_the_pick_after_the_glm_rebuild():
    import pathlib
    src = pathlib.Path(cv.__file__).resolve().parents[1].joinpath('services/chat_service.py').read_text(encoding='utf-8')
    assert src.index('_dsp.rebuild(messages') < src.index('apply_pick(messages, _voice_pick') < src.index('messages = _cap_history_tail(messages)\n    # Accept')

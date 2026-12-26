"""V3.116.95 (owner: «уломать надо проработать как с живой девушкой, чтоб было»).

The «уломай меня» arc counted any «ну давай» as a step and showed her sample lines that came back word for word.
Now each reply of his is judged, and she answers what he actually wrote.
"""
import asyncio
import os
import random
import re
from datetime import datetime, timedelta, timezone

from services import deepseek_style as ds
from services import live_chat as lc

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T0 = datetime(2026, 12, 26, 12, 0, tzinfo=timezone.utc)


def _run(turns, state=None):
    st, out = state or {}, []
    for i, (text, verdict) in enumerate(turns):
        st, n, fmt = lc.advance(st, text, T0 + timedelta(minutes=i), verdict)
        out.append((n, st['kind']))
    return st, out


def test_pushing_alone_never_wins():
    st, out = _run([('давай займёмся сексом', '')] + [('ну давай', '')] * 8)
    assert [n for n, _ in out] == [1] * 9 and 'sex' not in st['done']
    assert [k for _, k in out][:4] == ['new', 'weak', 'weak', 'annoyed']


def test_real_words_move_her_and_she_agrees():
    st, out = _run([('давай анал', '')] + [('ответ', 'yes')] * 5)
    assert [n for n, _ in out] == [1, 2, 3, 4, 5, 6] and st['done'] == ['anal']


def test_rudeness_moves_her_back_and_she_sulks_until_he_is_tender():
    st, out = _run([('давай займёмся сексом', ''), ('ответ', 'yes'), ('ответ', 'yes'), ('ты обязана', 'rude'),
                    ('ну давай', 'weak'), ('прости меня', 'yes'), ('ответ', 'yes')])
    assert out[3] == (2, 'rude') and out[4] == (2, 'sulk')
    assert out[5] == (2, 'thaw')                        # forgiven, not yet a step
    assert out[6] == (3, 'yes') and not st['sulk']
    assert 'обиделась' in lc.note(2, 'sex', kind='rude') and 'СОМНЕНИЯ' not in lc.note(2, 'sex', kind='rude')


def test_another_topic_waits_and_a_stop_from_the_judge_closes_it():
    st, out = _run([('давай анал', ''), ('что ты ела на обед', 'other'), ('расскажи про работу', '')])
    assert out[1] == (0, 'wait') and out[2] == (0, 'wait') and st['active'] == 'anal' and st['n'] == 1
    st, n, fmt = lc.advance(st, 'давай анал, я передумал', T0 + timedelta(minutes=5), 'stop')
    assert n == -1 and fmt == 'anal' and not st['active']


def test_tender_words_count_without_the_model():
    assert lc._verdict('не тороплю тебя, всё только если сама захочешь') == 'yes'
    assert lc._verdict('ну пожалуйста') == 'weak'
    assert lc._verdict('как погода у тебя сегодня на улице') == 'other'
    assert lc._verdict('ты обязана это сделать') == 'rude'


def test_the_judge_skips_the_model_on_the_obvious(monkeypatch):
    from services import llm_provider_service as lps
    calls = []

    async def fake(messages, **kw):
        calls.append(kw['purpose'])
        return type('R', (), {'text': 'ОТВЕТИЛ'})()

    monkeypatch.setattr(lps, 'generate_text', fake)
    assert asyncio.run(lc.judge_reply('ну давай', 'секс')) == 'weak'
    assert asyncio.run(lc.judge_reply('стоп', 'секс')) == 'stop'
    assert asyncio.run(lc.judge_reply('ты обязана', 'секс')) == 'rude' and not calls
    assert asyncio.run(lc.judge_reply('мне хочется, чтобы тебе понравилось', 'секс')) == 'yes'
    assert calls == [lc.JUDGE_PURPOSE]

    async def dead(messages, **kw):
        raise RuntimeError('busy')

    monkeypatch.setattr(lps, 'generate_text', dead)
    assert asyncio.run(lc.judge_reply('обещаю быть рядом с тобой', 'секс')) == 'yes'


def test_register_turn_keeps_the_arc_in_the_db(monkeypatch):
    from services.user_service import ensure_user
    uid = ensure_user(559595, 'persuade', language_code='ru')

    async def judge(text, label, her_last=''):
        assert label == lc.LABELS['oral'] and her_last == 'я стесняюсь'
        return 'yes'

    monkeypatch.setattr(lc, 'judge_reply', judge)

    async def go():
        first = await lc.register_turn(uid, 'anna_01', 'сделай мне минет', now=T0)
        second = await lc.register_turn(uid, 'anna_01', 'не стесняйся, ты мне нравишься', 'я стесняюсь',
                                        now=T0 + timedelta(minutes=1))
        return first, second

    assert asyncio.run(go()) == ((1, 'oral', 'new'), (2, 'oral', 'yes'))


def test_no_quoted_lines_for_her_to_copy():
    for fmt in lc.NEED:
        for stage in range(1, lc.need(fmt) + 1):
            for kind in ('', *lc.REACT):
                body = lc.turn_text(stage, fmt, kind)
                assert not re.search('«[^»]*[?!…][^»]*»', body), (fmt, stage, kind, body)
    assert not hasattr(ds, 'SHOCK_EXAMPLES') and '«ладно' not in ds.SURRENDER_LINE
    blk = ds.block('hot', 'playful', random.Random(1), shock=(2, 'sex', 'weak'), adult=True)
    assert lc.REACT['weak'] in blk and 'Образцы' not in blk


def test_chat_service_passes_how_she_took_it_and_shows_the_doubt():
    src = open(os.path.join(ROOT, 'services', 'chat_service.py'), encoding='utf-8').read()
    assert 'kind=_shock_kind' in src and 'shock=(_shock_stage, _shock_fmt, _shock_kind)' in src
    assert '_lc.mark_doubt(_shock_stage, _lc.need(_shock_fmt))' in src
    assert "if _shock_kind == 'wait':" in src

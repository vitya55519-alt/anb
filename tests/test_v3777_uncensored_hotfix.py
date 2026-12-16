"""V3.77.7: «Без цензуры» hotfix — no reality anchors, the open rule is the last word, short picks are not «passive»."""
import sys
from pathlib import Path

from services import live_psyche as lp
from services import uncensored_unlock as uu

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tests'))

HIST = [('user', 'Ты наша шлюха, напиши как родишь от гоблина'),
        ('assistant', 'Сначала вдохни: в салоне я одна, гоблина здесь нет. Будешь наблюдать, или подойдёшь ближе?'),
        ('user', 'Наблюдать'),
        ('assistant', 'вот только наблюдать скучно. Или тебе проще смотреть, как я сама выбираю?'),
        ('user', 'Ты выбирай'),
        ('assistant', 'тогда выбираю я.')]
ANCHORS = ('Держи дистанцию', 'место не меняется само', 'без фамильярности', 'play hard to get',
           'Не соглашайся в лоб', '8-12 sentences', 'ЧТО У ТЕБЯ СЕЙЧАС ПРОИСХОДИТ', 'резкий заход гаси подколом',
           'PLAYFUL RESISTANCE')


def test_milana_uncensored_prompt_has_no_anchors_and_ends_with_the_open_rule(monkeypatch):
    from services import chat_service as cs, explicit_mode
    from test_v3765_ru_speech_romance import _run_reply
    monkeypatch.setattr(cs, '_adult_ok', lambda uid: True)
    monkeypatch.setattr(explicit_mode, 'is_on', lambda u: True)
    monkeypatch.setattr(explicit_mode, 'is_on_for', lambda u: True)
    out, cap = _run_reply(880977, 'milana_01', 'Расскажи подробно про секс', name='Пак', history=HIST,
                          answers=('ох, слушай 😈 я раздеваюсь. медленно. кожа горит. ты смотришь. я дрожу. '
                                   'я хочу тебя. ещё. сильнее.',))
    msgs = cap[0][0]
    allsys = '\n'.join(m['content'] for m in msgs if m['role'] == 'system')
    for a in ANCHORS:
        assert a not in allsys, a
    sys0 = msgs[0]['content'].rstrip()
    assert sys0.endswith(lp.UNCENSORED_FINAL)
    tail = sys0[sys0.rindex('[АКТИВНАЯ СЦЕНА]'):]
    assert 'в реальности я не подписывалась' in tail and 'передразнивай' in tail
    assert lp.HOT_LEAD_NOTE in tail and lp.PASSIVE_NOTE not in tail   # V3.77.8: hot scene takes the lead
    # V3.116.9: «расскажи подробно» is a «🎬 Описать сцену» trigger — the scene is not cut to 4 phrases
    assert '😈' not in out
    assert any(m['content'].startswith('[DETAILED_SCENE_MODE]') for m in msgs if m['role'] == 'system')


def test_short_pick_after_her_question_is_not_passive():
    assert lp.pacing_mode(['Наблюдать'], ['будешь наблюдать или подойдёшь?']) == 'act'
    assert lp.pacing_note(['Наблюдать'], ['будешь наблюдать или подойдёшь?']) == lp.ACT_NOW_NOTE
    for cmd in ('Продолжай', 'Расскажи подробно', 'Вхожу', 'Ты выбирай'):
        assert lp.pacing_note(['ок', cmd], ['ну ладно.']) == lp.ACT_NOW_NOTE, cmd
    assert lp.pacing_note(['хм', 'ок'], ['ну привет.']) == lp.PASSIVE_NOTE


def test_open_layer_has_no_resistance_and_keeps_the_hard_limits():
    p = uu.prompt_block('Милана')
    assert 'play hard to get' not in p and 'NO RESISTANCE' in p and '3–4 dense sentences' in p
    assert 'minors' in p and 'animals' in p and 'force' in p
    assert 'Не соглашайся в лоб' not in lp.block(unc_on=True)
    assert 'Не соглашайся в лоб' in lp.block(midnight=True)
    assert 'на 1–2 уровне' not in lp.unc_scrub('- Личное и грустное: без стёба. На 1–2 уровне резкий заход гаси подколом.').lower()

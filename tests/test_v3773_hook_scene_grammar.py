"""V3.84.5: hook instead of flat consent, anti-repeat, scene continuity, role hold, grammar, frequency penalty."""
from pathlib import Path

from services import live_psyche as lp

ROOT = Path(__file__).resolve().parent.parent


def test_core_has_hook_antirepeat_continuity_roleplay():
    assert 'Не соглашайся в лоб' not in lp.block(unc_on=True)   # V3.77.7: no hard-to-get in «Без цензуры»
    for blk in (lp.block(midnight=True), lp.block(unc_on=True)):
        if 'Не соглашайся в лоб' in lp.block(midnight=True) and blk == lp.block(midnight=True):
            assert 'крючок' in blk and 'подразни' in blk
        assert 'не начинай реплику так же' in blk.lower() and 'штамп' in blk
        assert 'в реальном времени' in blk and 'не откатывай назад' in blk and 'не телепортируй' in blk
        assert 'мамочка' in blk and 'имя из профиля' in blk


def test_grammar_rules_ride_in_every_mode():
    for blk in (lp.block(), lp.block(romance=True), lp.block(midnight=True), lp.block(unc_on=True)):
        assert 'женском роде' in blk and 'подойди' in blk and 'настоящие русские слова' in blk


def test_repeat_note_names_openings_and_stamp():
    prev = ['Ну ты даёшь... мне жарко. А муж скоро вернётся.', 'Ну ты даёшь... дрожу. Слышишь шаги мужа?',
            'Тише, пожалуйста. Вдруг муж зайдёт?']
    note = lp.repeat_note(prev)
    assert 'Ну ты даёшь' in note and 'про мужа' in note and 'начни иначе' in note
    assert lp.repeat_note([]) == ''
    assert 'про мужа' not in lp.repeat_note(['Люблю тебя.', 'Иди ближе.'])


def test_wiring_and_penalty_only_on_first_dialogue_attempt():
    chat = (ROOT / 'services/chat_service.py').read_text(encoding='utf-8')
    assert 'repeat_note' in chat and 'DIALOGUE_TEMPERATURE = 0.8' in chat
    llm = (ROOT / 'services/llm_provider_service.py').read_text(encoding='utf-8')
    i = llm.index('retry_kwargs = dict(mm_kwargs)')
    j = llm.index("mm_kwargs['frequency_penalty']")
    assert i < j                                   # the retry copy is taken BEFORE the penalty is added
    from services import llm_provider_service as m
    assert 0.3 <= m.DIALOGUE_FREQUENCY_PENALTY <= 0.5


def test_own_girl_role_and_fewshot_in_every_mode_including_level_one():
    for blk in (lp.block(), lp.block(romance=True), lp.block(midnight=True), lp.block(unc_on=True)):
        assert 'ЕГО ДЕВУШКА, с первого уровня' in blk and 'на его стороне' in blk
        assert 'ЗАПРЕЩЕНО: роль коуча, психолога, юриста, мамы' in blk
        for banned in ('обсудим по делу', 'не отвечай на эмоциях', 'копы', 'претензий больше нет',
                       'без декораций', 'на, значит'):
            assert banned in blk                      # named only inside the prohibition
        assert 'Да пошёл он нахуй, этот твой начальник' in blk
        assert 'Ой, ну всё, растопил' in blk
        assert 'Ты специально так на меня смотришь' in blk

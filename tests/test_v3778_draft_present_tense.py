"""V3.77.8: draft for 10 🍑 and scene-aware, present-tense hot process, hot scenes never stall on a question."""
from services import draft_service as ds
from services import live_psyche as lp


def test_draft_costs_ten_peaches():
    import config
    assert config.DRAFT_PEACH_COST == 10 and ds.price() == 10


def test_draft_stays_inside_the_scene():
    d = ds.trigger_directive(in_scene=True)
    assert 'чуть не сказала вслух' in d and 'Сцену не обнуляй' in d
    assert 'Сегодня ты не смогла отправить' in ds.trigger_directive()
    f = ds.format_suffix()
    assert '«я одна»' in f and '«здесь никого нет»' in f and '«это только фантазия»' in f
    src = open('services/chat_service.py', encoding='utf-8').read()
    assert 'trigger_directive(in_scene=bool(mode_on or _unc_on))' in src


def test_hot_process_is_present_tense_and_plain():
    for blk in (lp.block(midnight=True), lp.block(unc_on=True)):
        assert 'только в настоящем времени' in blk and '«пусть войдут двое»' in blk
        assert 'растягивает' in blk and '«красные вдохи»' in blk and '«мне стыдно»' in blk
    assert 'в настоящем времени' in lp.UNCENSORED_FINAL
    assert lp.voice_clean('Я стыдно, и я страшно хочу') .startswith('Мне стыдно')


def test_hot_scene_short_reply_takes_the_lead():
    for line in ('Выбери сама', 'Давай смелый', 'Наблюдать', 'Наверное'):
        assert lp.pacing_note(['ок', line], ['ну ладно.'], hot=True) == lp.HOT_LEAD_NOTE, line
    assert lp.pacing_note(['хм', 'ок'], ['ну привет.']) == lp.PASSIVE_NOTE   # ordinary chat keeps the old pull
    assert lp.HOT_LEAD_NOTE in lp.active_scene(['да', 'ок'], ['ну.'], hot=True)
    src = open('services/chat_service.py', encoding='utf-8').read()
    assert 'hot=bool(mode_on))' in src

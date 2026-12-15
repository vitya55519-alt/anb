import inspect
from pathlib import Path
from services import chat_service as cs
from services import llm_provider_service as llm


def test_bubble_marker_becomes_paragraphs_max_three():
    out = cs.lively_bubbles('раз ||| два ||| три ||| четыре')
    parts = out.split('\n\n')
    assert len(parts) == 3 and parts[2] == 'три четыре'
    assert '|||' not in cs._clean('привет ||| как дела')
    assert cs._clean('привет ||| как дела') == 'Привет.\n\nКак дела.'   # V3.116.2 finish pass


def test_single_bubble_untouched():
    assert cs._clean('просто одна мысль') == 'Просто одна мысль.'   # V3.116.2 finish pass


def test_cliches_are_scrubbed_sentence_level():
    out = cs.scrub_cliches('Ты меня заводишь. По коже мурашки пробежали по коже. Ну давай.')
    assert 'мурашки' not in out and 'Ну давай.' in out
    assert 'волна тепла' not in cs._clean('Волна тепла накрыла меня. Ладно, пошли.')


def test_rule_text_has_requirements():
    r = cs.LIVELY_RULE
    for needle in ('|||', 'мурашки пробежали по коже', 'сердце забилось чаще', 'волна тепла накрыла меня',
                   'я вся горю от нетерпения', 'блин', 'ну хз', 'ой всё', 'размечтался'):
        assert needle in r
    assert r.count('«') >= 8  # few-shot examples present


def test_sampling_params_in_range():
    assert 0.8 <= cs.DIALOGUE_TEMPERATURE <= 0.85
    assert 0.8 <= cs.DIALOGUE_TEMPERATURE_RETRY <= 0.85
    assert "mm_kwargs['top_p'] = 0.92" in inspect.getsource(llm)


def test_rule_is_wired_into_dialogue_without_touching_history_cap():
    src = inspect.getsource(cs)
    assert "'content': LIVELY_RULE" in src
    assert 'LLM_HISTORY_TAIL_CHARS' in src


def test_time_context_and_family_statuses_present():
    from services.custom_character_service import RELATIONSHIP_STORY
    for k in ('mar_single', 'mar_boyfriend', 'mar_married', 'mar_divorced', 'mar_open'):
        assert k in RELATIONSHIP_STORY
    assert 'Сейчас у пользователя' in inspect.getsource(cs._time_context)


def test_webapp_plays_bubbles_with_typing():
    html = Path('webapp/index.html').read_text(encoding='utf-8')
    assert 'function splitLivelyBubbles' in html and 'playDuo(lively' in html

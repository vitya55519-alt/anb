"""V3.94.0: Romance keeps a spark of interest and lust; the gift note to the model is not shown as his message."""
from services import deepseek_prompt as dsp
from services import romance_bounds as rb
from services.webapp_service import gift_note_label


def test_romance_has_spark_on_every_level_and_survives_the_compact_prompt():
    for lv in (1, 4, 8):
        b = rb.level_block(lv)
        assert 'искра' in b and 'желание' in b and 'Не будь пресной' in b
    out = dsp.rebuild([{'role': 'system', 'content': 'Ты — Снежана, 28.\n\n' + rb.level_block(1)},
                       {'role': 'user', 'content': 'привет'}], unc_on=False)
    assert 'Не будь пресной' in out[0]['content'] and 'похоти' in dsp.RULES_SOFT


def test_gift_instruction_shows_as_a_short_label():
    assert gift_note_label('[Пользователь искренне извинился и подарил букет на примирение. Твоё настроение…]') == '💐 Букет на примирение'
    assert gift_note_label('[Пользователь подарил тебе: Клубника. Твоё настроение улучшилось]') == '🎁 Подарок: Клубника'
    assert gift_note_label('привет [скобки]') == 'привет [скобки]'

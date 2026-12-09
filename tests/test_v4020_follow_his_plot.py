"""V3.101.3: his third-person / plot moves win over the world plot and her own line."""
from services import live_psyche as lp, deepseek_prompt, my_world, npc_lines

N = ['Снежана']


def test_plot_moves_detected():
    assert lp.is_plot_input('История такая что мы в темном проеме в метро трахаем Снежану вдвоем продолжай эту историю', N)
    assert lp.is_plot_input('Дед Коля трогает Снежану за попку', N)
    assert lp.is_plot_input('Снежана снимает куртку и садится к Коле', N)
    assert lp.is_plot_input('Представь, что мы на крыше вдвоём', N)


def test_plain_talk_is_not_plot():
    assert not lp.is_plot_input('Снежана, иди сюда', N)
    assert not lp.is_plot_input('как дела у тебя сегодня', N)
    assert not lp.is_plot_input('Снежана что ты делаешь?', N)


def test_rule_kept_and_world_yields():
    assert 'ЕГО СЮЖЕТ — ЗАКОН' in lp.PLOT_RULE
    out = deepseek_prompt.rebuild([{'role': 'system', 'content': 'Ты — Снежана.'}, {'role': 'user', 'content': 'x'},
                                   {'role': 'system', 'content': lp.PLOT_RULE}], unc_on=True)
    assert out[-1]['content'].startswith('ЕГО СЮЖЕТ')
    w = {'world_id': 'zombie', 'roles': '', 'setting': 'z', 'msg_count': 0}
    assert 'События ведёт ОН' in my_world.top_block(w)
    assert 'если повёл — NPC участвует' in npc_lines.RULE

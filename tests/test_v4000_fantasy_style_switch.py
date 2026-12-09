"""V3.100.0: the Fantasy world leads the prompt, a new action ends the old one, the character switch is instant."""
from pathlib import Path

from services import arliai_route, deepseek_prompt, my_world, personality_override, live_psyche, scene_memory

SRC = Path('services/chat_service.py').read_text(encoding='utf-8')


def _world():
    return {'world_id': 'zombie', 'roles': 'выжившие', 'setting': 'a zombie apocalypse', 'msg_count': 0}


def test_world_top_block_is_first_in_compact_prompt():
    top = my_world.top_block(_world())
    assert top.startswith('[АКТИВНЫЙ МИР И СЦЕНАРИЙ]') and 'глинтвейн' in top
    out = deepseek_prompt.build_system(top + '\n\nТы — Рита. Живёт в Москве.\n\nХАРАКТЕР: дерзкая.', unc_on=True)
    assert out.startswith('[АКТИВНЫЙ МИР И СЦЕНАРИЙ]')


def test_world_reminder_survives_rebuild():
    msgs = [{'role': 'system', 'content': 'Ты — Рита.'}, {'role': 'user', 'content': 'привет'},
            {'role': 'system', 'content': my_world.reminder(_world())}, {'role': 'user', 'content': 'идём'}]
    out = deepseek_prompt.rebuild(msgs, unc_on=False)
    assert any(m['content'].startswith('[МИР ФАНТАЗИИ') for m in out)


def test_chat_wires_world_and_switch():
    assert '_mw0.top_block(_world_early)' in SRC and '_mw0.reminder(_world_early)' in SRC
    assert 'm.created_at >= _ws' in SRC and 'history = history[-8:]' in SRC
    assert '_po0.switch_directive' in SRC


def test_action_rule_and_penalties():
    assert 'ДИНАМИКА' in deepseek_prompt.RULES and 'Прошлое действие завершено' in deepseek_prompt.RULES
    assert 'НОВОЕ действие' in live_psyche.DIRECTOR_RULE
    assert '- Сейчас:' in scene_memory.SUMMARY_PROMPT
    assert arliai_route.FREQUENCY_PENALTY == 0.25 and arliai_route.PRESENCE_PENALTY == 0.2
    assert "'presence_penalty': PRESENCE_PENALTY" in Path('services/arliai_route.py').read_text(encoding='utf-8')


def test_switch_directive(monkeypatch):
    body = dict((p[0], p[2]) for p in personality_override.PRESETS)['shy']
    monkeypatch.setattr(personality_override, 'resolve', lambda c, t: {'text': body, 'scope': 'global'})
    d = personality_override.switch_directive('rita_01', 1)
    assert d.startswith('[ВАЖНО: ПОЛЬЗОВАТЕЛЬ ТОЛЬКО ЧТО ИЗМЕНИЛ ТВОЙ ХАРАКТЕР НА «Скромная / застенчивая»')
    assert 'ИСПОЛЬЗУЙ ИХ ТОЛЬКО КАК ПАМЯТЬ О СОБЫТИЯХ' in d
    assert {'shy', 'playful'} <= {p[0] for p in personality_override.PRESETS}


def test_set_world_forgets_scene_memory():
    src = Path('services/my_world.py').read_text(encoding='utf-8')
    assert 'scene_memory.forget(uid, cid)' in src

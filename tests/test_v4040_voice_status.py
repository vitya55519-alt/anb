from pathlib import Path
from services import char_voice as cv, deepseek_prompt as dsp, npc_lines

ROOT = Path(__file__).resolve().parents[1]


def test_voices_are_many_and_stable():
    assert len(cv.VOICES) >= 12
    a = cv.auto_voice('anna_01', {'personality': 'застенчивая скромная'})
    assert a == 'shy' and cv.voice_id('v_ice', 'anna_01') == 'ice' and cv.voice_id('tender', 'x', {}) in cv.VOICES
    assert cv.block('ice', 'Вика').startswith('ГОЛОС ХАРАКТЕРА — Холодная королева')


def test_compact_prompt_keeps_status_voice_and_manner():
    old = ('Ты — Анна, 26 лет. Живая.\n\nХАРАКТЕР\nтёплая\n\nНЕЖНЫЙ СТИЛЬ (его выбор): мягче.\n'
           'СЕМЕЙНОЕ ПОЛОЖЕНИЕ (выбор пользователя): Ты замужем, мужа зовут Андрей.\n'
           + cv.block('brat', 'Анна') + '\n\nФЛИРТ И ЧУВСТВЕННОСТЬ (стиль)\nдерзко')
    sys = dsp.build_system(old, unc_on=False)
    # V3.113.0: her voice is the [ACTIVE PERSONALITY] block now; the card's own ФЛИРТ paragraph gives way to it
    for k in ('мужа зовут Андрей', 'НЕЖНЫЙ СТИЛЬ', '[ACTIVE PERSONALITY — STRICT OVERRIDE: Дерзкая хулиганка'):
        assert k in sys, k
    assert 'ФЛИРТ И ЧУВСТВЕННОСТЬ' not in sys
    assert 'не вставляй биографию и мужа' not in dsp.RULES and 'СЕМЕЙНОЕ ПОЛОЖЕНИЕ is your life right now' in dsp.RULES
    msgs = [{'role': 'system', 'content': old}, {'role': 'system', 'content': 'Напоминание о роли: замужем'},
            {'role': 'system', 'content': 'ИСТОРИЯ «Измена», шаг 1'}, {'role': 'user', 'content': 'привет'}]
    kept = [m['content'] for m in dsp.rebuild(msgs, unc_on=False)]
    assert 'Напоминание о роли: замужем' in kept and 'ИСТОРИЯ «Измена», шаг 1' in kept


def test_role_card_tag_is_cut():
    assert npc_lines.strip_tags('ниткой. [Троль: Снежана, помощница] Сволочь') == 'ниткой. Сволочь'


def test_breaker_and_wiring():
    pps = (ROOT / 'services/private_photo_service.py').read_text()
    assert "current_spend_source() == 'admin'" in pps and "'40201'" in pps and '_spicy_skip_until.clear()' in pps
    main = (ROOT / 'main.py').read_text()
    assert "/webapp/api/chat/voice" in main
    assert 'loadVoice(c)' in (ROOT / 'webapp/index.html').read_text()
    assert 'char_voice' in (ROOT / 'services/chat_service.py').read_text()

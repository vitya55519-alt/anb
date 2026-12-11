from pathlib import Path

import config
from services import deepseek_prompt as dsp, arliai_route as ar
from services.text_sanitizer import strip_outer_quotes

ROOT = Path(__file__).resolve().parents[1]


def test_price_is_50_everywhere():
    assert config.UNCENSORED_UNLOCK_RUB == 50
    html = (ROOT / 'webapp/index.html').read_text()
    assert "rub: '🔓 Открыть за {rub} ₽ · карта / СБП'" in html and 'за 90 ₽' not in html


def test_hybrid_rules_are_english_with_russian_examples():
    for block in ('[OUTPUT LANGUAGE & STYLE]', '[ANTI-REPETITION & BACKGROUND LORE]', '[SENSUALITY & 5-STEP SEDUCTION ARC]',
                  '[PLOT TWIST OBEDIENCE]'):
        assert block in dsp.RULES
    assert '[MODE BOUNDARIES — ROMANCE MODE]' in dsp.RULES_SOFT and '[MODE BOUNDARIES — UNCENSORED MODE ACTIVE]' in dsp.RULES_HOT
    assert 'adults only' in dsp.RULES_HOT and 'NEVER describe explicit sexual intercourse' in dsp.RULES_SOFT
    assert '[RUSSIAN VOICE EXAMPLES — FEW-SHOT]' in dsp.VOICE_EXAMPLES and 'сорвусь' in dsp.VOICE_EXAMPLES
    sys = dsp.build_system('Ты — Анна.\n\n[АКТИВНАЯ СЦЕНА] кухня', unc_on=False)
    assert dsp.VOICE_EXAMPLES in sys and sys.rstrip().endswith('кухня') and dsp.tokens(sys) <= dsp.MAX_SYSTEM_TOKENS
    assert '\n\n' not in dsp.RULES


def test_glm_params_and_quotes():
    assert (ar.TEMPERATURE, ar.TOP_P, ar.PRESENCE_PENALTY) == (0.85, 0.92, 0.15)
    assert strip_outer_quotes('«Ты вообще нормальный? 😏»') == 'Ты вообще нормальный? 😏'
    assert strip_outer_quotes('он сказал «да» и ушёл') == 'он сказал «да» и ушёл'


def test_emoji_cut_before_voice_and_kept_for_glm_chat():
    assert '_strip_emoji(text)' in (ROOT / 'services/voice_service.py').read_text()
    cs = (ROOT / 'services/chat_service.py').read_text()
    assert 'if _unc_on and not _arli:' in cs and 'strip_outer_quotes(answer)' in cs


def test_strip_game_resumes_with_photo_and_loader():
    main = (ROOT / 'main.py').read_text()
    assert "st.get('phase') not in ('done', 'done_final')" in main and "logger.info('strip resume" in main
    html = (ROOT / 'webapp/index.html').read_text()
    assert 'stripwait' in html and "if (wait) wait.remove();" in html

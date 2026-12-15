"""V3.115.0: [SCENE GRAMMAR & PACING] rides in every Qwen system prompt."""
from services import deepseek_prompt as dsp


def test_scene_grammar_section_in_every_mode():
    for unc, adult in ((True, True), (False, True), (False, False)):
        sys = dsp.build_system('Ты — Анна, 26 лет.\n\nПАМЯТЬ\nничего', unc_on=unc, adult=adult)
        assert '[SCENE GRAMMAR & PACING]' in sys
        for k in ('STRICT SUBJECT TRACKING', 'NO ECHOING USER WORDS', 'бёдрами за бёдра',
                  'RHYTHM FOR VOICE (TTS)', 'смотрю на тебя...'):
            assert k in sys, k
    assert dsp.RULES.index('[PLOT TWIST OBEDIENCE]') < dsp.RULES.index('[SCENE GRAMMAR & PACING]')

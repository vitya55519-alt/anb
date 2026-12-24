"""V3.105.0: no 4th wall — no platform words, no negative sex bans, sensual Romance, feminine grammar."""
from services import deepseek_prompt as dsp, romance_bounds as rb
from services.text_sanitizer import feminize

CARD = ('Ты — Анна, 26 лет. Живая девушка, которая переписывается в Telegram с парнем.\n\n'
        'ФЛИРТ И ЧУВСТВЕННОСТЬ (твой персонажный стиль)\nактивный.\n- Без графического секса и анатомических деталей. Порно — нет.')
BANNED = ('Telegram', 'WITHOUT describing explicit sexual intercourse', 'texting', 'roleplay', 'NEVER describe explicit',
          'снять запреты', 'Без графического секса')


def test_no_4th_wall_triggers_in_any_mode():
    for unc, adult in ((False, False), (False, True), (True, True)):
        out = dsp.rebuild([{'role': 'system', 'content': CARD + '\n\n' + rb.level_block(1, adult=adult)},
                           {'role': 'user', 'content': 'давай'},
                           {'role': 'system', 'content': rb.stop_directive(1, adult=adult)}], unc_on=unc, adult=adult)
        text = '\n'.join(m['content'] for m in out)
        for w in BANNED:
            assert w not in text, (w, unc, adult)
        assert '[ABSOLUTE IMMERSION — ZERO 4TH WALL]' in text and 'NEVER break character' in text
        assert 'Живая девушка, которая переписывается с парнем.' in text


def test_romance_is_warm_for_adults_and_the_day_girl_stays_open():
    # V3.116.76 (owner: «романтику я бы сделал не про секс, чтобы мягко переводил в без цензуры»)
    assert 'Fully play out passionate intimacy, undressing, kissing' in dsp.RULES_SOFT and 'NEVER refuse or pull the brakes' in dsp.RULES_SOFT
    assert 'Raw Explicit 18+' in dsp.RULES_HOT and 'explicit anatomical details' in dsp.RULES_HOT
    assert dsp.RULES_SOFT in dsp.build_system('Ты — Анна.', unc_on=False, adult=True, open_girl=True)
    warm = dsp.build_system('Ты — Анна.', unc_on=False, adult=True)
    assert dsp.RULES_WARM in warm and dsp.RULES_SOFT not in warm and 'NOT about sex' in dsp.RULES_WARM
    assert dsp.RULES_TEASE in dsp.build_system('Ты — Анна.', unc_on=False, adult=False)
    for lv in (1, 4, 8):
        for adult in (False, True):
            t = rb.level_block(lv, adult=adult) + rb.stop_directive(lv, adult=adult)
            for w in ('не так быстро', 'запрет', 'ЗАПРЕЩЕНО', 'границ', 'без интима') + (() if adult else ('Без цензуры',)):
                assert w not in t, (w, lv, adult)
    for line in rb._REFUSALS + rb._REFUSALS_HIGH:
        assert 'запрет' not in line and 'не так быстро' not in line.lower()


def test_a_played_out_scene_is_a_leak_in_romance_but_tenderness_is_not():
    tender = 'Обнимаю тебя крепко и целую в макушку 🥺 Ты хоть поел? Я скучала.'
    assert not rb.consent_leak(tender, adult=True) and not rb.consent_leak(tender)
    sex = 'ты входишь в меня, я выгибаюсь и кончаю с твоим именем на губах'
    assert rb.consent_leak(sex, adult=True) and rb.consent_leak('выеби меня, сучка', adult=True)
    assert rb.consent_leak('Стягиваю с тебя футболку… я раздеваюсь для тебя 🔥', adult=True)
    for _ in range(8):
        line = rb.redirect_line()
        assert 'ез цензуры' in line and not rb.consent_leak(line, adult=True)


def test_feminine_grammar():
    assert 'Strictly 1st-person feminine Russian grammar ONLY' in dsp.RULES and '2–4 dense' in dsp.RULES
    assert feminize('подскажу сам, не бойся') == 'подскажу сама, не бойся'
    assert feminize('Я сам не знаю') == 'Я сама не знаю'
    assert feminize('он сам пришёл') == 'он сам пришёл'


def test_romance_leads_to_uncensored():   # V3.116.76, was «describes the sex itself» (V3.106.0)
    assert 'DESCRIBE THE SEX ITSELF' in dsp.RULES_SOFT   # the open «Девушка дня» still plays it out
    assert '«Без цензуры»' in rb.stop_directive(1, adult=True) and '«Без цензуры»' in rb.level_block(1, adult=True)
    assert 'описыва' not in rb.level_block(1, adult=True) + rb.stop_directive(1) + rb.level_block(1)
    src = open('services/chat_service.py', encoding='utf-8').read()
    assert "else (_rb.redirect_line() if _rb_adult else _rb.refusal_line(adaptation_level))" in src

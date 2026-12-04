import random
import re
import pathlib

from services.uncensored_unlock import prompt_block
from services import spicy_hooks as sh

ROOT = pathlib.Path(__file__).resolve().parent.parent


def test_blocks_present_solo_and_duo():
    for duo in (False, True):
        p = prompt_block('Регина', duo=duo, daily_hook=sh.SPICY_DAILY_HOOKS[0])
        assert 'POLYAMORY / "ШВЕДСКАЯ СЕМЬЯ" (BOTH MMF & FFM DUO) & CONSENSUAL DIRTY TALK' in p
        assert 'общая дырочка' in p and 'я только твоя' in p
        assert 'RAW HUMAN SPEECH, NATURAL RUSSIAN PROFANITY & REAL EMOTIONS' in p
        assert 'да ну нахуй' in p.lower() and 'WRONG: "я возьму в рот' in p
        assert 'SPICY DAILY LIFE HOOKS (ONLY WHEN HE ASKS ABOUT YOUR DAY)' in p
        assert 'NEVER use it in the middle of a sex scene' in p
        assert "Today's event to bring up" in p and '{' not in p


def test_hooks_pool_and_no_repeat_of_last_three():
    assert len(sh.SPICY_DAILY_HOOKS) == 6
    sh._LAST.clear(); sh._HELD.clear()
    rng = random.Random(1)
    seq = [sh.pick(7, rng, now=i * 10_000.0) for i in range(60)]
    for i in range(3, len(seq)):
        assert seq[i] not in seq[i - 3:i]
    held = sh.pick(8, rng, now=0.0)
    assert sh.pick(8, rng, now=60.0) == held          # held within the window


def test_no_cliches_and_no_forced_touch_in_hooks():
    blob = ' '.join(sh.SPICY_DAILY_HOOKS) + prompt_block('Р', daily_hook='x')
    # the cliché phrases appear only as things to AVOID in the rule
    assert not any('оставить номер' in h or 'прокатиться ещё' in h for h in sh.SPICY_DAILY_HOOKS)
    assert not re.search(r'схватил|облапал|против воли', ' '.join(sh.SPICY_DAILY_HOOKS))


def test_chat_service_and_life_event_use_hooks():
    assert 'daily_hook=_hook' in (ROOT / 'services/chat_service.py').read_text()
    assert 'SPICY_DAILY_HOOKS' in (ROOT / 'services/life_event_service.py').read_text()


def test_hook_only_for_day_questions_never_for_a_scene():
    for t in ('как дела?', 'Чем занимаешься', 'как прошёл день', 'что нового'):
        assert sh.wants_day_talk(t), t
    for t in ('Мы идем по парковке втроем, как ощущения что тебя ебли 25 сантиметровые члены ?',
              'Ты нем по минету на заднем сиденье должна', 'Мы кончили в тебя', ''):
        assert not sh.wants_day_talk(t), t
    import pathlib
    src = (pathlib.Path(__file__).resolve().parent.parent / 'services/chat_service.py').read_text()
    assert 'if wants_day_talk(user_text)' in src and 'user_text=user_text)' in src

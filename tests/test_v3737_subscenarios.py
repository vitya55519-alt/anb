"""V3.73.7: old conflicting prompt pieces are cut in «Без цензуры», sub-scenarios, admin arcs."""
import pytest

from services import character_service as chs
from services import marital_arcs as ma
from services import mood_service
from services import sub_scenarios as ss
from services import uncensored_unlock as uu
from tests.test_v3728_emotions_gifts_admin import _uid

CH = {'name': 'Регина', 'age': 27, 'personality': {}}


def _prompt(block):
    return chs.build_system_prompt(CH, 'rel', [], user_name='И', explicit_mode=True, uncensored_block=block)


def test_old_conflicting_pieces_are_cut_when_uncensored():
    block = uu.prompt_block('Регина')
    base = _prompt(block).replace(block, '')
    old = _prompt('')
    for marker in ('ЭМОДЗИ', 'ФЛИРТ И ЧУВСТВЕННОСТЬ', 'РАСКРЕПОЩЁННОСТЬ', 'по обоюдному согласию',
                   'ЕСЛИ ТЫ ЧЕГО-ТО НЕ ХОЧЕШЬ', 'РЕЖИМ «БЕЗ ЦЕНЗУРЫ 18+»', 'повысь мой уровень', 'скинь видео', 'открою видео', 'кружочек'):
        assert marker not in base, marker
    assert 'ЭМОДЗИ' in old                       # still there for everybody else
    assert 'You are Регина.' in _prompt(block)


def test_new_english_layer_is_the_only_hot_layer():
    p = uu.prompt_block('Регина', sub_scenario='she is his friend wife')
    assert p.startswith('[SYSTEM PROMPT — MINIMAX-M2-HER')
    for key in ('ZERO STALLING, ZERO VIDEO BEGGING, ZERO CONSENT LECTURES', 'NO RESISTANCE, NO BRICK WALL',
                'Active scenario: she is his friend wife', 'ZERO emojis', 'Persuasion state:', 'PLATFORM LIMITS'):
        assert key in p, key
    assert '{' not in p and 'Кэнди' not in p


def test_default_scenario_is_free_chat():
    assert 'free chat' in uu.prompt_block('Анна')


def test_mood_aroused_line_has_no_video_upsell_when_uncensored():
    assert 'видео' in mood_service.prompt_block('x', 'aroused', roleplay_ok=True)
    raw = mood_service.prompt_block('x', 'aroused', roleplay_ok=True, uncensored=True)
    assert 'видео' not in raw and 'кружочек' not in raw and 'согласи' not in raw


def test_emoji_stripped_and_raw_rule_has_no_stalling():
    from services import chat_service as cs
    from services.output_sanitizer import strip_emoji
    assert strip_emoji('хочу тебя 😏🔥 прямо сейчас 💋') == 'хочу тебя прямо сейчас'
    assert 'заслужи' not in cs.LIVELY_RULE_RAW.replace('без «сначала заслужи»', '')
    assert 'поломаться' in cs.LIVELY_RULE and 'поломаться' not in cs.LIVELY_RULE_RAW


def test_five_statuses_have_sub_scenarios_and_prompts():
    assert set(ss.STATUSES) == {'mar_single', 'mar_boyfriend', 'mar_married', 'mar_divorced', 'mar_open'}
    ids = []
    for st in ss.STATUSES:
        opts = ss.options(st)
        assert len(opts) >= 3
        for o in opts:
            ids.append(o['id'])
            text = ss.prompt_text(o['id'], st)
            shown = text.replace('{character_name}', 'Анна')
            assert text and shown in uu.prompt_block('Анна', sub_scenario=text)
            assert 'Active scenario: ' + shown in uu.prompt_block('Анна', sub_scenario=text)
    assert len(ids) == len(set(ids)) and 'free_chat' in ids
    assert 'knows' in ss.prompt_text('he_knows') and 'watch' in ss.prompt_text('she_watches')
    assert ss.prompt_text('he_knows', 'mar_single') == ''   # another status: ignored


def test_sub_scenario_is_stored_per_user_and_character():
    a, b = _uid(990701), _uid(990702)
    assert ss.get(a, 'regina_01') == ''
    assert ss.set_for(a, 'regina_01', 'friends_wife')
    assert ss.get(a, 'regina_01') == 'friends_wife'
    assert ss.get(a, 'candy_01') == '' and ss.get(b, 'regina_01') == ''
    assert ss.prompt_for(a, 'regina_01', 'mar_married').startswith("She is his best friend's wife")
    assert ss.prompt_for(a, 'regina_01', 'mar_single') == ''
    assert not ss.set_for(a, 'regina_01', 'nope')
    assert ss.set_for(a, 'regina_01', None) and ss.get(a, 'regina_01') == ''


def test_chat_builder_passes_the_pick(monkeypatch):
    from services import chat_service as cs
    uid = _uid(990703)
    ss.set_for(uid, 'regina_01', 'he_knows')
    assert 'knows' in cs._sub_scenario_prompt(uid, 'regina_01', 'mar_open')
    assert cs._sub_scenario_prompt(uid, 'regina_01', 'mar_single') == ''


def test_admin_opens_every_arc_stage_from_level_one_without_premium():
    for arc in ma.ARCS.values():
        status = arc.statuses[0]
        pub = ma.public(1, 'regina_01', status, 1, False, True, admin=True)['arc']
        assert all(st['state'] == 'next' for st in pub['steps']), arc.key
        assert not pub['complete'] and pub['admin'] is True
        for i in range(len(arc.steps)):
            assert ma.check_step(arc, i, set(), 1, False, True, wait=True, admin=True) == ''
        # the 18+ gate stays for the owner as well
        if arc.adult:
            assert ma.check_step(arc, 0, set(), 1, True, False, admin=True) == 'adult'


def test_regular_user_keeps_level_premium_and_order_locks():
    locked = False
    for arc in ma.ARCS.values():
        if len(arc.steps) < 2:
            continue
        assert ma.check_step(arc, 1, set(), 99, True, True) == 'prev'
        pub = ma.public(1, 'regina_01', arc.statuses[0], 1, False, True)['arc']
        assert pub['admin'] is False
        locked = locked or any(st['state'] == 'locked' for st in pub['steps'])
    assert locked


def test_routes_ui_and_status_change_reset_are_wired():
    from pathlib import Path
    root = Path(__file__).resolve().parent.parent
    main_src = (root / 'main.py').read_text()
    html = (root / 'webapp/index.html').read_text()
    assert "'/webapp/api/subscenarios'" in main_src and "'/webapp/api/chat/subscenario'" in main_src
    assert 'row.sub_scenario = None' in main_src            # a new status starts with its default
    assert "'is_admin': telegram_id in ADMIN_TELEGRAM_IDS" in main_src
    assert 'id="charSubs"' in html and 'function pickSub' in html and 'admgo' in html

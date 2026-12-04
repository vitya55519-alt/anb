import asyncio
import pathlib
import random

import pytest

from services import sub_scenarios, pov_mode, strip_game
from services.uncensored_unlock import prompt_block

ROOT = pathlib.Path(__file__).resolve().parent.parent


def test_template_forbids_game_suggestions():
    p = prompt_block('Регина')
    assert 'NEVER suggest mini-games, quizzes, or "truth or dare" unless the user explicitly asks' in p


def test_no_auto_game_offer_in_uncensored_after_10_to_15_messages(monkeypatch):
    import main
    from services import explicit_mode, persuasion
    tid = 774101
    uid = main.ensure_user(tid, 'T')
    monkeypatch.setattr(main, 'has_accepted', lambda t: True)
    monkeypatch.setattr(main, 'is_adult_confirmed', lambda t: True)
    monkeypatch.setattr(strip_game, 'offer_due', lambda t, n, rng=None: True)
    monkeypatch.setattr(explicit_mode, 'is_on', lambda u: True)
    assert main._strip_offer_due(tid, uid, 'lexi_01') is True        # V3.74.7: standing Страсть flag no longer hides the game
    monkeypatch.setattr(explicit_mode, 'is_on', lambda u: False)
    assert main._strip_offer_due(tid, uid, 'lexi_01') is True        # normal mode: unchanged
    monkeypatch.setattr(persuasion, 'current', lambda u, c: 3)
    assert main._strip_offer_due(tid, uid, 'lexi_01') is False       # live persuasion: never


def test_game_hook_not_in_prompt_when_persuading():
    src = (ROOT / 'services/chat_service.py').read_text()
    assert 'no_game=_bargained or _pturns > 0' in src
    assert 'not _unc_on:\n        hook = next_hook' in src.replace('\r', '')


def test_stepmom_saved_and_prompt_injected():
    opts = {o['id']: o for o in sub_scenarios.options('mar_married')}
    assert 'stepmom' in opts and opts['stepmom']['title'] == 'Мачеха'
    assert 'отца нет дома' in opts['stepmom']['desc']
    assert sub_scenarios.status_of('stepmom') == 'mar_married'
    txt = sub_scenarios.prompt_text('stepmom', 'mar_married')
    assert 'STEPMOM (ADULT ROLEPLAY — BOTH STRICTLY 25+ ADULTS)' in txt
    p = prompt_block('Регина', sub_scenario=txt)
    assert 'STEPMOM (ADULT ROLEPLAY' in p and 'You are Регина, the user' in p and '{character_name}' not in p
    import main
    uid = main.ensure_user(774102, 'T')
    assert sub_scenarios.set_for(uid, 'lexi_01', 'stepmom') is True
    assert sub_scenarios.get(uid, 'lexi_01') == 'stepmom'


def test_pov_is_admin_only(monkeypatch):
    import config
    import main
    admin, user = 774103, 774104
    monkeypatch.setattr(config, 'ADMIN_TELEGRAM_IDS', {admin})
    ua, uu = main.ensure_user(admin, 'A'), main.ensure_user(user, 'U')
    assert pov_mode.set_mode(uu, 'lexi_01', user, 'as_girl', 'husband', 'passive_shy') == 'forbidden'
    assert pov_mode.active(uu, 'lexi_01', user) is False
    assert pov_mode.set_mode(ua, 'lexi_01', admin, 'as_girl', 'nope', 'passive_shy') == 'bad_request'
    assert pov_mode.set_mode(ua, 'lexi_01', admin, 'as_girl', 'husband', 'passive_shy') is None
    assert pov_mode.active(ua, 'lexi_01', admin) is True
    # a non-admin id never reads the owner's state, even for the same row
    assert pov_mode.get(ua, 'lexi_01', user)['pov_mode'] == 'default'
    assert pov_mode.set_mode(ua, 'lexi_01', admin, 'default') is None
    assert pov_mode.active(ua, 'lexi_01', admin) is False


def test_pov_api_returns_403_for_non_admin(monkeypatch):
    import config
    import main
    from services import webapp_service
    monkeypatch.setattr(config, 'ADMIN_TELEGRAM_IDS', {774105})
    monkeypatch.setattr(webapp_service, 'validate_init_data', lambda s: {'x': 1})
    monkeypatch.setattr(webapp_service, 'init_data_user', lambda p: {'id': 774106, 'first_name': 'U'})

    class Req:
        query = {'init_data': 'x', 'character_id': 'lexi_01'}
        method = 'GET'

    resp = asyncio.run(main._webapp_api_pov(Req()))
    assert resp.status == 403
    monkeypatch.setattr(webapp_service, 'init_data_user', lambda p: {'id': 774105, 'first_name': 'A'})
    resp = asyncio.run(main._webapp_api_pov(Req()))
    assert resp.status == 200


def test_pov_prompt_is_male_with_role_and_trait():
    p = pov_mode.prompt_block('Регина', 'adult_stepson', 'dominant_rough')
    assert 'You are a grown MAN' in p and 'MALE POV PARTNER' in p
    assert 'adult stepson (25+' in p and 'Dominant and rough' in p
    assert 'You are Регина' not in p and 'texting a WOMAN named Регина' in p
    assert 'NEVER suggest mini-games' in p and '{' not in p


def test_chat_uses_pov_prompt_and_voice_is_off():
    src = (ROOT / 'services/chat_service.py').read_text()
    assert "_pv['pov_mode'] == 'as_girl'" in src and '_pov.prompt_block(' in src
    assert "messages = [{'role': 'system', 'content': _pov.prompt_block(" in src
    assert "pov_no_voice" in (ROOT / 'services/message_voice_service.py').read_text()
    main_src = (ROOT / 'main.py').read_text()
    assert "add_get('/webapp/api/pov'" in main_src and "add_post('/webapp/api/pov'" in main_src
    html = (ROOT / 'webapp/index.html').read_text()
    assert 'Режим админа: От лица девушки' in html and 'Вернуться в обычный режим' in html
    assert '🎭 Ты: ' in html

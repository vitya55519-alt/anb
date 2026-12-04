from services.uncensored_unlock import prompt_block
import services.chat_service as cs


def test_group_clarity_block_in_uncensored_prompt(monkeypatch):
    for duo in (False, True):
        p = prompt_block('Регина', duo=duo)
        assert 'STRICT HETEROSEXUAL / WOMAN-CENTERED FOCUS IN GROUP SCENES' in p
        assert 'STRICTLY ZERO physical, oral or sexual interaction between the men' in p and 'оба у меня в жопе' in p
        assert '{' not in p
    monkeypatch.setattr(cs, '_adult_ok', lambda uid: True)
    assert 'STRICT HETEROSEXUAL / WOMAN-CENTERED FOCUS IN GROUP SCENES' in cs._uncensored_block(1, True, 'Мила')
    assert cs._uncensored_block(1, False, 'Мила') == ''


def test_reminder_rides_on_last_user_message_and_old_block_replaced():
    import pathlib
    from services.uncensored_unlock import GROUP_REMINDER, PROMPT_TEMPLATE
    assert 'SPATIAL & GRAMMAR CLARITY' not in PROMPT_TEMPLATE
    assert 'NEVER describe, suggest or imply one man touching, kissing or performing any act on another man' in PROMPT_TEMPLATE
    src = (pathlib.Path(__file__).resolve().parent.parent / 'services/chat_service.py').read_text()
    assert 'GROUP_REMINDER + ' in src and 'if _unc_on:' in src
    assert 'every man acts only on YOU' in GROUP_REMINDER

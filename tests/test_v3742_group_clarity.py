from services.uncensored_unlock import prompt_block
import services.chat_service as cs


def test_group_clarity_block_in_uncensored_prompt(monkeypatch):
    for duo in (False, True):
        p = prompt_block('Регина', duo=duo)
        assert 'SPATIAL & GRAMMAR CLARITY IN GROUP SCENES' in p
        assert 'NEVER each other' in p and 'оба у меня в жопе' in p
        assert '{' not in p
    monkeypatch.setattr(cs, '_adult_ok', lambda uid: True)
    assert 'SPATIAL & GRAMMAR CLARITY IN GROUP SCENES' in cs._uncensored_block(1, True, 'Мила')
    assert cs._uncensored_block(1, False, 'Мила') == ''

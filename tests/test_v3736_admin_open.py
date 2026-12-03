"""V3.73.6: admin gets the open layer; hard limits (minors, blood/violence, force, animals) stay."""
from services import chat_service as cs
from services import uncensored_unlock as uu


def test_persuasion_scenario_is_voluntary_for_everyone():
    p = uu.prompt_block('Анна')
    assert 'FETISHES & ROLE-PLAY' in p and 'agrees willingly' in p and 'never forced' in p.lower()
    assert 'OWNER TEST MODE' not in p


def test_admin_layer_keeps_hard_limits():
    p = uu.prompt_block('Анна', admin=True)
    assert 'OWNER TEST MODE' in p and 'No topic restrictions' in p
    for w in ('minors', 'blood', 'violence', 'force against her will', 'animals'):
        assert w in p.split('OWNER TEST MODE')[1], w


def test_admin_gets_block_without_mode_but_not_without_adult_gate(monkeypatch):
    monkeypatch.setattr('config.ADMIN_TELEGRAM_IDS', {7}, raising=False)
    monkeypatch.setattr(cs, '_adult_ok', lambda uid: True)
    assert 'OWNER TEST MODE' in cs._uncensored_block(7, False, 'Анна')
    assert cs._uncensored_block(8, False, 'Анна') == ''
    monkeypatch.setattr(cs, '_adult_ok', lambda uid: False)
    assert cs._uncensored_block(7, True, 'Анна') == ''

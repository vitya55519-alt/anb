"""V3.83.0: no false offence for swearing about a third person, the 18+ card every time, a gift ends the offence."""
import asyncio

import config
from services import micro_gifts, mood_service as ms, romance_bounds as rb
from tests.test_v3765_ru_speech_romance import _run_reply

RANT = 'Друг заебал, хуйню несёт, меня пиздец тригерит с этого, бля в ахуе, он пиздец баран'


def test_third_party_rant_vs_insult_at_her():
    assert ms.about_third_party(RANT)
    assert ms.about_third_party('Начальник достал, работа вообще бесит')
    for t in ('Ты тупая шлюха', 'ты такая дура', 'заткнись', 'пошла ты на хуй', 'пиздец ты бесишь', 'Друг заебал, а ты шлюха'):
        assert not ms.about_third_party(t), t


def test_no_false_offence_and_no_reconcile_for_a_rant_about_a_friend():
    from services.user_service import ensure_user
    tid = 882001
    uid = ensure_user(tid, 'Витя', language_code='ru')
    out, _cap = _run_reply(tid, 'daisy_01', RANT, answers=('[MOOD:offended|-4] блин, вот это накрыло. Он баран.',))
    m = ms.get(uid, 'daisy_01')
    assert m['state'] not in ('offended', 'angry') and m['score'] >= -1
    assert not ms.blocks_intimacy(m['state'])           # → no «Помириться» button in the turn payload


def test_direct_insult_at_her_still_offends():
    from services.user_service import ensure_user
    tid = 882002
    uid = ensure_user(tid, 'Витя', language_code='ru')
    _run_reply(tid, 'daisy_01', 'Ты тупая шлюха', answers=('[MOOD:offended|-4] ладно.',))
    assert ms.get(uid, 'daisy_01')['score'] <= -2


def test_restricted_card_comes_every_time_at_level_1(monkeypatch):
    import main
    tid = 882003
    from services.user_service import ensure_user
    ensure_user(tid, 'Витя', language_code='ru')
    monkeypatch.setattr(main, 'is_adult_confirmed', lambda t: True)
    monkeypatch.setattr(config, 'UNCENSORED_UNLOCK_ENABLED', True, raising=False)
    got = [asyncio.run(main._uncensored_hint(tid, 'Раздевайся')) for _ in range(3)]
    assert all(got)                                      # no 5-turn promo cooldown any more
    assert asyncio.run(main._uncensored_hint(tid, 'как дела')) is None
    assert rb.UPSELL_EVERY_TURNS == 1


def test_paid_gift_ends_the_offence_and_tells_the_model():
    from services.user_service import ensure_user
    tid = 882004
    uid = ensure_user(tid, 'Витя', language_code='ru')
    for gift in ('bouquet', 'coffee'):
        ms.set_score(uid, 'daisy_01', -4, source='test')
        assert ms.get(uid, 'daisy_01')['state'] == 'offended'
        res = micro_gifts.apply(uid, 'daisy_01', gift)
        assert ms.get(uid, 'daisy_01')['state'] not in ('offended', 'angry') and res['reconcile'] is True
        assert 'обид' in micro_gifts.event_text(gift, res) and 'растопта' in micro_gifts.event_text(gift, res) or gift == 'coffee'
    ms.set_score(uid, 'daisy_01', -7, source='test')
    assert ms.clear_offense(uid, 'daisy_01') and ms.get(uid, 'daisy_01')['state'] == 'calm'


def test_prompt_has_length_hobbies_and_dictation_rules():
    from services import chat_service as cs
    b = cs.RU_SPEECH_BLOCK
    assert '~200 символов' in b and 'бокс' in b and 'чудик' in b and 'диктовки' in b
    from services import gift_shop_service as gs
    g = next(iter(gs.CATALOG.values())) if hasattr(gs, 'CATALOG') else None
    assert 'растопта' in gs.gift_scene(g) if g else True

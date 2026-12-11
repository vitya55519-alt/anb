"""V3.81.0: live Russian speech, name limit, «Романтика» borders by level, photo tiers."""
import asyncio
import random
from pathlib import Path

import pytest

from services import romance_bounds as rb
from services import text_sanitizer as ts

ROOT = Path(__file__).resolve().parents[1]
MAIN = (ROOT / 'main.py').read_text(encoding='utf-8')


def _run_reply(tid, char, text, name='Витя', answers=('ну привет',), nick_memory=None, history=()):
    from models.waifu_models import Base
    from services.db import engine
    Base.metadata.create_all(engine)
    from services import chat_service as cs, girl_of_day
    from services.llm_provider_service import LLMResult
    from services.memory_service import save_message
    from services.user_service import ensure_user
    cap, queue = [], list(answers)

    async def fake(messages, **kw):
        cap.append((messages, kw))
        return LLMResult(queue.pop(0) if len(queue) > 1 else queue[0], 'minimax', 'MiniMax-M3', True, '')
    old, old_cur = cs.generate_text, girl_of_day.current
    cs.generate_text = fake
    girl_of_day.current = lambda now=None: None
    try:
        uid = ensure_user(tid, name, language_code='ru')
        for role, content in history:
            save_message(uid, char, role, content)
        if nick_memory:
            from models.app_models import Memory
            from services.db import SessionLocal
            with SessionLocal() as s:
                s.add(Memory(user_id=uid, character_id=char, memory_key='name', content=nick_memory,
                             memory_type='fact', confidence=0.9, importance=0.9))
                s.commit()
        out = asyncio.run(cs.reply(tid, name, text, language_code='ru', character_id=char))
    finally:
        cs.generate_text, girl_of_day.current = old, old_cur
    return out, cap


def test_ru_block_ends_system_prompt_and_stays_short():
    from services import chat_service as cs, prompt_budget as pb
    _out, cap = _run_reply(880001, 'anna_01', 'привет, как дела')
    msgs = cap[0][0]
    assert msgs[0]['content'].rstrip().endswith(cs.RU_SPEECH_BLOCK.rstrip())
    assert pb.tokens(len(cs.RU_SPEECH_BLOCK.split('ЖИВОЕ ЗЕРКАЛО')[0])) <= 180   # V3.82.0: the humor block follows
    assert pb.breakdown(msgs)['total_tokens'] < 8000   # V3.103.0: +ГОЛОС ХАРАКТЕРА; was 13k before the diet; +active scene and style layer (V3.77.5)


def test_sanitizer_feminizes_first_person_only():
    assert ts.feminize('Понял, Витя.') == 'Поняла, Витя.'
    assert ts.feminize('я сам разберусь') == 'я сама разберусь'
    assert ts.feminize('Я рад, что ты тут') == 'Я рада, что ты тут'
    assert ts.feminize('Не понял, о чём ты.') == 'Не поняла, о чём ты.'
    for keep in ('Ты понял меня?', 'Он сказал правду', 'Витя понял тебя'):
        assert ts.feminize(keep) == keep


def test_name_limit_directive_trim_and_nick_link():
    prev = ['Привет, Витя', 'как дела']
    assert 'НЕ используй имя "Витя"' in ts.name_directive('Витя', prev)
    assert ts.name_directive('Витя', ['привет', 'как дела']) == ''
    assert ts.trim_name('Поняла, Витя. Ну расскажи', 'Витя', prev) == 'Поняла. Ну расскажи'
    assert ts.trim_name('Ты молодец, Витя!', 'Витя', prev) == 'Ты молодец!'
    assert ts.trim_name('Ты молодец, Витя!', 'Витя', ['привет']) == 'Ты молодец, Витя!'
    # the turn: the directive reaches the request, the template address is cut before saving / TTS
    out, cap = _run_reply(880002, 'anna_01', 'что делаешь', answers=('Поняла, Витя. Я дома.',),
                          history=[('user', 'привет'), ('assistant', 'Привет, Витя!')])
    assert any('НЕ используй имя "Витя"' in str(m.get('content')) for m in cap[0][0])
    assert out.startswith('Поняла.') and 'Витя' not in out
    # nickname and the real name are one person in the prompt
    _o, cap2 = _run_reply(880003, 'anna_01', 'привет', name='Фогель', nick_memory='Его зовут Витя')
    assert 'Telegram nickname: Фогель' in cap2[0][0][0]['content'] and 'Витя' in cap2[0][0][0]['content']


def test_restricted_detector_catches_blunt_asks_not_romance():
    for t in ('Раздевайся, я сейчас подойду', 'покажи сиськи', 'take off your dress', 'давай займёмся сексом',
              'fuck me'):
        assert rb.is_restricted_in_romance(t), t
    for t in ('ты красивая', 'хочу тебя обнять', 'хочу тебя поцеловать', 'как прошёл день', 'скучаю по тебе'):
        assert not rb.is_restricted_in_romance(t), t


def test_level1_romance_injects_stop_border_and_catches_consent_leak():
    out, cap = _run_reply(880004, 'anna_01', 'Раздевайся, я сейчас подойду',
                          answers=('Хорошо, раздеваюсь для тебя.', 'Ладно, снимаю платье.'))
    sysmsgs = [str(m['content']) for m in cap[0][0] if m['role'] == 'system']
    assert any('РОМАНТИКА — СЦЕНА (Уровень 1)' in c for c in sysmsgs)   # V3.105.0: positive, no «стоп»
    assert any('ТЕМП РОМАНТИКИ (знакомство' in c for c in sysmsgs)
    # both the first answer and the cooler retry (temperature 0.5) agreed: her own brush-off is sent
    assert len(cap) == 2 and cap[1][1]['temperature'] == rb.RETRY_TEMPERATURE
    assert not rb.consent_leak(out)
    assert out[1:] in {r[1:].rstrip('.') for r in rb._REFUSALS}   # casual_punctuation lowers the first letter, drops the final dot


def test_no_border_when_uncensored_mode_is_on():
    from services import explicit_mode
    from services.user_service import ensure_user
    tid = 880005
    ensure_user(tid, 'Витя', language_code='ru')
    from services import chat_service as cs
    orig = explicit_mode.is_on
    explicit_mode.is_on = lambda user: True
    try:
        _out, cap = _run_reply(tid, 'anna_01', 'Раздевайся, я сейчас подойду')
    finally:
        explicit_mode.is_on = orig
    sysmsgs = ' '.join(str(m['content']) for m in cap[0][0] if m['role'] == 'system')
    assert '[РОМАНТИКА — ' not in sysmsgs and 'ТЕМП РОМАНТИКИ' not in sysmsgs
    assert cs.RU_SPEECH_BLOCK.split('ЖИВОЕ ЗЕРКАЛО')[0] in sysmsgs   # the speech block still rides (V3.77.7: level line scrubbed)


def test_upsell_cooldown_one_per_five_turns():
    uid = 990001
    shown = [rb.upsell_due(uid, True)] + [rb.upsell_due(uid, True) for _ in range(4)]
    assert shown == [True] * 5            # V3.83.0: every blunt ask carries the card
    assert rb.upsell_due(uid, False) is False        # a normal message never shows the card
    assert 'rb.upsell_due(telegram_id' in MAIN and 'uncensored_hint_shown' in MAIN
    assert '_romance_restricted_photo' in MAIN


def test_photo_tiers_level_1_4_8_and_strict_negatives():
    from services import photo_tiers as pt
    assert [pt.tier_for_level(n) for n in (1, 2, 3, 4, 5, 6, 8, 10)] == \
        ['tier_1_2', 'tier_1_2', 'tier_3_5', 'tier_3_5', 'tier_3_5', 'tier_6_10', 'tier_6_10', 'tier_6_10']
    b1, b4, b8 = pt.tier_block(1, 'cafe'), pt.tier_block(4, 'cafe'), pt.tier_block(8, 'home')
    for word in ('lingerie', 'bikini', 'swimsuit', 'boudoir', 'underwear', 'nude'):
        assert word in b1
    assert 'sweater' in b1 and 'cocktail or evening dress' in b4 and 'silk robe' in b8
    assert 'bikini' not in pt.negatives(1, 'beach')   # a beach scene keeps its swimsuit
    from services import photo_service as ps
    for lvl, needle in ((1, 'BASE TIER 1-2'), (4, 'BASE TIER 3-5'), (8, 'BASE TIER 6-10')):
        req = ps.PhotoRequest(scene='cafe')
        assert needle in ps._build_prompt(req, 0, seedream=True, relationship_level=lvl)


def test_photo_pool_key_splits_by_tier_and_mode():
    from services import strip_game as sg
    keys = {sg._pick_idx('top', t, m) for t in ('tier_1_2', 'tier_3_5', 'tier_6_10') for m in ('base', 'unc')}
    assert len(keys) == 6 and min(keys) >= 1000      # never the legacy 0/1 rows
    assert sg._pick_idx('bottom') != sg._pick_idx('top')

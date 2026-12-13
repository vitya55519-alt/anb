"""V3.77.5: 40-line window + scene digest, passive background / active scene, adaptive pull."""
import asyncio
import re
from pathlib import Path

import config
from services import live_psyche as lp, scene_memory as sm
from services import chat_service as cs
from services.character_service import build_system_prompt, get_character

ROOT = Path(__file__).resolve().parents[1]
CHAT = (ROOT / 'services/chat_service.py').read_text()


def test_window_is_forty_lines():
    assert sm.WINDOW == 16 and config.HISTORY_TURNS_IN_PROMPT == 40   # V3.112.0
    assert cs.LLM_HISTORY_TAIL_MESSAGES == 16 and cs.LLM_HISTORY_TAIL_CHARS == 3500   # V3.112.0
    assert 'min(HISTORY_TURNS_IN_PROMPT, scene_memory.WINDOW)' in CHAT
    history = [{'role': 'assistant' if i % 2 else 'user', 'content': f'м{i}'} for i in range(100)]
    assert cs._cap_history_tail(history) == history[-16:]   # V3.112.0


def test_scene_digest_is_injected_before_psychology_and_pacing():
    i_mem = CHAT.index('scene_memory.block(scene_memory.get(')
    i_psy = CHAT.index('_lp.block(unc_on=')
    i_act = CHAT.index('_lp.active_scene(')
    i_ru = CHAT.index("_sys0 += '\\n\\n' + RU_SPEECH_BLOCK")
    assert i_mem < i_psy < i_act < i_ru
    assert "'scene_memory')" in CHAT and 'scene_memory.maybe_update' in CHAT


def test_digest_block_and_clip():
    assert sm.block('') == ''
    assert sm.block('- в кафе').startswith('[ДОЛГАЯ ПАМЯТЬ СЮЖЕТА]')
    assert len(sm.clip_words('слово ' * 500).split()) <= sm.MAX_WORDS + 1


def test_digest_updates_in_background_from_lines_leaving_the_window(monkeypatch, tmp_path):
    from services import db
    from models.app_models import Message
    from services.memory_service import save_message
    uid, cid = 987001, 'anna_test'
    with db.SessionLocal() as s:
        for i in range(sm.WINDOW + sm.UPDATE_EVERY + 2):
            s.add(Message(user_id=uid, character_id=cid, role='user' if i % 2 == 0 else 'assistant',
                          content=f'реплика номер {i} про кафе и обещание'))
        s.commit()
    seen = {}

    class R:
        text = '- они в кафе, он обещал позвонить, отношения тёплые, она ждёт звонка'

    async def fake(messages, **kw):
        seen['purpose'] = kw.get('purpose')
        seen['prompt'] = messages[-1]['content']
        return R()

    import services.llm_provider_service as llm
    monkeypatch.setattr(llm, 'generate_text', fake)
    assert asyncio.run(sm.maybe_update(uid, cid)) is True
    assert seen['purpose'] == 'scene_summary'
    assert 'реплика номер 0 ' in seen['prompt'] and 'реплика номер 57' not in seen['prompt']
    assert 'кафе' in sm.get(uid, cid)
    assert asyncio.run(sm.maybe_update(uid, cid)) is False     # nothing new left the window


def test_digest_does_not_run_for_short_chats():
    assert asyncio.run(sm.maybe_update(987002, 'nobody')) is False


def test_pacing_passive_vs_active():
    assert lp.pacing_mode(['да', 'ок', 'привет']) == 'passive'
    assert lp.pacing_mode(['я вышел из бара и пошёл к тебе по набережной, ветер сильный', 'и вот я стою у твоей двери и жду']) == 'active'
    assert 'веди сама' in lp.pacing_note(['хм', 'ок'], ['ну привет.'])
    assert 'без новых вопросов' in lp.pacing_note(['да', 'ок'], ['как ты?'])
    asked = lp.pacing_note(['пишу длинно и подробно про наш вечер у моря, как мы гуляли'], ['ну и что дальше?', 'ага'])
    assert 'без вопроса' in asked
    free = lp.pacing_note(['пишу длинно и подробно про наш вечер у моря, как мы гуляли'], ['ага.', 'ну да…'])
    assert 'раз в три сообщения' in free


def test_active_scene_background_repeat_guard():
    long_user = ['расскажи, как прошёл твой день в офисе, мне интересно всё до мелочей']
    note = lp.active_scene(long_user, ['мой муж опять задержался', 'ой, муж звонил'])
    assert '[АКТИВНАЯ СЦЕНА]' in note and 'Про мужа' in note
    assert 'Про мужа' not in lp.active_scene(['а что твой муж сказал про это, расскажи подробно'], ['мой муж опять задержался'])
    assert 'Про мужа' not in lp.active_scene(long_user, ['мужчины такие смешные'])


def test_prompt_has_passive_background_and_no_question_pressure():
    ch = get_character('anna_01') if True else None
    prompt = build_system_prompt(ch, 'rel', ['у неё есть муж'], character_id='anna_01')
    assert '[ПАССИВНЫЙ ФОН / АНКЕТА]' in prompt and 'не тема ответа' in prompt and 'АКТИВНАЯ СЦЕНА' in prompt
    assert 'вопрос, вызов, интрига или предложение' not in prompt
    assert 'конкретным вопросом про него и вас двоих' not in prompt


def test_style_layer_and_invariants_survive():
    b = lp.block(unc_on=True)
    for needle in ('4–10 слов', 'голосовом в Telegram', '«милый»', 'четыре-пять ходов', 'без звёздочек',
                   'Одно сообщение на ход', '«бот»'):
        assert needle in b, needle
    assert lp.block(romance=True).count('РИТМ И РЕЧЬ') == 1


def test_sampling_params_stay():
    assert cs.DIALOGUE_TEMPERATURE == 0.8
    src = (ROOT / 'services/llm_provider_service.py').read_text()
    assert 'DIALOGUE_FREQUENCY_PENALTY' in src and 'purpose == \'dialogue\' and DIALOGUE_FREQUENCY_PENALTY' in src


def test_reset_forgets_the_digest():
    assert 'SceneMemory' in (ROOT / 'services/memory_service.py').read_text()

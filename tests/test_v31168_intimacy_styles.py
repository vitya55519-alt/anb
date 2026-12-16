"""V3.116.8: «Без цензуры 18+» — five intimacy styles, pacing/freshness, prosody for TTS, DarkIdol sampling."""
import asyncio
import pathlib
import types

from services import arliai_route as ar, char_voice as cv, intimacy_style as ist

ROOT = pathlib.Path(__file__).resolve().parent.parent
CHAT = (ROOT / 'services' / 'chat_service.py').read_text(encoding='utf-8')
MAIN = (ROOT / 'main.py').read_text(encoding='utf-8')


def test_every_role_maps_to_one_of_five_styles():
    assert set(ist.INTIMACY_ARCHETYPE_STYLES) == {'gentle_sensual', 'bold_dirty_talk', 'dominant_mistress',
                                                  'shy_teasing', 'taboo_adrenaline'}
    for vid in cv.VOICES:
        assert ist.style_for(vid) in ist.INTIMACY_ARCHETYPE_STYLES, vid
    by_title = {cv.VOICES[v][1]: ist.style_for(v) for v in cv.VOICES}
    owner = {
        'gentle_sensual': ['Послушная кошечка', 'Заботливая хозяюшка', 'Ангел с чертовщинкой', 'Мечтательница'],
        'bold_dirty_talk': ['Грязный ротик', 'Дерзкая хулиганка', 'Безотказная развратница', 'Ненасытная', 'Порнозвезда'],
        'dominant_mistress': ['Властная госпожа', 'Грязная госпожа', 'Стерва-начальница', 'Холодная королева',
                              'Строгая полицейская'],
        'shy_teasing': ['Скромница', 'Колючая недотрога', 'Неприступная недотрога', 'Умница-ботанка'],
        'taboo_adrenaline': ['Развратная жена', 'Развратная мачеха', 'Развратная изменщица', 'Невеста накануне свадьбы'],
    }
    for style, titles in owner.items():
        for t in titles:
            assert by_title[t] == style, t


def test_taboo_status_and_defaults():
    assert ist.style_for('', 'mar_married') == 'taboo_adrenaline'
    assert ist.style_for('', 'mar_boyfriend') == 'taboo_adrenaline'
    assert ist.style_for('sub', 'mar_married') == 'gentle_sensual'          # his explicit pick wins
    assert ist.style_for('', 'mar_single') == ist.DEFAULT_STYLE
    assert ist.style_for('lover') == 'gentle_sensual' and ist.style_for('vampire') == 'dominant_mistress'


def test_pacing_block_and_anti_repeat_of_previous_opening():
    b = ist.block('dom', '', 'Ммм, облизываю губы и медленно опускаюсь ниже… «хочешь?»')
    assert b.startswith('INTIMACY STYLE — DOMINANT')
    assert '[INTIMACY_PACING_AND_FRESHNESS]' in b and 'PACING RULE: Do NOT rush straight to climax' in b
    assert 'ANTI-CLICHE RULE' in b and 'волна удовольствия накрывает' in b
    assert 'Do NOT start this response with the same action or verb used in your previous turn' in b
    assert '«облизываю губы и»' in b or '«облизываю губы' in b
    assert '[VOICE_PROSODY_MAXIMIZER]' in b and '6–12 words' in b and '«...»' in b
    assert ist.opening_words('«Ох, я прижимаюсь к тебе»') == 'прижимаюсь к тебе'
    assert ist.anti_repeat_line('') .endswith('previous turn.')


def test_block_goes_right_before_his_message_and_is_wired_for_uncensored_only():
    msgs = [{'role': 'system', 'content': 'S'}, {'role': 'assistant', 'content': 'a'}, {'role': 'user', 'content': 'u'}]
    out = ist.inject(msgs, ist.block('shy'))
    assert out[-2]['content'].startswith('INTIMACY STYLE — SHY') and out[-1]['role'] == 'user'
    assert len(ist.inject(out, ist.block('dom'))) == len(out)                # never twice
    assert 'if _unc_on:' in CHAT and '_ist.block(_voice_pick, novel_marital, _prev)' in CHAT


def test_tts_prep_cleans_stars_tags_emoji_and_quotes():
    t = ist.tts_prep('*дрожу*  «не останавливайся…» 🔥 [SCENE: спальня, вдвоём] хочу тебя 💦')
    assert '*' not in t and '[' not in t and '🔥' not in t and '💦' not in t and '  ' not in t
    assert '«не останавливайся…»' in t and 'хочу тебя.' in t
    assert ist.tts_prep('ты мой 🌹 милый') == 'ты мой. милый'
    assert '😂' in ist.tts_prep('ну ты даёшь 😂')                          # the humanizer laughs it
    assert ist.tts_prep('он сказал «иди сюда') == 'он сказал иди сюда'      # a half quote is dropped
    assert ist.tts_prep('<think>план</think>Иди ко мне [MOOD_DELTA: +1]') == 'Иди ко мне'
    assert 'tts_prep(text)' in MAIN


def test_darkidol_sampling(monkeypatch):
    assert ar.MODE_PARAMS['uncensored'] == {'temperature': 0.82, 'top_p': 0.90, 'frequency_penalty': 0.30,
                                            'presence_penalty': 0.15}
    assert ar.MODE_EXTRA['uncensored'] == {'min_p': 0.06, 'repetition_penalty': 1.10}
    seen = {}

    class _C:
        def __init__(self):
            self.chat = types.SimpleNamespace(completions=types.SimpleNamespace(create=self.create))

        async def create(self, **kw):
            seen.update(kw)
            msg = types.SimpleNamespace(content='ок')
            return types.SimpleNamespace(choices=[types.SimpleNamespace(message=msg, finish_reason='stop')])

    monkeypatch.setattr(ar, 'api_key', lambda: 'k')
    monkeypatch.setattr(ar, '_client', lambda key: _C())
    monkeypatch.setattr(ar, 'ARLI_DUO', True)
    monkeypatch.setattr(ar, '_model_ok', lambda name: True)
    ar.set_mode('uncensored')
    try:
        asyncio.run(ar.complete([{'role': 'user', 'content': 'hi'}]))
    finally:
        ar.set_mode('romance')
    assert seen['temperature'] == 0.82 and seen['frequency_penalty'] == 0.30
    assert seen['extra_body']['min_p'] == 0.06 and seen['extra_body']['repetition_penalty'] == 1.10
    assert seen['extra_body']['chat_template_kwargs']['enable_thinking'] is False

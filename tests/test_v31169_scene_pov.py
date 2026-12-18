"""V3.116.9: «🎬 Описать сцену» ([DETAILED_SCENE_MODE], [SCENE: …] state, TTS shortening) and
«👁️ Кадр от 1-го лица (POV)» (solo first-person Seedream frame)."""
import asyncio
import pathlib

from services import scene_mode, pov_photo, intimacy_style, arliai_route
from services.seedream_prompt import finalize

ROOT = pathlib.Path(__file__).resolve().parents[1]
HTML = (ROOT / 'webapp' / 'index.html').read_text(encoding='utf-8')
CHAT = (ROOT / 'services' / 'chat_service.py').read_text(encoding='utf-8')
MAIN = (ROOT / 'main.py').read_text(encoding='utf-8')


def test_scene_request_detector():
    assert scene_mode.is_scene_request('', flag=True)
    for t in ('Опиши сцену', 'а теперь РАСПИШИ ПОДРОБНО', 'опиши как мы лежим', 'давай по сюжету дальше',
              'расскажи подробно что ты чувствуешь', 'опиши обстановку'):
        assert scene_mode.is_scene_request(t), t
    assert not scene_mode.is_scene_request('привет, как дела?')
    assert not scene_mode.is_scene_request('а' * 200)       # long but no setting/action
    long_setting = ('Мы заходим в полутёмную комнату отеля, за окном дождь, я прижимаю тебя к стене и медленно '
                    'целую в шею, а свет от свечей дрожит на твоей коже, и ты тихо смеёшься мне в плечо, пока я снимаю с тебя платье')
    assert len(long_setting) > 180 and scene_mode.is_scene_request(long_setting)


def test_detailed_block_has_owner_lines():
    b = scene_mode.DETAILED_SCENE_BLOCK
    assert b.startswith('[DETAILED_SCENE_MODE]')
    assert 'DETAILED SCENE MODE ACTIVE: Write a vivid, atmospheric 2–3 paragraph scene description (600–900 characters)' in b
    assert 'Describe lighting, ambient sounds, textures, clothing or nudity state' in b
    assert 'Weave in 1–2 whispered or spoken lines in Russian quotes («...»)' in b
    assert 'Reflect the exact active world, current_location, and [ACTIVE NPC PARTNER] position if enabled.' in b
    assert '[SCENE:' in b


def test_scene_tag_split_and_strip():
    st, rest = scene_mode.split_tag('Свет приглушён… «иди ко мне»\n[SCENE: hotel room; he is on the bed; red lace]')
    assert st == 'hotel room; he is on the bed; red lace'
    assert '[SCENE' not in rest and rest.endswith('«иди ко мне»')
    st2, rest2 = scene_mode.split_tag('Текст.\n[SCENE: обрез')        # cut by the token cap
    assert st2 == '' and rest2 == 'Текст.'
    from services.chat_service import _clean
    assert 'SCENE' not in _clean('Я рядом, слышишь? [SCENE: kitchen; night]')


def test_scene_state_persists(tmp_path):
    from services import scene_memory
    from services.db import init_db
    init_db()
    scene_memory.save_state(7, 'anna', 'кухня; ночь; на ней только рубашка')
    assert scene_memory.get_state(7, 'anna') == 'кухня; ночь; на ней только рубашка'
    assert scene_memory.state_block('x').startswith('[ACTIVE SCENE STATE]')
    assert scene_memory.state_block('') == ''
    scene_memory.forget(7, 'anna')
    assert scene_memory.get_state(7, 'anna') == ''


def test_token_cap_lifted_only_on_scene_turn():
    assert arliai_route._cap() == arliai_route.MAX_TOKENS_CAP
    tok = scene_mode.ACTIVE.set(True)
    try:
        assert arliai_route._cap() == 1000
    finally:
        scene_mode.ACTIVE.reset(tok)
    assert 'min(_cap(), int(max_tokens or 0))' in (ROOT / 'services' / 'arliai_route.py').read_text(encoding='utf-8')


def test_short_rhythm_off_on_scene_turn():
    assert '6–12' in intimacy_style.block('dirty', '', '')
    assert '6–12' not in intimacy_style.block('dirty', '', '', scene=True)
    assert '_scene_turn' in CHAT and 'cap_sentences(answer, limit=4, hard=640)' in CHAT
    assert 'not _director and not _scene_turn' in CHAT


def test_tts_short():
    short = 'Короткая фраза.'
    assert scene_mode.tts_short(short) == short
    long = ('Комната тонет в полумраке. Свеча дрожит на тумбочке. Простыни прохладные. ' * 8
            + '«Иди ко мне, я жду» — шепчу я. Ещё немного текста про свет и дождь за окном.')
    out = scene_mode.tts_short(long)
    assert len(long) > 550 and len(out) <= 550
    assert out.startswith('Комната тонет в полумраке.')
    assert '«Иди ко мне, я жду»' in out
    assert 'tts_short(text)' in MAIN


def test_pov_prompt():
    p = pov_photo.build_pov_image_prompt('CAMERA/POSE: full body standing\nOUTFIT: red dress\nShe sits with him on a couch',
                                         nude=False, mood='offended')
    assert p.startswith('POV CAMERA')
    assert "first-person POV shot from viewer's perspective" in p and 'solo female subject only' in p
    assert 'reluctant pouty lips' in p and 'lace lingerie' in p and 'completely nude' not in p
    assert 'CAMERA/POSE' not in p and 'with him' not in p and 'OUTFIT: red dress' in p
    assert 'PLACE: a neutral intimate bedroom' in p
    p2 = pov_photo.build_pov_image_prompt('', nude=True, mood='aroused', world_place='forest')
    from services import mood_visual as _mv   # V3.116.35: a fresh face of her mood on every POV photo
    assert 'completely nude' in p2 and any(f in p2 for f in _mv.FACES['aroused']) and 'neutral intimate' not in p2
    assert pov_photo.wanted(True) and pov_photo.wanted(uncensored=True, photo_request=True)
    assert not pov_photo.wanted(uncensored=False, photo_request=True)


def test_finalize_applies_pov_and_negative():
    from services import my_world
    tok = pov_photo.POV.set({'nude': True, 'mood': 'happy'})
    try:
        out = finalize('CAMERA/POSE: selfie at arm length\nOUTFIT: jeans')
        from services import mood_visual as _mv
        assert out.startswith('POV CAMERA') and any(f in out for f in _mv.FACES['happy'])
        assert 'man in frame' in out and 'chin hidden behind chest' in out
        assert 'completely nude' not in out           # not a private frame -> no nudity
        t2 = my_world.PRIVATE_SCENE.set(True)
        try:
            assert 'completely nude' in finalize('CAMERA/POSE: selfie\nOUTFIT: lingerie')
        finally:
            my_world.PRIVATE_SCENE.reset(t2)
        edit = finalize('EDIT THE REFERENCE: keep the face')
        assert 'POV CAMERA' not in edit
    finally:
        pov_photo.POV.reset(tok)
    assert 'POV CAMERA' not in finalize('CAMERA/POSE: selfie')


def test_frontend_buttons_and_flags():
    assert 'id="wishScene"' in HTML and 'id="wishPov"' in HTML
    assert "'Описать сцену'" in HTML and "'Кадр от 1-го лица (POV)'" in HTML
    assert 'scene_description: true' in HTML and 'pov_mode: true' in HTML
    assert 'Object.assign({ character_id: chatId, text: text }, opts.flags || {})' in HTML
    assert "_scm.FLAG.set(bool(body.get('scene_description')))" in MAIN
    assert "_pvp.BUTTON.set(bool(body.get('pov_mode')))" in MAIN
    assert "scene='personal'" in MAIN and '_pvp2.POV.set(pov_ctx)' in MAIN


def test_pov_button_text_is_a_photo_request():
    from services.photo_service import parse_photo_request
    assert parse_photo_request('Покажи себя 👁️ — кадр от моего лица')
    assert not scene_mode.is_scene_request('Покажи себя 👁️ — кадр от моего лица')

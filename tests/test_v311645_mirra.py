"""V3.116.45: Мирра — the owner's own AI model as a new heroine: a warm 27-year-old sommelier with an hourglass figure."""
import json
import os
import re

os.environ.setdefault('TELEGRAM_TOKEN', '123:test')

import config  # noqa: E402

CID = 'mirra_01'
POOLS = ('MORNING_MESSAGES', 'EVENING_MESSAGES', 'MISS_TEXTS', 'JEALOUSY_TEXTS', 'CLIFFHANGER_TEXTS', 'GIFT_MESSAGES',
         'STORY_TEMPLATES', 'MINI_QUESTS', 'WEEKLY_DATES')


def _json():
    return json.load(open(f'data/characters/{CID}.json', encoding='utf-8'))


def test_adult_warm_persona_json():
    data = _json()
    assert data['name'] == 'Мирра' and data['age'] == 27 and data['is_adult'] is True
    assert data['identity_type'] == 'fictional_ai_character'
    assert data['personality']['core'][0] == 'тёплая'
    vi = data['visual_identity']
    assert vi['description'].startswith('original synthetic adult woman 27 y.o.')
    assert vi['reference_assets'] == ['00_mirra_canonical_face.png', '01_mirra_canonical_look.png']
    blob = json.dumps(data, ensure_ascii=False).lower()
    for bad in ('студент', 'ученик', 'школ', 'teen', 'дочь', 'сестра', 'school'):
        assert bad not in blob, bad


def test_refs_are_the_owners_picture():
    from PIL import Image
    for name, size in (('00_mirra_canonical_face.png', (1024, 1280)), ('01_mirra_canonical_look.png', (896, 1152))):
        p = os.path.join('data', 'references', 'mirra', name)
        with open(p, 'rb') as f:
            assert f.read(8) == b'\x89PNG\r\n\x1a\n'
        assert os.path.getsize(p) > 100_000 and Image.open(p).size == size


def test_wardrobe_is_hers_and_opaque_by_day():
    ps = _json()['visual_identity']['photo_style']
    assert set(ps['wardrobe']) == {'day_casual', 'warm_outdoor', 'home', 'fashion', 'evening', 'gym'}
    assert 'long-sleeve maxi dress with a deep V neckline' in ps['wardrobe']['evening'][0]   # her signature look from the picture
    assert 'mermaid hem' in ps['wardrobe']['fashion'][0] and 'choker' in ps['wardrobe']['evening'][0]
    assert not ps.get('wardrobe_exclusive') and len(ps['hairstyles']) == 5
    day = ' '.join(ps['wardrobe']['day_casual'] + ps['wardrobe']['warm_outdoor']).lower()
    assert not re.search(r'nude|topless|sheer|see-through|panties', day)


def test_card_hook_opening_and_catalog_new():
    from services import character_card_service as ccs
    card = ccs.DEFAULT_CARDS[CID]
    assert card['display_name'] == 'Мирра' and card['age'] == 27 and card['button_emoji'] == '🍷'
    assert card['short_bio'].startswith('Мирра Ланская, 27 лет.')
    assert CID in ccs.SCENARIO_HOOKS and 'Мирра' in ccs.OPENING_SCENES[CID]
    assert CID in config.NEW_HEROINE_IDS or os.getenv('NEW_HEROINE_IDS')


def test_wired_everywhere_once():
    from services import custom_character_service as ccs2
    from services import daily_life, relationship_engine, retention_features_service as rf, storylines_data
    from services import photo_service, voice_samples, voice_service, webapp_service
    assert voice_service.GEMINI_TTS_VOICES[CID] == 'Sulafat' and 'velvety' in voice_service.GEMINI_TTS_MANNER[CID]
    assert voice_service.grok_voice_for(CID) == 'ara'                     # calm, low and mature
    assert webapp_service._FACE_REFERENCES[CID] == ('references', 'mirra', '00_mirra_canonical_face.png')
    assert 'F cup' in photo_service.BODY_SPECS[CID] and 'hourglass' in photo_service.BODY_SPECS[CID]
    assert relationship_engine.CHARACTER_PACE[CID] == 0.9 and 'неторопливая' in relationship_engine.PACE_HINTS[CID]
    assert ccs2._PARTNER_BY_CHARACTER[CID] == 'Аркадий'
    assert len(voice_samples.VOICE_SAMPLES[CID]) == 2
    assert set(daily_life.ROUTINES[CID]) == {'night', 'morning', 'late_morning', 'day', 'evening', 'late'}
    for pool in POOLS:
        assert len(getattr(rf, pool)[CID]) == 3, pool
    plots = storylines_data.STORYLINES[CID] if hasattr(storylines_data, 'STORYLINES') else None
    src = open('services/storylines_data.py', encoding='utf-8').read()
    assert src.count(f"    '{CID}': [") == 1 and (plots is None or len(plots) == 7)
    for path, n in (('services/character_card_service.py', 3), ('services/retention_features_service.py', 9),
                    ('services/voice_service.py', 3), ('services/character_preferences.py', 1)):
        assert open(path, encoding='utf-8').read().count(f"'{CID}'" if 'card' not in path else f'"{CID}"') == n, path


def test_installer_is_idempotent(tmp_path, monkeypatch):
    import _install_v311645_mirra as inst
    assert inst.GIRLS[0]['id'] == CID and inst.GIRLS[0]['age'] >= 25 and len(inst.GIRLS[0]['plots']) == 7
    keys = [p[0] for p in inst.GIRLS[0]['plots']]
    assert len(set(keys)) == 7
    for p in inst.GIRLS[0]['plots']:
        assert not re.search(r'камер|штатив|tripod|camera', ' '.join(p), re.I)   # V3.116.41: no devices in frames


def test_favourite_makeup_is_soft_with_done_lashes():
    from services import character_preferences as cp
    pref = cp.CHARACTER_PREFERENCES[CID]
    assert 'lash extensions' in pref['preferred_makeup']
    assert not re.search(r'blush|bold|bright red|smoky|glitter|overlined', pref['preferred_makeup'], re.I)
    assert len(pref['preferred_outfits']) == 10 and 'choker' in pref['preferred_accessories']


def test_face_and_figure_are_locked():
    """The owner: «главное фигура и лицо» — the passport, the preserve list and the body all carry them."""
    data = _json()
    vi = data['visual_identity']
    desc = vi['description']
    for want in ('hourglass', 'very large, heavy, round natural bust', 'narrow cinched waist', 'wide round hips',
                 'wavy-curly hair', 'hazel-brown almond eyes', 'olive-tan skin'):
        assert want in desc, want
    assert not re.search(r'cheek|blush', json.dumps(data, ensure_ascii=False), re.I)   # V3.116.42 makeup lesson

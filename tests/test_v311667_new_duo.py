"""V3.116.67: Николь (26, night-radio host) and Адель (28, redhead art director) — the owner's own AI pictures."""
import json
import os
import re

import pytest

os.environ.setdefault('TELEGRAM_TOKEN', '123:test')

import config  # noqa: E402

GIRLS = {
    'nicole_01': dict(name='Николь', age=26, emoji='🎙', folder='nicole', voice='Despina', ara=True, pace=1.0,
                      partner='Эрик', core0='чувственная', bio='Николь Ли, 26 лет.',
                      look=('jet-black hair', 'dark-brown almond eyes', 'porcelain skin')),
    'adel_01': dict(name='Адель', age=28, emoji='💚', folder='adel', voice='Gacrux', ara=False, pace=1.1,
                    partner='Родион', core0='уверенная', bio='Адель Рябова, 28 лет.',
                    look=('crimson-red hair', 'bright green eyes', 'freckles')),
}
POOLS = ('MORNING_MESSAGES', 'EVENING_MESSAGES', 'MISS_TEXTS', 'JEALOUSY_TEXTS', 'CLIFFHANGER_TEXTS', 'GIFT_MESSAGES',
         'STORY_TEMPLATES', 'MINI_QUESTS', 'WEEKLY_DATES')


def _json(cid):
    return json.load(open(f'data/characters/{cid}.json', encoding='utf-8'))


@pytest.mark.parametrize('cid', list(GIRLS))
def test_adult_persona_json(cid):
    g, data = GIRLS[cid], _json(cid)
    assert data['name'] == g['name'] and data['age'] == g['age'] and data['age'] >= 25 and data['is_adult'] is True
    assert data['identity_type'] == 'fictional_ai_character'
    assert data['personality']['core'][0] == g['core0']
    vi = data['visual_identity']
    assert vi['description'].startswith(f"original synthetic adult woman {g['age']} y.o.")
    assert vi['reference_assets'] == [f"00_{g['folder']}_canonical_face.png", f"01_{g['folder']}_canonical_look.png"]
    for want in g['look']:
        assert want in vi['description'] or want in json.dumps(vi), want
    blob = json.dumps(data, ensure_ascii=False).lower()
    for bad in ('студент', 'ученик', 'школ', 'teen', 'дочь', 'сестра', 'school'):
        assert bad not in blob, bad
    assert not re.search(r'cheek|blush|smoky', blob)   # V3.116.42: no red cheeks


@pytest.mark.parametrize('cid', list(GIRLS))
def test_refs_are_the_owners_picture(cid):
    from PIL import Image
    folder = GIRLS[cid]['folder']
    face = os.path.join('data', 'references', folder, f'00_{folder}_canonical_face.png')
    look = os.path.join('data', 'references', folder, f'01_{folder}_canonical_look.png')
    for p in (face, look):
        with open(p, 'rb') as f:
            assert f.read(8) == b'\x89PNG\r\n\x1a\n'
        assert 100_000 < os.path.getsize(p) < 3_000_000
    assert Image.open(face).size == (1024, 1280)
    assert max(Image.open(look).size) <= 1600


@pytest.mark.parametrize('cid', list(GIRLS))
def test_wardrobe_is_hers_and_opaque_by_day(cid):
    ps = _json(cid)['visual_identity']['photo_style']
    assert set(ps['wardrobe']) == {'day_casual', 'warm_outdoor', 'home', 'fashion', 'evening', 'gym'}
    day = ' '.join(ps['wardrobe']['day_casual'] + ps['wardrobe']['fashion']).lower()
    assert not re.search(r'nude|topless|see-through|panties', day)
    assert len(ps['hairstyles']) == 4


@pytest.mark.parametrize('cid', list(GIRLS))
def test_card_hook_opening_and_catalog_new(cid):
    from services import character_card_service as ccs
    g, card = GIRLS[cid], ccs.DEFAULT_CARDS[cid]
    assert card['display_name'] == g['name'] and card['age'] == g['age'] and card['button_emoji'] == g['emoji']
    assert card['short_bio'].startswith(g['bio'])
    assert cid in ccs.SCENARIO_HOOKS and g['name'] in ccs.OPENING_SCENES[cid]
    assert cid in config.NEW_HEROINE_IDS or os.getenv('NEW_HEROINE_IDS')


@pytest.mark.parametrize('cid', list(GIRLS))
def test_wired_everywhere_once(cid):
    from services import custom_character_service as ccs2
    from services import daily_life, relationship_engine, retention_features_service as rf
    from services import photo_service, voice_samples, voice_service, webapp_service
    g = GIRLS[cid]
    assert voice_service.GEMINI_TTS_VOICES[cid] == g['voice']
    assert (voice_service.grok_voice_for(cid) == 'ara') is g['ara']
    assert webapp_service._FACE_REFERENCES[cid] == ('references', g['folder'], f"00_{g['folder']}_canonical_face.png")
    assert 'F cup' in photo_service.BODY_SPECS[cid]
    assert relationship_engine.CHARACTER_PACE[cid] == g['pace'] and g['name'] in relationship_engine.PACE_HINTS[cid]
    assert ccs2._PARTNER_BY_CHARACTER[cid] == g['partner']
    assert len(voice_samples.VOICE_SAMPLES[cid]) == 2
    assert set(daily_life.ROUTINES[cid]) == {'night', 'morning', 'late_morning', 'day', 'evening', 'late'}
    for pool in POOLS:
        assert len(getattr(rf, pool)[cid]) == 3, pool
    src = open('services/storylines_data.py', encoding='utf-8').read()
    assert src.count(f"    '{cid}': [") == 1
    for path, n in (('services/character_card_service.py', 3), ('services/retention_features_service.py', 9),
                    ('services/voice_service.py', 3 if g['ara'] else 2), ('services/character_preferences.py', 1)):
        assert open(path, encoding='utf-8').read().count(f"'{cid}'" if 'card' not in path else f'"{cid}"') == n, path


def test_installer_plots_and_partners():
    import _install_v311667_duo as inst
    assert [g['id'] for g in inst.GIRLS] == list(GIRLS)
    for g in inst.GIRLS:
        assert g['age'] >= 25 and len(g['plots']) == 7 and len({p[0] for p in g['plots']}) == 7
        for p in g['plots']:
            assert not re.search(r'камер|штатив|tripod|camera', ' '.join(p), re.I)   # V3.116.41: no devices in frames
    from services import custom_character_service as ccs2
    partners = list(ccs2._PARTNER_BY_CHARACTER.values())
    for g in GIRLS.values():
        assert partners.count(g['partner']) == 1, g['partner']


@pytest.mark.parametrize('cid', list(GIRLS))
def test_favourite_makeup_is_soft_with_done_lashes(cid):
    from services import character_preferences as cp
    pref = cp.CHARACTER_PREFERENCES[cid]
    assert 'lash extensions' in pref['preferred_makeup']
    assert not re.search(r'blush|bold|bright red|smoky|glitter|overlined|cheek', pref['preferred_makeup'], re.I)
    assert len(pref['preferred_outfits']) == 10

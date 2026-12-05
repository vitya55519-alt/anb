import json
import pathlib

from services import long_form, photo_service as ps, private_photo_service as pps, seedream_prompt as sp

ROOT = pathlib.Path(__file__).resolve().parent.parent


def test_long_form_trigger_ru_en():
    for t in ('расскажи подробно как мы доехали', 'опиши в деталях', 'как мы доехали?',
              'tell me in detail', 'describe everything', 'Tell me everything'):
        assert long_form.wants_detail(t), t
    assert not long_form.wants_detail('привет как дела')
    assert 'DETAILED LONG-FORM STORYTELLING' in long_form.LONG_FORM_BLOCK
    assert 900 <= long_form.LONG_FORM_TOKENS <= 1200
    src = (ROOT / 'services/chat_service.py').read_text()
    assert 'long_form.LONG_FORM_BLOCK' in src and 'long_form.LONG_FORM_TOKENS' in src


def test_cosplay_new_outfits_and_student_is_adult():
    ids = {c['id']: c for c in pps.COSPLAY_CHARACTERS}
    for k in ('nurse', 'maid', 'police', 'bunny', 'catwoman', 'office', 'elf_princess',
              'vampire', 'flight_attendant', 'student'):
        assert k in ids and ids[k]['name_en'], k
    assert '21+' in ids['student']['name'] and 'adult' in ids['student']['outfit']
    main = (ROOT / 'main.py').read_text()
    assert "'student': ('🎓 Студентка (21+)'" in main and "'vampire'" in main and "'stewardess'" in main


def test_lingerie_styles_and_colors():
    types = {t['id']: t for t in pps.PRIVATE_PHOTO_CATEGORIES['lingerie']['types']}
    for k in ('corset_garter', 'mesh_bodysuit', 'harness', 'silk_slip', 'sheer_robe', 'leather_set', 'sporty', 'micro'):
        assert types[k]['prompt'] and types[k]['name_en']
    colors = {c['id'] for c in pps.LINGERIE_COLORS}
    assert {'champagne', 'dustypink', 'deeppurple', 'leopard', 'emerald', 'burgundy'} <= colors


def test_fantasy_dense_clothing_priority():
    req = pps.PrivatePhotoRequest(category='fetish', type_id='x', location_id='', mood_id='random',
                                  theme='she wears a white wedding dress in a church')
    p = pps.build_private_photo_prompt(req, None, use_reference=True)
    assert 'CLOTHING PRIORITY' in p and 'nightgown, lingerie, sheer fabric, transparent clothes, see-through' in p
    assert 'visible natural nipples' not in p
    req2 = pps.PrivatePhotoRequest(category='fetish', type_id='x', location_id='', mood_id='random',
                                   theme='wedding dress, sheer lingerie underneath')
    assert 'CLOTHING PRIORITY' not in pps.build_private_photo_prompt(req2, None, use_reference=True)


def test_bust_anchor_everywhere():
    assert 'large natural breasts' in ps.bust_lock_line('milana_01')
    assert 'full bust' in ps.bust_lock_line('zlata_01')
    for w in ('flat chest', 'small breasts', 'uneven breasts'):
        assert w in sp.UNIFIED_NEGATIVE
    blob = (ROOT / 'services/photo_service.py').read_text() + ''.join(
        f.read_text() for f in (ROOT / 'data/characters').glob('*.json'))
    for bad in ('petite hourglass', 'petite curvy', 'modest bust', 'petite bust', 'slim bust'):
        assert bad not in blob, bad

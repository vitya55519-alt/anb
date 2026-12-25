"""V3.116.30: duo photos — the second heroine looks like herself, both outfits fit the place and the closeness level;
scene looks follow the closeness level; «Клиника: грудь» in the body shop."""
import asyncio
import random
import re
from pathlib import Path

from services import photo_service as ps
from services import private_photo_service as pps
from services.seedream_prompt import finalize

ROOT = Path(__file__).resolve().parent.parent


def _duo_prompt(scene, level=2, spicy=0, location=''):
    req = ps.PhotoRequest(scene=scene, with_guest='snezhana_01', spicy_level=spicy, location=location)
    gb = ps._guest_photo_block('zhanna_01', 'snezhana_01', location or ps.SCENES.get(scene, ps.SCENES['selfie']))
    p = ps._build_prompt(req, 0, seedream=True, relationship_level=level, character_id='zhanna_01', duo_block=gb)
    return pps._fit_spicy_prompt(ps.no_phone_frame(finalize(p)))


def test_traits_keep_the_hair_and_whole_items():
    z = ps._appearance_traits_en('zhanna_01')
    assert z.startswith('very long sleek straight chestnut-brown hair')      # the hair is never cut off any more
    assert 'almond-shaped light blue-grey eyes' in z and len(z) <= ps.DUO_TRAITS_CHARS
    s = ps._appearance_traits_en('snezhana_01', ps.DUO_TRAITS_FULL)
    assert 'platinum blonde' in s and 'blue-grey eyes' in s and 'pink lips' in s and 'hourglass' in s
    assert 'cardigans' not in ps._appearance_traits_en('alisa_01', ps.DUO_TRAITS_FULL)   # clothes never ride as a trait
    assert ps._appearance_traits_en('zhanna_01', ps.DUO_ANCHOR_CHARS).startswith('very long sleek straight chestnut')


def test_duo_refs_are_one_face_each():
    src = (ROOT / 'services' / 'photo_service.py').read_text(encoding='utf-8')
    leg = src[src.index('async def _run_spicy_set('):src.index('async def _run_spicy_set(') + 4000]
    assert "{request.with_guest}?i=0'" in leg and "{request.with_guest}?i=1'" not in leg
    lock = ps.duo_refs_lock('zhanna_01', 'snezhana_01', 'a pink sports bra', 'a black sports bra')
    zn, sn = ps._character_display_name_safe('zhanna_01'), ps._character_display_name_safe('snezhana_01')
    assert f'reference image 1 is the face of {zn}' in lock and f'reference image 2 is the face of {sn}' in lock
    assert 'FACE references only' in lock and 'snow' in lock
    assert f'{sn} wears: a pink sports bra.' in lock and f'{zn} wears: a black sports bra.' in lock
    assert 'images 3–4' not in ps._guest_photo_block('zhanna_01', 'snezhana_01')


def test_place_kinds():
    assert ps.duo_place_kind('gym') == 'gym' and ps.duo_place_kind('yoga') == 'gym'
    assert ps.duo_place_kind('beach') == 'swim' and ps.duo_place_kind('pool') == 'swim'
    assert ps.duo_place_kind('spa') == 'sauna' and ps.duo_place_kind('club') == 'evening'
    assert ps.duo_place_kind('cafe') == 'day' and ps.duo_place_kind('selfie', 'her cozy bedroom') == 'home'
    assert ps.duo_place_kind('selfie', 'a modern gym with mirrors') == 'gym'


def test_duo_outfits_fit_the_place_and_level():
    for seed in range(30):
        rng = random.Random(seed)
        left, right = ps.duo_outfits('a deep V-neck top, a tight pencil skirt, sheer black stockings, athletic sneakers',
                                     place='gym', rng=rng)
        assert left in ps.DUO_PLACE_POOLS['gym'] and right in ps.DUO_PLACE_POOLS['gym'] and left != right
        assert not (ps._outfit_colors(left) & ps._outfit_colors(right))
        left, right = ps.duo_outfits('a red silk dress', place='swim', host_fixed=True, rng=rng)
        assert left == 'a red silk dress' and right in ps.DUO_PLACE_POOLS['swim'] and 'red' not in right
        _, right = ps.duo_outfits('', place='swim', modest=True, rng=rng)
        assert right in ps.DUO_PLACE_POOLS_MODEST['swim'] and 'bikini' not in right
    # a sports bra or sheer stockings are not «intimate» — only real underwear/nudity
    assert not ps.DUO_INTIMATE.search('a black sports bra and leggings, sheer black stockings')
    assert ps.DUO_INTIMATE.search('a black lacy lingerie set')


def test_gym_duo_prompt_after_the_length_cap():
    f = _duo_prompt('gym', level=2)
    # names may be transliterated by finalize (Жанна -> Zhanna): check the structure, not the spelling
    assert len(f) <= pps.SPICYAPI_PROMPT_MAX
    assert re.search(r'Girl 1: \w+ \(left\) — very long sleek straight chestnut-brown hair', f)
    assert re.search(r'Girl 2: \w+ \(right\) — very long platinum blonde hair', f)
    refs = next(l for l in f.split('\n') if l.startswith('TWO WOMEN REFS:'))
    assert 'FACE references only' in refs and 'reference image 2 is the face of' in refs
    worn = re.findall(r'(\w+) wears: ([^.]+)\.', refs)
    assert len(worn) == 2
    # her own gym outfit stays when it fits; otherwise both come from the gym pools — never a dress or a robe
    assert all(ps._duo_fits_place(w, 'gym') for _, w in worn), worn
    assert not re.search(r'\b(dress|robe|silk|stockings|heels)\b', refs.split('wears:')[1])
    assert 'images 3–4' not in f
    assert 'from reference image 2' in f or 'HARD SUBJECT LOCK' not in f
    assert 'She is completely alone' not in f


def test_solo_prompt_untouched():
    p = ps._build_prompt(ps.PhotoRequest(scene='gym'), 0, seedream=True, relationship_level=2, character_id='zhanna_01')
    assert 'TWO WOMEN' not in p and 'the only person in the photo' in p


def test_night_light_follows_the_place():
    night = 'late night: dim warm bedside or lamp light, deep dark night outside the window, no daylight anywhere'
    assert 'bedside' not in ps.place_light(night, 'gym')
    assert 'bedside' in ps.place_light(night, 'bedroom', 'her cozy bedroom')
    assert ps.place_light('bright daytime light', 'gym') == 'bright daytime light'


def test_hot_duo_sends_the_guest_face(monkeypatch):
    seen = {}

    async def fake_render(model, prompt, refs, scene=''):
        seen['refs'] = list(refs)
        return b'img'

    monkeypatch.setattr(pps, '_spicyapi_render', fake_render)
    monkeypatch.setattr(pps, 'SPICYAPI_KEY', 'k')
    req = pps.PrivatePhotoRequest(category='lingerie', type_id='x', location_id='', mood_id='', character_id='zhanna_01',
                                  guest_id='snezhana_01')
    asyncio.run(pps.generate_private_photo_real(req, '', 'prompt'))
    assert seen['refs'][0].endswith('/webapp/photo/zhanna_01?i=0') and seen['refs'][1].endswith('/webapp/photo/snezhana_01?i=0')
    asyncio.run(pps.generate_private_photo_nude(req, 'prompt'))
    assert len(seen['refs']) == 2 and seen['refs'][1].endswith('snezhana_01?i=0')
    solo = pps.PrivatePhotoRequest(category='lingerie', type_id='x', location_id='', mood_id='', character_id='zhanna_01')
    asyncio.run(pps.generate_private_photo_real(solo, '', 'prompt'))
    assert seen['refs'][1].endswith('zhanna_01?i=1')
    main = (ROOT / 'main.py').read_text(encoding='utf-8')
    assert 'req.guest_id = duo_guest' in main and 'duo_refs_lock(character_id, duo_guest)' in main


def test_scene_looks_follow_the_closeness_level():
    from data import scene_outfits as SO
    # V3.116.80: a look of its own on every level 1..10
    assert [SO.look_step(lv) for lv in (0, 1, 2, 6, 10, 15)] == [1, 1, 2, 6, 10, 10]
    assert SO.look_step(None) == 3
    assert set(SO.LEVEL_LOOKS) == set(SO.SCENE_PHOTO_OUTFITS)
    r = SO.resolve_scene_outfit
    gym1 = r('gym_workout', 'romance', 'scene_auto', level=1)
    gym4 = r('gym_workout', 'romance', 'scene_auto', level=4)
    gym7 = r('gym_workout', 'romance', 'scene_auto', level=7)
    assert gym1[1] == 'Футболка и леггинсы' and gym7[1] != gym4[1] != gym1[1]
    assert r('gym_workout', 'romance', 'scene_auto', level=3)[1] == 'Спортивный топ и леггинсы'
    assert r('gym_workout', 'romance', 'scene_auto', level=6)[1] == 'Спортивный топ и шортики'
    assert r('gym_workout', 'uncensored_18', 'scene_auto', level=5)[1].endswith('(18+)')
    assert SO.next_look('gym_workout', 2, False) == ('Спортивный топ и леггинсы', 3)
    assert SO.next_look('gym_workout', 10, False) == ('', 0)
    assert SO.next_look('gym_workout', 5, True) == ('Спортивный топ и шортики (18+)', 6)
    # the modest step never shows underwear, so it never moves the frame to the lingerie gate
    from services import wardrobe180 as W
    for sid, (modest, _close) in SO.LEVEL_LOOKS.items():
        assert not W._LINGERIE_RE.search(modest[1]) and not W._NUDE_RE.search(modest[1]), sid
        assert not W._NUDE_RE.search(_close[1]), sid
    html = (ROOT / 'webapp' / 'index.html').read_text(encoding='utf-8')
    assert 'sc.outfit_next_ru' in html and 'ps-next' in html


def test_clinic_bust_in_the_body_shop():
    from services import body_fx as B
    it = next(i for i in B.ORDINARY if i['id'] == 'clinic_bust')
    assert it['title'] == 'Клиника: грудь' if 'title' in it else True
    assert it['kind'] == 'perm' and it['fx'] == {'bust': 3}   # V3.116.35: a clinic operation is +3

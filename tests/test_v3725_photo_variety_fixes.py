import re
from services import scene_variety as sv
from services import photo_service as ps


def test_every_scene_mapped_to_one_of_seven_tags():
    for scene in ps.SCENES:
        assert sv.SCENE_TAG_MAP.get(scene) in sv.TAGS, scene
    assert len(sv.TAGS) == 7


def test_no_stockings_on_jeans_or_leggings():
    out = sv.conflict_guard('high-waist jeans and a ribbed top, black stockings, garter belt')
    assert not re.search(r'stocking|garter', out, re.I)
    keep = sv.conflict_guard('a black pencil skirt, sheer thin stockings')
    assert 'stockings' in keep


def test_barefoot_scenes_lock_footwear():
    for scene in ('beach', 'pool', 'yacht', 'spa', 'yoga', 'bedroom'):
        out = sv.lock_footwear('bikini, black boots, stockings', scene)
        assert 'barefoot' in out and 'no boots' in out and 'no heels' in out
        assert not re.search(r'black boots', out)
    assert 'sneakers' in sv.lock_footwear('leggings', 'gym')
    assert 'high heels' in sv.lock_footwear('skirt', 'office')


def test_baggy_dress_banned():
    out = sv.conflict_guard('a grey dress, casual dress and long dress')
    assert not re.search(r'grey dress|casual dress|long dress', out)
    block = sv.enrich_scene_prompt('park', 1, 'c', 'base')
    assert 'no baggy dress' in block and 'no frumpy clothes' in block
    assert 'strictly two legs and two arms' in block


def test_selfie_only_for_selfie_scenes():
    assert sv.allow_selfie('selfie') and sv.allow_selfie('mirror') and sv.allow_selfie('car')
    assert not sv.allow_selfie('park')
    park = sv.enrich_scene_prompt('park', 1, 'c', 'base')
    # V3.116.33: the camera is described (a tripod two metres away) instead of «no selfie» — the word drew the arm
    assert 'candid third-person photograph' in park and 'two metres away' in park and 'tripod' not in park and 'selfie' not in park.lower()
    assert 'candid third-person' not in sv.enrich_scene_prompt('selfie', 1, 'c', 'base')


def test_yoga_and_gym_real_exercises():
    yoga = sv.enrich_scene_prompt('yoga', 1, 'c', 'base')
    assert 'yoga' in yoga and 'no bed' in yoga and 'barefoot' in yoga
    gym = ' '.join(sv.SPORT_POSES['gym'])
    assert 'squat' in gym and 'deadlift' in gym


def test_office_combos_and_beach_outfits():
    assert len(sv._OFFICE) >= 6 and all('stockings' in x for x in sv._OFFICE)
    out = sv.sanitize_wardrobe('', 'beach', character_id='c')
    assert 'bikini' in out and 'barefoot' in out


def test_outfit_anti_repeat_last_five():
    seen = [sv.build_outfit('office', 'office', 7, 'anti') for _ in range(5)]
    assert len(set(seen)) == 5


def test_time_slots():
    assert sv.time_slot(10) == 'morning'
    assert sv.time_slot(14) == 'day'
    assert sv.time_slot(20) == 'evening'
    assert sv.time_slot(2) == 'night'
    day = sv.enrich_scene_prompt('home', 1, 'c', 'base', local_hour=14)
    assert 'no bed' in day


def test_passion_home_is_seductive_but_not_nude():
    outs = {sv.build_outfit('home', 'home_cozy', 1, 'p%d' % i, passion=True) for i in range(6)}
    assert all(not re.search(r'nude|topless|naked', o) for o in outs)


def test_prompt_integration_has_guards():
    req = ps.PhotoRequest(scene='beach', clothing='jeans, black stockings, boots')
    prompt = ps._build_prompt(req, 0, seedream=True, character_id=ps.CHARACTER_ID)
    assert 'FOOTWEAR LOCK' in prompt and 'no baggy dress' in prompt
    assert 'jeans' not in prompt.split('WARDROBE:')[1].split('\n')[0]

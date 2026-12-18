import random
import re

from services import photo_service as ps
from services.output_sanitizer import sanitize_for_output, strip_service_tags
from services.uncensored_unlock import prompt_block

NUDE = re.compile(r'\b(fully nude|naked|topless|nude)\b', re.I)


def _p(**kw):
    return ps._build_prompt(ps.PhotoRequest(**kw), 0, seedream=True, relationship_level=1,
                            character_id='lexi_01', duo_block='')


def test_storytelling_block_in_prompt_solo_and_duo():
    for duo in (False, True):
        p = prompt_block('Регина', duo=duo, user_name='Витя')
        assert 'EXPLICIT STORYTELLING & GRAPHIC RETELLING' in p
        assert '3–4 dense sentences' in p and 'Витя' in p and '{user_name}' not in p
        assert 'DO NOT ask clarifying questions' in p


def test_sanitizer_cjk_and_duplicate_name():
    for fn in (strip_service_tags, sanitize_for_output):
        assert fn('перед ним跪?') == 'перед ним?'
        assert fn('Милана: Милана: Не торопись') == 'Милана: Не торопись'
        assert fn('Лекси: Лекси: Лекси: привет') == 'Лекси: привет'
    assert strip_service_tags('Милана: Не торопись') == 'Милана: Не торопись'


def test_public_location_has_no_nudity_and_baggy_negative():
    assert ps.location_type('cafe') == 'public' and ps.location_type('bedroom_intimate') == 'private'
    for scene in ('cafe', 'park', 'street', 'restaurant', 'bar'):
        p = _p(scene=scene)
        pos = re.split(r'\nAvoid', p, maxsplit=1)[0]
        assert not any(NUDE.search(x) for x in ps.PUBLIC_WARDROBE_POOL)
        assert 'baggy clothes' in p and 'baggy dress' in p and 'frumpy' in p
        assert 'full nudity' in p
        assert 'fully nude' not in pos.lower()


def test_wardrobe_pool_is_level_free_and_random_without_repeat():
    for level in (1, 3, 6):
        pool = ps._wardrobe_pool('cafe', level, 'summer', character_id='')
        assert set(ps.PUBLIC_WARDROBE_POOL) <= set(pool)
    assert ps._wardrobe_pool('cafe', 1, 'summer') == ps._wardrobe_pool('cafe', 6, 'summer')
    priv = ps._wardrobe_pool('lingerie', 1, 'summer')
    assert 'a black lacy lingerie set' in priv and 'fully nude' not in priv
    assert 'fully nude' in ps._wardrobe_pool('nude', 1, 'summer')
    # the pool offers 8 distinct public looks, the history filter keeps the last ones out
    assert len(set(ps.PUBLIC_WARDROBE_POOL)) >= 8


def test_duo_same_openness_different_clothes_and_anchors():
    for intimate in (False, True):
        for seed in range(20):
            host = 'a red silk robe slipping off her shoulders' if intimate else 'a fitted bodycon dress'
            left, right = ps.duo_outfits(host, intimate=intimate, rng=random.Random(seed))
            pool = ps.PRIVATE_WARDROBE_POOL if intimate else ps.PUBLIC_WARDROBE_POOL
            assert right in pool and left != right
            if intimate:
                assert 'red' not in right
    p = _p(scene='cafe', with_guest='alisa_01', clothing='a fitted bodycon dress')
    assert 'Woman on the left (' in p and 'Woman on the right (' in p
    assert 'same level of openness' in p and 'Strictly different outfits' in p
    left_part = p.split('Woman on the left (')[1].split('Woman on the right (')[0]
    right_part = p.split('Woman on the right (')[1]
    assert 'wearing' in left_part and 'wearing' in right_part
    assert ps._appearance_traits_en('alisa_01', ps.DUO_ANCHOR_CHARS) in right_part
    assert ps._appearance_traits_en('lexi_01', ps.DUO_ANCHOR_CHARS) in left_part
    assert 'matching outfits' in p and 'baggy dress' in p

import services.photo_service as ps

BED = ('pillow', 'cushion', 'blanket', 'bed', 'sheet')


def test_tender_pool_in_cafe_has_no_bedding():
    out = ps.drop_bedding_poses(ps.TENDER_POSE_POOL, 'a cozy cafe by the window')
    assert out and not any(w in x.lower() for x in out for w in BED)


def test_spicy_pool_on_street_has_no_bedding():
    out = ps.drop_bedding_poses(ps.SPICY_POSE_POOL, 'a busy city street')
    assert out and not any(w in x.lower() for x in out for w in BED)


def test_bedroom_keeps_pillow_poses():
    out = ps.drop_bedding_poses(ps.TENDER_POSE_POOL, 'her bedroom', 'home')
    assert any('pillow' in x for x in out)


def test_all_bedding_pool_falls_back_to_neutral():
    out = ps.drop_bedding_poses(('hugging a pillow on a bed',), 'cafe')
    assert out and not any(w in x.lower() for x in out for w in BED)


def test_public_place_detection():
    assert ps._public_place('a cafe with a bar counter')
    assert not ps._public_place('her bedroom')
    assert 'no pillow' in ps.NO_BEDDING_CLAUSE

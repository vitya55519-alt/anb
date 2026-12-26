"""V3.116.87 (owner: a photo with a chair threaded through her on a crosswalk): a street holds no furniture —
«shop windows» in the street scene made it count as a room, so chair poses walked onto the pavement."""
import random
import re

from services import photo_builder, place_fit, rear_poses
from services import photo_service as ps

STREET = ps.SCENES['street']
FURNITURE = re.compile(r'\b(?:chair|stool|sofa|couch|table|desk|counter|countertop|bed|floor|seat|seated|sill|'
                       r'windowsill)\b|on a surface|sitting with legs crossed', re.I)
BANKS = ('POSE_POOL', 'SPICY_POSE_POOL', 'PRIVATE_POSE_POOL', 'PASSION_PUBLIC_POSE_POOL', 'TENDER_POSE_POOL')


def test_street_is_not_a_room():
    assert place_fit.kind(STREET) == 'street'
    assert not {'chair', 'table', 'floor', 'bench', 'sill'} & place_fit.offers(STREET)


def test_no_pose_bank_puts_furniture_on_the_street():
    for name in BANKS:
        kept = ps.drop_bedding_poses(getattr(ps, name), '', 'street')
        assert len(kept) >= 5, name
        assert not [p for p in kept if FURNITURE.search(p)], name


def test_rear_and_close_shots_on_the_street_need_no_furniture():
    pool = rear_poses.rear_pool('SCENE: ' + STREET)
    assert not {'lean', 'knee'} & {tag for tag, _ in pool}
    assert not {'lean', 'knee'} & {p[0] for p in rear_poses.close_pool(False, STREET)}
    for seed in range(20):
        assert 'chair' not in rear_poses.pick(pool, rng=random.Random(seed))[1]


def test_his_sit_on_the_street_is_a_bench():
    assert 'street bench' in photo_builder.seat_pose(STREET)


def test_rooms_and_street_cafes_keep_their_chairs():
    for place in (ps.SCENES['cafe'], 'a cafe on a busy street', 'her living room, city street outside the window'):
        assert place_fit.kind(place) == '', place
        assert 'chair' in place_fit.offers(place), place
    assert 'sill' in place_fit.offers(ps.SCENES['home'])

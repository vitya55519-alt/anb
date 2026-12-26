"""V3.116.88 (owner: «на людях одета»): with people around she is dressed at every closeness level — the level shows in
the look, the pose and the fit. «Раздеть» under such a frame takes her behind a closed door first."""
import random
import re

import pytest

from services import photo_service as ps
from services import spicy_confidence, undress_stages
from services.db import SessionLocal, init_db
from models.app_models import Message

LINGERIE = re.compile(r'\b(lingerie|bra|bras|bralette|panties|underwear|thong|garter|naked|topless|sheer|robe|boudoir'
                      r'|towel)\b', re.I)
TID = 3116880


@pytest.fixture(scope='module', autouse=True)
def _db():
    init_db()


def _frame(scene, level, monkeypatch, **kw):
    monkeypatch.setattr(spicy_confidence, 'current_level', lambda *a, **k: level)
    req = ps._resolve_request(TID, ps.PhotoRequest(scene=scene, **kw), character_id='milana_01')
    return req, ps._build_prompt(req, 0, seedream=True, relationship_level=8, character_id='milana_01')


def test_where_people_are():
    for scene in ('park', 'cafe', 'street', 'shop', 'gym', 'restaurant', 'beach', 'office', 'subway'):
        assert ps.public_place_frame(scene, ''), scene
        assert ps.public_place_frame(scene, ps.SCENES.get(scene, '')), scene
    assert ps.public_place_frame('selfie', 'в кафе с подругами')
    for scene, place in (('home', ''), ('selfie', ''), ('nude', 'в кафе'), ('cafe', 'у меня на кухне'),
                         ('street', 'в машине'), ('selfie', 'в спальне')):
        assert not ps.public_place_frame(scene, place), (scene, place)
    # inside a world only a clearly public place of that world counts
    assert not ps.public_place_frame('cafe', '', world_place='')
    assert ps.public_place_frame('selfie', '', world_place='a crowded city square')
    assert not ps.public_place_frame('selfie', '', world_place='her private chamber bedroom')


@pytest.mark.parametrize('level', [1, 3, 4, 7, 10])
def test_every_level_is_dressed_in_public(level, monkeypatch):
    for seed, scene in enumerate(('park', 'cafe', 'street', 'shop', 'gym', 'restaurant', 'bar', 'beach', 'office')):
        random.seed(seed)
        req, prompt = _frame(scene, level, monkeypatch)
        assert req.public_place, scene
        assert ps.PUBLIC_PLACE_RULE in prompt, scene
        assert ps.ADULT_SAFETY not in prompt, scene
        assert 'PRIVATE PLACE OVERRIDE' not in prompt, scene         # she stays where she is
        assert 'secluded' not in prompt.lower(), scene
        positive = prompt.split('\nAvoid')[0]
        wardrobe = next(line for line in positive.split('\n') if line.startswith('WARDROBE:'))
        assert not LINGERIE.search(wardrobe), (scene, wardrobe)


def test_no_public_look_reads_as_underwear():
    for pools in (ps.PUBLIC_DRESSED_POOLS, ps.DUO_PLACE_POOLS_MODEST):
        for look in (g for pool in pools.values() for g in pool):
            assert not ps.INTIMATE_LOOK.search(look), look
    for pose in ps.PUBLIC_SEXY_POSES:
        assert not ps.INTIMATE_LOOK.search(pose), pose


def test_asking_to_show_herself_in_a_cafe_still_keeps_her_dressed(monkeypatch):
    req, prompt = _frame('cafe', 10, monkeypatch, story_detail='покажи себя в кафе, при людях')
    assert req.public_place and ps.PUBLIC_PLACE_RULE in prompt


def test_at_home_the_level_works_as_before(monkeypatch):
    req, prompt = _frame('home', 10, monkeypatch)
    assert not req.public_place
    assert ps.PUBLIC_PLACE_RULE not in prompt


def test_undress_on_a_public_frame_goes_behind_a_closed_door():
    for prompt in (undress_stages.stage_prompt(1, variant='lingerie', outfit='a red mini dress'),
                   undress_stages.zone_prompt('chest', 1), undress_stages.zone_prompt('butt', 2)):
        moved = undress_stages.move_indoors(prompt)
        assert moved.startswith('EDIT THE REFERENCE PHOTO')
        assert 'private bedroom' in moved and 'closed door' in moved
        assert 'different location' not in moved and 'same location and background' not in moved
        assert 'the same woman in the same place' not in moved
    assert undress_stages.parse_ctx(undress_stages.dump_ctx(public=True))['public'] is True
    assert 'public' not in undress_stages.parse_ctx(undress_stages.dump_ctx('a cafe'))


def test_the_chat_frame_remembers_it_was_taken_in_public():
    from services.memory_service import save_message

    def ctx_of(flag, **kw):
        token = undress_stages.FRAME_PUBLIC.set(flag)
        try:
            mid = save_message(TID, 'milana_01', 'assistant', 'фото', media_kind='photo', media_url='x.jpg', **kw)
        finally:
            undress_stages.FRAME_PUBLIC.reset(token)
        with SessionLocal() as s:
            return undress_stages.parse_ctx(s.get(Message, mid).undress_ctx)

    assert ctx_of(True).get('public') is True
    assert not ctx_of(False).get('public')
    assert ctx_of(True, undress_ctx=undress_stages.dump_ctx('her bedroom')).get('public') is None

"""V3.116.21: «милфа старовата вышла… одежда молодёжная на милфу» — Жанна gets the owner's mirror-selfie face,
35, a grown-up glamour wardrobe and her own hair list only."""
import json
import random

from PIL import Image

from services import photo_service as ps
from services.character_preferences import get_character_preferences

CID = 'zhanna_01'
YOUTH = ('denim', 'jeans', 'crop top', 'cropped', 't-shirt', 'hoodie', 'sneaker', 'shorts and', 'ponytail',
         'backpack', 'fishnet', 'striped tights', 'space bun', 'plaits', 'pigtail')


def _style():
    return json.load(open(f'data/characters/{CID}.json', encoding='utf-8'))['visual_identity']['photo_style']


def test_refs_are_the_owner_pick_and_real_pngs():
    face = Image.open('data/references/zhanna/00_zhanna_canonical_face.png')
    look = Image.open('data/references/zhanna/01_zhanna_canonical_look.png')
    assert face.format == 'PNG' and look.format == 'PNG'
    assert face.size == (1024, 1280) and look.size == (1024, 1536)


def test_age_and_identity_are_younger():
    d = json.load(open(f'data/characters/{CID}.json', encoding='utf-8'))
    assert d['age'] == 35
    vis = d['visual_identity']
    blob = ' '.join([vis['description'], vis['identity_lock']] + vis['preserve_identity']).lower()
    assert 'smile lines of' not in blob and '40' not in blob
    assert 'no wrinkles' in vis['identity_lock'].lower()
    assert vis['identity_version'] != 'zhanna_v1_2026_10_23'
    from services import character_card_service as ccs
    card = ccs.DEFAULT_CARDS[CID]
    assert card['age'] == 35 and '35 лет' in card['short_bio'] and '40' not in card['short_bio']


def test_wardrobe_is_grown_up_and_exclusive():
    style = _style()
    assert style.get('wardrobe_exclusive') is True
    for group in ('day_casual', 'warm_outdoor', 'home', 'fashion', 'evening', 'gym'):
        assert style['wardrobe'].get(group), group
    for scene in ('selfie', 'cafe', 'home', 'restaurant', 'beach', 'gym'):
        pool = ps._wardrobe_pool(scene, 1, 'winter', character_id=CID)
        assert pool, scene
        for outfit in pool:
            low = outfit.lower()
            assert not any(w in low for w in YOUTH if w not in ('sneaker',) or scene != 'gym'), (scene, outfit)


def test_hair_stays_on_her_own_list():
    style = _style()
    assert style.get('hairstyles_exclusive') is True
    own = {h.casefold() for h in style['hairstyles']}
    random.seed(7)
    for _ in range(30):
        chosen = ps._ordinary_hairstyle(CID, style).split(';')[0].strip().casefold()
        assert chosen in own, chosen
    assert all('ponytail' not in h and 'braid' not in h for h in own)


def test_other_heroines_keep_the_shared_hair_pool():
    erika = json.load(open('data/characters/erika_01.json', encoding='utf-8'))['visual_identity']['photo_style']
    assert not erika.get('hairstyles_exclusive')
    picks = {ps._ordinary_hairstyle('erika_01', erika).split(';')[0] for _ in range(80)}
    assert any(p not in erika['hairstyles'] for p in picks)      # shared pool still joins


def test_no_fishnets_or_sneakers_by_default():
    prefs = get_character_preferences(CID)
    assert prefs['preferred_stockings'] == 'sheer black stockings'
    assert 'stiletto' in prefs['preferred_shoes']
    assert 'fishnet' not in json.dumps(prefs).lower()


def test_old_40_row_in_the_db_is_synced_to_35():
    from models.app_models import CharacterCard
    from services import character_card_service as ccs
    from services.db import SessionLocal
    with SessionLocal() as s:
        row = s.get(CharacterCard, CID)
        if row is None:
            ccs.ensure_default_cards()
            row = s.get(CharacterCard, CID)
        row.age = 40
        row.short_bio = 'Жанна Орлова, 40 лет. Разведённая хозяйка салона красоты.'
        s.commit()
    ccs.ensure_default_cards()
    with SessionLocal() as s:
        row = s.get(CharacterCard, CID)
        assert row.age == 35 and row.short_bio.startswith('Жанна Орлова, 35 лет.')
        row.short_bio = 'Своя подпись админа'        # an admin edit is never overwritten
        row.age = 40
        s.commit()
    ccs.ensure_default_cards()
    with SessionLocal() as s:
        row = s.get(CharacterCard, CID)
        assert row.short_bio == 'Своя подпись админа' and row.age == 40

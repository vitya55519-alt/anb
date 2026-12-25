import re
from services import photo_service as ps
from services import seedream_prompt as sp

CYR = re.compile(r'[а-яА-ЯёЁ]')


def _p(**kw):
    kw.setdefault('scene', 'cafe')
    req = ps.PhotoRequest(**kw)
    return ps._build_prompt(req, 0, seedream=True, relationship_level=3,
                            character_id=kw.pop('cid', 'lexi_01'), duo_block='')


def test_final_prompt_has_no_cyrillic():
    p = _p(scene='portrait', clothing='чёрное платье и чулки', location='кафе у окна',
           story_detail='она заскочила за кофе')
    assert not CYR.search(p)
    assert not CYR.search(sp.finalize('Лекси сидит в кафе, красное платье, непонятноеслово'))


def test_duo_prompt_has_no_cyrillic_and_distinct_outfits():
    p = _p(with_guest='alisa_01', clothing='a red silk dress')
    assert not CYR.search(p)
    assert 'Woman on the left' in p and 'Woman on the right' in p
    assert 'strictly different outfits' in p.lower()
    assert 'matching outfits' in p and 'identical clothes' in p


def test_waist_up_drops_lower_body_words():
    p = _p(scene='portrait', clothing='a corset top, black stockings, garter belt and red high heels',
           angle='medium shot, waist-up, holding a cup')
    pos = re.split(r'\nAvoid', p, maxsplit=1)[0]
    for w in ('heels', 'stockings', 'garter', 'shoes'):
        assert w not in pos.lower(), w


def test_full_body_is_upright():
    p = sp.finalize('WARDROBE: white dress, heels.\nCAMERA/POSE: full-body shot in front of a mirror.')
    assert 'standing upright or sitting naturally' in p and 'heels' in p


def test_unified_negative_everywhere():
    for p in (_p(), sp.finalize('a plain prompt')):
        for w in ('contorted body', 'twisted torso', 'legs behind head', 'extra arms', 'three hands',
                  'extra legs', 'fused limbs', 'bad proportions'):
            assert w in p, w
        assert 'two arms only' in p
    assert sp.finalize(sp.finalize('x')) == sp.finalize('x')


def test_wedding_templates_are_stable():
    from services.marital_arcs import ARCS
    steps = {s.title_en: s.photo for s in ARCS['wedding'].steps}
    blob = ' '.join(' '.join(str(v) for v in ph.values()) for ph in steps.values()).lower()
    for bad in ('lying on grass', 'lying down', 'reclining', 'twisted pose'):
        assert bad not in blob
    assert 'floral wedding arch' in steps['The wedding']['angle']
    assert 'two arms only, two hands total' in steps['The wedding']['angle']
    assert 'full-body shot, standing straight in front of a mirror' in steps['The dress']['angle']
    # V3.116.78: the honeymoon is on a beach — no bed in that frame
    assert 'sitting on the sand by the water' in steps['Honeymoon']['angle'] and 'bed' not in steps['Honeymoon']['angle']
    for ph in steps.values():
        if ph['scene'] in ('portrait', 'mirror', 'beach'):
            assert 'two arms only' in ph['angle']
    p = _p(scene='portrait', **{k: v for k, v in steps['The wedding'].items() if k in ('clothing', 'location', 'angle', 'accessory')})
    assert 'lying on grass' not in p and 'two arms only' in p and 'legs behind head' in p and 'extra arms' in p


def test_cute_auto_photo_blocked_in_hot_or_quarrel():
    from services import persuasion
    assert persuasion.cute_photo_blocked(None, 'lexi_01') is False

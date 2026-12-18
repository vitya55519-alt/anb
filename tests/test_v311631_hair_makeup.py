"""V3.116.31: «✂️ Стрижки» (каре, боб, пикси…) in the «💇 Причёска» step, the builder head survives the length cap,
makeup changes from photo to photo, the salon shows lashes and makeup."""
import contextvars
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

from services import body_fx as B
from services import photo_builder as pb
from services import photo_service as ps
from services import private_photo_service as pps

ROOT = Path(__file__).resolve().parent.parent


def test_haircuts_in_the_hair_step():
    view = pb.view(None, 'zhanna_01', 3, False) if hasattr(pb, 'view') else None
    titles = {t for _i, t, _p, _e in pb.HAIRCUTS}
    assert {'Каре', 'Каре с чёлкой', 'Удлинённое каре', 'Боб', 'Пикси', 'До плеч', 'Шегги'} <= titles
    assert all(i in pb._HAIR for i, _t, _p, _e in pb.HAIRCUTS) and len(pb.HAIRSTYLES) == 20
    src = (ROOT / 'services' / 'photo_builder.py').read_text(encoding='utf-8')
    assert "'group': 'cut'" in src and "'group': 'style'" in src
    html = (ROOT / 'webapp' / 'index.html').read_text(encoding='utf-8')
    assert '✂️ Стрижки' in html and "x.group || 'style'" in html
    del view


def test_hair_clause_lines():
    bob = pb.hair_clause(pb._HAIR['bob'])
    assert bob.startswith('\nHAIRCUT: ') and 'ends at her chin' in bob and 'no long hair' in bob
    assert 'overrides the hair length' in bob and 'hair colour' in bob
    assert 'nothing below the collarbones' in pb.hair_clause(pb._HAIR['cascade'])
    bangs = pb.hair_clause(pb._HAIR['curtain_bangs'])
    assert bangs.startswith('\nHAIRCUT: ') and 'same hair length' in bangs and not pb.is_short_cut(pb._HAIR['curtain_bangs'])
    assert pb.is_short_cut(pb._HAIR['pixie']) and not pb.is_short_cut(pb._HAIR['braid']) and not pb.is_short_cut('')
    assert pb.hair_clause(pb._HAIR['braid']).startswith('\nHAIR STYLING: ')
    assert pb.hair_clause('') == ''


def test_scrub_long_hair():
    s = pb.scrub_long_hair('very long sleek straight chestnut-brown hair with a center part; long legs')
    assert s == 'sleek straight chestnut-brown hair with a center part; long legs'
    assert pb.scrub_long_hair('long platinum blonde hair falling to her waist, blue eyes') == 'platinum blonde hair, blue eyes'
    assert pb.scrub_long_hair('waist-length dark hair') == 'dark hair'


def test_builder_head_and_hair_survive_the_length_cap():
    head = ('PHOTO BUILDER (overrides every other place, clothing and pose line): LOCATION: a cosy bedroom. '
            'OUTFIT: she wears exactly a red knit sweater and jeans. POSE: standing full-length in front of a mirror.')
    hair = pb.hair_clause(pb._HAIR['bob']).strip()
    filler = '\n'.join(f'FILLER {i}: ' + 'A long sentence about nothing at all. ' * 12 for i in range(14))
    fit = pps._fit_spicy_prompt(head + '\n' + hair + '\n' + filler + '\nMAKEUP: red lips.')
    assert len(fit) <= pps.SPICYAPI_PROMPT_MAX
    assert 'OUTFIT: she wears exactly a red knit sweater and jeans.' in fit and 'POSE: standing' in fit
    assert hair in fit
    assert 'MAKEUP:' not in pps._SPICY_DROP_ORDER


def test_finalize_scrubs_long_hair_for_a_short_cut():
    from services import seedream_prompt as sp
    spec = {'scene': 'outfit', 'location': 'a cosy bedroom', 'outfit': 'a red knit sweater', 'pose': 'standing',
            'pose_fixed': True, 'hair': pb._HAIR['bob']}
    body = ('PHOTO IDENTITY: Preserve these exact traits: very long sleek straight chestnut-brown hair; blue eyes.\n'
            'HAIRSTYLE: long straight hair worn loose; preserve the canonical hair length.\nWARDROBE: a dress.')

    def run():
        pb.BUILDER_CTX.set(spec)
        return sp.finalize(body)

    out = contextvars.copy_context().run(run)
    assert 'sleek straight chestnut-brown hair' in out and 'very long sleek' not in out
    assert 'HAIRSTYLE:' not in out and 'HAIRCUT: ' in out and 'no long hair' in out   # the head is not scrubbed
    assert 'hair below the shoulders' in out.split('Avoid')[-1]


def test_makeup_changes_and_suits_the_place():
    prefs = {'preferred_makeup': 'natural makeup, lip gloss'}
    picks = {ps._pick_makeup('milana_01', prefs, 'restaurant') for _ in range(30)}
    assert len(picks) >= 3                                   # no longer the same favourite on every photo
    gym = {ps._pick_makeup('alisa_01', prefs, 'gym') for _ in range(20)}
    assert gym <= set(ps.MAKEUP_LIGHT + ps.MAKEUP_LIGHT_GLAM)
    zh = {ps._pick_makeup('zhanna_01', {'preferred_makeup': 'no makeup, natural'}, 'home') for _ in range(40)}
    assert not any(ps._MAKEUP_BARE.search(m) for m in zh)    # a glam heroine never goes bare-faced
    assert ps.strip_makeup_traits('almond-shaped light blue-grey eyes with a sultry gaze, warm brown smoky eyeshadow '
                                  'and winged liner; thick brows') == 'almond-shaped light blue-grey eyes with a sultry gaze; thick brows'
    assert ps.strip_makeup_traits('blue eyes, full lips, flawless glam makeup') == 'blue eyes, full lips'
    assert ps.strip_makeup_traits('oval face; green eyes') == 'oval face; green eyes'
    src = (ROOT / 'services' / 'photo_service.py').read_text(encoding='utf-8')
    assert 'strip_makeup_traits(preserve_text)' in src and "it replaces the makeup seen in her reference" in src


def test_salon_lashes_and_makeup_are_visible():
    it = B.item('salon')
    assert 'ресницы' in it['name'] and 'макияж' in it['name']
    assert 'eyelash extensions' in it['extra_en'] and 'lash extensions' in it['makeup_en']
    now = datetime.now(timezone.utc)
    eff = SimpleNamespace(item_id='salon', kind='salon', world_id='', started_at=now, expires_at=None, created_at=now)
    assert B.makeup_of([eff], '') == it['makeup_en'] and B.makeup_of([eff], 'zombie') == ''
    fx = {'steps': {'lips': 1}, 'extra': [it['extra_en']], 'worn_parts': set(), 'makeup': it['makeup_en']}
    t, _neg = B.apply_prompt('PHOTO IDENTITY: x.\nBODY IDENTITY: y.\nMAKEUP: natural makeup, lip gloss.\nAvoid: z.', fx)
    assert 'MAKEUP: natural makeup' not in t and 'MAKEUP: fresh salon glam makeup' in t
    assert 'eyelash extensions' in t.split('BODY CHANGE (')[1]

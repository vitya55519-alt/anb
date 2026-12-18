"""V3.116.32: on a long photo prompt the length cap no longer cuts PHOTO IDENTITY down to its first sentence —
her face / eyes / hair trait list, BODY IDENTITY and the no-minors sentence always survive; low-value whole lines
(duplicate anatomy, the contradictory base-tier look, no bedding, story detail) step out first."""
import contextvars

import services.private_photo_service as pps
from services import photo_service as ps
from services.photo_service import PhotoRequest

TRAITS = 'Preserve these exact traits from the canonical references: oval face, green almond eyes, long honey-blonde waves.'


def _long_prompt():
    filler = ' '.join(f'Extra identity detail number {i} keeps going for a while.' for i in range(40))
    return '\n'.join([
        'PHOTO IDENTITY: Create the SAME fictional adult female character, Milana, age 26. ' + TRAITS + ' ' + filler
        + ' BODY IDENTITY: Milana has a slim waist and a full bust. Do not substitute another person.',
        'HARD SUBJECT LOCK: the only person in the photo is the same adult woman. Never depict minors or a teen look. '
        + ' '.join(f'Lock clause {i} stays strict.' for i in range(10)),
        'ANATOMY: two arms only. ' + 'Hands do what the pose says. ' * 10,
        'BASE TIER 3-5 LOOK: a date outfit: cocktail or evening dress, fully clothed.',
        'NO BEDDING: no pillow and no blanket anywhere in the picture.',
        'SCENE: a gym mirror photo during a workout break.',
        'WARDROBE: fitted sports top and leggings.',
        'EXPRESSION: she has a flirty wink. ' + 'Her eyes stay bright. ' * 8,
        'Avoid identity drift, generic doll-like face. ' + ' '.join(f'Avoid artefact {i}.' for i in range(120)),
    ])


def test_traits_body_and_minors_survive_the_cap():
    raw = _long_prompt()
    assert len(raw) > pps.SPICYAPI_PROMPT_MAX
    fitted = pps._fit_spicy_prompt(raw)
    assert len(fitted) <= pps.SPICYAPI_PROMPT_MAX
    ident = next(l for l in fitted.split('\n') if l.startswith('PHOTO IDENTITY:'))
    assert TRAITS in ident
    assert 'BODY IDENTITY: Milana has a slim waist and a full bust.' in ident
    assert 'Never depict minors' in fitted
    assert 'SCENE:' in fitted and 'WARDROBE:' in fitted


def test_low_value_lines_drop_before_identity_is_trimmed():
    raw = _long_prompt()
    ident_raw = next(l for l in raw.split('\n') if l.startswith('PHOTO IDENTITY:'))
    limit = len(ident_raw)                # her identity line has to give something up
    fitted = pps._fit_spicy_prompt(raw, limit=limit)
    assert len(fitted) <= limit
    for gone in ('ANATOMY:', 'BASE TIER', 'NO BEDDING:'):
        assert gone not in fitted
    ident = next(l for l in fitted.split('\n') if l.startswith('PHOTO IDENTITY:'))
    assert TRAITS in ident and 'Extra identity detail number 39' not in ident


def test_trim_last_skips_protected_sentences():
    line = 'PHOTO IDENTITY: Create her. ' + TRAITS + ' Extra one. BODY IDENTITY: slim.'
    once = pps._trim_last(line)
    assert once == 'PHOTO IDENTITY: Create her. ' + TRAITS + ' BODY IDENTITY: slim.'
    assert pps._trim_last(once) is None
    assert pps._trim_last('SCENE: one sentence only.') is None


def test_real_long_photo_prompt_keeps_her_traits():
    def run():
        req = PhotoRequest(scene='gym')
        raw = ps._build_prompt(req, 0, seedream=True, relationship_level=5, character_id='milana_01')
        raw = raw[0] if isinstance(raw, tuple) else raw
        raw += '\n' + 'Avoid identity drift. ' + ' '.join(f'Avoid artefact {i}.' for i in range(300))
        fitted = pps._fit_spicy_prompt(raw)
        assert len(fitted) <= pps.SPICYAPI_PROMPT_MAX
        ident = next(l for l in fitted.split('\n') if l.startswith('PHOTO IDENTITY:'))
        assert 'Preserve these exact traits' in ident
        assert 'Never depict minors' in fitted
    contextvars.copy_context().run(run)

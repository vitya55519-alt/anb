"""V3.97.0: a joint photo keeps whose face is in images 3–4 after the SpicyAPI length cap."""
from pathlib import Path

from services import photo_service as ps
from services.private_photo_service import _fit_spicy_prompt
from services.seedream_prompt import finalize


def test_guest_refs_survive_the_length_cap():
    req = ps.PhotoRequest(scene='selfie', with_guest='karina_01')
    gb = ps._guest_photo_block('angelina_01', 'karina_01', ps.SCENES['selfie'])
    p = ps._build_prompt(req, 0, seedream=True, relationship_level=5, character_id='angelina_01', duo_block=gb)
    f = _fit_spicy_prompt(ps.no_phone_frame(finalize(p)))
    assert len(p) > len(f)
    assert 'TWO WOMEN REFS: reference image 1 is the face of Angelina' in f
    assert 'reference image 2 is the face of Karina' in f and 'Karina wears:' in f
    assert 'FACE references only' in f   # V3.116.30: their look photos never dress the frame
    assert 'black wavy' in f            # her own look rides with the refs line
    assert 'the only person in the photo' not in f


def test_single_photo_untouched_and_fallback_gets_guest_face():
    p = ps._build_prompt(ps.PhotoRequest(scene='selfie'), 0, seedream=True, relationship_level=5, character_id='angelina_01')
    assert 'TWO WOMEN REFS' not in p and 'the only person in the photo' in p
    src = Path('services/photo_service.py').read_text(encoding='utf-8')
    assert 'guest_ref = tuple(_openai_reference_paths(_gc(request.with_guest)' in src

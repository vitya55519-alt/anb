"""V3.84.7: Грудь / Попа / Раздеть continue THE SAME frame; Грудь is a tight chest close-up; Lexi's bust."""
import re
from pathlib import Path

from services import undress_stages as u

ROOT = Path(__file__).resolve().parent.parent


def test_chest_is_a_tight_cleavage_closeup_not_a_waist_up_portrait():
    p = u.closeup_prompt('chest', location='steps outside', outfit='a black dress on thin straps')
    assert 'tight close-up of her chest and cleavage' in p and 'deep plunging neckline' in p
    assert 'ARMS BACK:' in p and 'not a waist-up portrait' in p      # V3.116.93: no hand in this frame at all
    assert 'topless' not in p.split('Avoid:')[0]                      # the mild mode keeps her clothes
    assert 'a black dress on thin straps' in p and 'same steps outside background' in p


def test_chest_in_explicit_mode_or_nude_frame_is_topless_closeup():
    # V3.102.0: «Грудь» stays in a bra even in «Без цензуры»; only a frame «Раздеть» already undressed stays bare
    p = u.closeup_prompt('chest', explicit=True)
    assert 'no bare breasts' in p and 'lace bra' in p
    p = u.closeup_prompt('chest', nude=True)
    assert 'bare breasts' in p and 'topless' in p
    assert 'already undressed' in u.closeup_prompt('chest', nude=True)


def test_butt_is_from_behind_over_the_shoulder_in_the_same_place():
    p = u.closeup_prompt('butt', location='city street')
    assert 'from behind' in p and 'over her shoulder' in p and 'hips and buttocks' in p
    assert 'same city street background' in p


def test_scene_is_kept_hair_place_light_no_other_portrait():
    for k in ('chest', 'butt'):
        p = u.closeup_prompt(k)
        assert 'same hairstyle exactly' in p and 'braids stay braids' in p
        assert 'no bedroom' in p and 'same moment, not a new shoot' in p
    undress = u.stage_prompt(1, location='steps', outfit='dress')
    assert 'same hair' in undress and 'same location' in undress and 'same clothes' in undress


def test_closeup_uses_only_his_frame_as_reference_and_the_mode_flag():
    src = (ROOT / 'main.py').read_text(encoding='utf-8')
    i = src.index("prompt = undress_stages.closeup_prompt(action")
    body = src[i:i + 900]
    assert 'refs = refs[:1]' in body
    assert 'explicit=_explicit_scene' in body and 'nude=bool(frame_box[0])' in body


def test_lexi_bust_matches_milana_and_beats_the_reference():
    ps = (ROOT / 'services/photo_service.py').read_text(encoding='utf-8')
    m = re.search(r"'lexi_01': '([^']*)'", ps).group(1)
    assert "as big as Milana" in m and 'larger than in the reference photo' in m and 'J cup' in m
    assert "as big as Milana" in (ROOT / 'data/characters/lexi_01.json').read_text(encoding='utf-8')


def test_lexi_reference_is_the_new_big_bust_look():
    from PIL import Image
    look = ROOT / 'data/references/lexi/01_lexi_canonical_look.png'
    assert look.exists() and (ROOT / 'data/references/lexi/00_lexi_canonical_face.png').exists()
    w, h = Image.open(look).size
    assert (w, h) == (1536, 1974)      # the owner's new reference photo (V3.84.8)

"""V3.116.33: «💇 Причёска» на 24 часа кнопкой в «Фото», +25 одежды/белья/магазина с понятными названиями,
+26 локаций для фото, без «селфи-руки» (третья рука, тянущаяся к камере)."""
import contextvars
import re
from collections import Counter
from datetime import timedelta
from pathlib import Path

from services import db
from services import hair_pick as hp
from services import photo_builder as pb
from services import photo_service as ps
from services import private_photo_service as pps

ROOT = Path(__file__).resolve().parents[1]
UID, CID = 77003301, 'milana_01'


def _tables():
    db.Base.metadata.create_all(db.engine)


# ── hair for 24 hours ──────────────────────────────────────────────────────

def test_pick_holds_24_hours_then_her_usual_hair_comes_back():
    _tables()
    assert hp.set_pick(UID, CID, 'bob')['ok']
    cur = hp.get(UID, CID)
    assert cur and cur['id'] == 'bob' and cur['hours_left'] == 24 and cur['prompt'] == pb._HAIR['bob']
    assert hp.id_for(UID, CID) == 'bob' and hp.prompt_for(UID, CID) == pb._HAIR['bob']
    assert hp.get(UID, CID, now=hp._now() + timedelta(hours=23)) is not None
    assert hp.get(UID, CID, now=hp._now() + timedelta(hours=24, minutes=1)) is None
    assert hp.get(UID, 'zhanna_01') is None   # per heroine
    assert hp.set_pick(UID, CID, 'own')['current'] is None
    assert hp.prompt_for(UID, CID) == ''
    assert hp.set_pick(UID, CID, 'no_such_hair') == {'ok': False, 'error': 'unknown_hair'}


def test_view_lists_styles_and_cuts():
    v = hp.view(0, '')
    groups = Counter(o['group'] for o in v['options'])
    assert groups['style'] == len(pb.HAIRSTYLES) - 1 and groups['cut'] == len(pb.HAIRCUTS)
    assert v['hold_hours'] == 24 and v['current'] is None


def test_pick_line_cut_vs_style():
    assert hp.line(pb._HAIR['bob']).startswith('HAIRCUT: ')
    assert hp.line(pb._HAIR['braid']).startswith('HAIRSTYLE: ') and 'He picked this hairstyle' in hp.line(pb._HAIR['braid'])


def test_picked_haircut_reaches_the_photo_prompt():
    _tables()
    from services.chat_service import ensure_user
    ensure_user(UID, 'hair')
    hp.set_pick(UID, CID, 'bob')

    def run():
        r = ps._resolve_request(UID, ps.PhotoRequest(scene='cafe'), character_id=CID)
        p = ps._build_prompt(r, 0, seedream=True, relationship_level=4, character_id=CID)
        return p[0] if isinstance(p, tuple) else p
    try:
        prompt = contextvars.copy_context().run(run)
    finally:
        hp.set_pick(UID, CID, '')
    assert 'HAIRCUT: ' in prompt and 'ends at her chin' in prompt


def test_hair_button_and_api_in_the_mini_app():
    html = (ROOT / 'webapp' / 'index.html').read_text(encoding='utf-8')
    assert 'data-hairbig' in html and '/webapp/api/photo/hair' in html and 'openHairSheet' in html
    main = (ROOT / 'main.py').read_text(encoding='utf-8')
    assert "'/webapp/api/photo/hair'" in main


# ── wardrobe: +25 each, plain names ────────────────────────────────────────

def test_wardrobe_has_45_per_group_with_plain_unique_names():
    from data import wardrobe_catalog as WC
    groups = Counter(i['category'] for i in WC.WARDROBE_CATALOG.values())
    assert groups == {'base': 45, 'lingerie': 45, 'shop': 45, 'world': 120, 'nat': 72}   # V3.116.75
    keys = Counter((i['category'], i['world_id'], i['button_label']) for i in WC.WARDROBE_CATALOG.values())
    assert max(keys.values()) == 1
    labels = {i['id']: i['button_label'] for i in WC.WARDROBE_CATALOG.values()}
    assert labels['lingerie_02'].endswith('Красный пуш-ап и стринги')
    assert labels['med_01'].endswith('Зелёное платье со шнуровкой') and labels['med_01'].startswith('🌿')
    for vague in ('Алый атлас', 'Платье травницы', 'Матовый кетсьют', 'Песок Дюны', 'Лесной нуар'):
        assert not any(l.endswith(vague) for l in labels.values()), vague
    prices = [i['price_peaches'] for i in WC.WARDROBE_CATALOG.values()]
    assert min(prices) >= 150 and max(prices) <= 500


def test_world_wear_story_titles_get_plain_names():
    from services import my_world_wear as w
    names = [r['name'] for r in w.wardrobe_items({'world_id': 'wrong_number'})]
    assert 'Банный халат' in names and not any('«' in n for n in names)
    assert w.wardrobe_items({'world_id': 'wrong_number'}, 'en')[0]['name'] == w.WARDROBE['wrong_number'][0][2]


# ── +26 photo scenes ───────────────────────────────────────────────────────

def test_new_scenes_have_looks_gates_and_stay_dressed_in_public():
    from data import scene_outfits as SO
    from data import scene_outfits_more as M
    from services import wardrobe180 as W
    import main
    assert len(M.ROWS_MORE) == 26 and len(SO.SCENE_PHOTO_OUTFITS) == 46
    assert set(SO.LEVEL_LOOKS) == set(SO.SCENE_PHOTO_OUTFITS)
    for sid, sc in SO.SCENE_PHOTO_OUTFITS.items():
        assert sc['archetype'] in SO.ARCHETYPES
        assert W.BASE_GATE[sid] in main.PHOTO_MENU_ORDER, sid
    for sid, *_rest in M.ROWS_MORE:
        for text in (SO.SCENE_PHOTO_OUTFITS[sid]['outfit_prompt_en'], SO.SCENE_PHOTO_OUTFITS[sid]['outfit_prompt_spicy_en'],
                     SO.LEVEL_LOOKS[sid][0][1], SO.LEVEL_LOOKS[sid][1][1]):
            # an underwear word would send the frame through the private «lingerie» gate and lose the place
            assert W.gate_scene(sid, text, False) == M.GATE_MORE[sid], (sid, text)
    assert M.MODERN_ONLY_MORE <= SO.MODERN_ONLY_SCENES


# ── no selfie arm ──────────────────────────────────────────────────────────

_SELFIE_CUES = re.compile(r"selfie|smartphone|photo of herself|high[- ]angle|from above|arm[’']s length|outstretched",
                          re.IGNORECASE)


def test_built_prompts_carry_no_selfie_framing():
    for scene in ('selfie', 'lingerie', 'home', 'cafe', 'street', 'beach'):
        prompt = ps._build_prompt(ps.PhotoRequest(scene=scene), 0, seedream=True, relationship_level=6,
                                  character_id='anna_01')
        assert not _SELFIE_CUES.findall(prompt), (scene, _SELFIE_CUES.findall(prompt))
    assert 'two metres' in ps.NO_PHONE_LOCK and 'third-person' in ps.NO_PHONE_LOCK and 'tripod' not in ps.NO_PHONE_LOCK
    assert 'photo of herself' not in ps.AMATEUR_HOT_FRAME_LOCK + ps.STARTER_AMATEUR_LOCK


def test_rewriter_turns_selfie_words_into_a_tripod_shot():
    out = ps.no_phone_frame('a believable personal smartphone selfie; a spontaneous smartphone photo she takes at home; '
                            'slightly high angle from the thighs up; ordinary phone-camera detail')
    body = out.replace(ps.NO_PHONE_LOCK, '')
    assert not _SELFIE_CUES.findall(body), body


def test_private_pools_and_builder_pose_are_not_selfies():
    for line in pps.PRIVATE_CAMERA_POOL + pps.PRIVATE_POSE_POOL:
        assert not _SELFIE_CUES.search(line), line
    pose = {i: (t, p) for i, t, p in pb.POSES}['selfie']
    assert 'селфи' not in pose[0].lower() and 'selfie' not in pose[1]
    assert "'CAMERA: candid'" not in str(pps._SPICY_DROP_ORDER) and 'CAMERA: candid' in pps._SPICY_DROP_LAST

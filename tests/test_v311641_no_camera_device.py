"""V3.116.41 (owner: «убери из промта фотоаппарат»): no frame names a device any more — no tripod, no camera propped
on a shelf, no countdown timer, no photographer's camera. Only the viewpoint stays (how far, how high, third person);
«facing the camera» / «looking at the camera» is where she looks and stays."""
import re
from pathlib import Path

from services import body_fx
from services import gift_pool_service as gift
from services import photo_service as ps
from services import private_photo_service as pps
from services import scene_variety as sv
from services import strip_game as sg
from services import undress_stages as us
from services.seedream_prompt import camera_free

ROOT = Path(__file__).resolve().parent.parent
DEVICE = re.compile(r'(?i)tripod|camera (?:propped|stood|stands|sits|on a)|propped camera|countdown timer|self-timer|'
                    r'photographer[’\']s camera|штатив')


def test_locks_name_the_viewpoint_not_a_device():
    for lock in (ps.NO_PHONE_LOCK, body_fx.REAR_NO_PHONE, ps.AMATEUR_HOT_FRAME_LOCK, ps.STARTER_AMATEUR_LOCK,
                 ps.QUALITY_BLOCK, pps.LIVE_IDENTITY_LOCK, sv.CAMERA_NEGATIVE, us.POSE_CAMERA, sg.CAMERA, sg.REAR_CAMERA):
        assert not DEVICE.search(lock), lock[:120]
    assert ps.NO_PHONE_LOCK.startswith('VIEWPOINT: a third-person photo of her')
    assert 'two metres' in ps.NO_PHONE_LOCK and 'Both her hands are empty' in ps.NO_PHONE_LOCK
    assert body_fx.REAR_NO_PHONE.startswith('VIEWPOINT:') and 'behind her' in body_fx.REAR_NO_PHONE
    assert 'VIEWPOINT:' in pps._SPICY_TIERS[-1] and 'NO HANDHELD CAMERA:' not in str(pps._SPICY_TIERS)


def test_no_source_bank_writes_a_device():
    for rel in ('services/photo_service.py', 'services/private_photo_service.py', 'services/gift_pool_service.py',
                'services/live_situation_service.py', 'services/undress_stages.py', 'services/scene_variety.py',
                'services/photo_builder.py', 'services/strip_game.py', 'services/body_fx.py', 'main.py'):
        text = (ROOT / rel).read_text()
        hits = [l for l in text.split('\n') if DEVICE.search(l) and 'V3.116.41' not in l and 'self-timer, full body' not in l]
        assert not hits, (rel, hits[:3])
    for shot in gift.GIFT_SHOTS:
        assert not DEVICE.search(' '.join(shot))


def test_camera_free_rewrites_whatever_still_arrives():
    cases = {
        'photo from a camera propped on the nightstand, she lies on the pillow':
            'photo seen from a short distance, she lies on the pillow',
        'candid photo of her, the camera propped on a shelf, fixed on a small tripod or set by a countdown timer, in bed':
            'candid photo of her, seen from a short distance, in bed',
        'mirror photo, the camera stood on the sink below the mirror edge and not visible in the reflection, one hand':
            'mirror photo, seen from a short distance, one hand',
        'eye-level framing, camera on a tripod about two metres away, face turned to the camera':
            'eye-level framing, viewpoint about two metres away, face turned to the camera',
        'close-up from a tripod at eye level': 'close-up at eye level',
        'ночь, её спальня, камера на штативе': 'ночь, её спальня',
        'день, её комната со штативом и кольцевой лампой': 'день, её комната с кольцевой лампой',
    }
    for raw, want in cases.items():
        assert camera_free(raw) == want, (raw, camera_free(raw))
    keep = 'lying on her side propped on one elbow, looking into the camera, facing the camera'
    assert camera_free(keep) == keep
    assert camera_free('') == ''


def test_every_spicy_render_goes_through_the_scrub():
    src = (ROOT / 'services/private_photo_service.py').read_text()
    assert '"prompt": _fit_spicy_prompt(_camera_free(no_phone_frame(prompt))),' in src
    assert 'from services.seedream_prompt import camera_free as _camera_free' in src


def test_built_frames_carry_no_device():
    for scene in ('selfie', 'lingerie', 'home', 'park', 'gym', 'mirror'):
        prompt = ps._build_prompt(ps.PhotoRequest(scene=scene), 0, seedream=True, relationship_level=6,
                                  character_id='anna_01')
        assert not DEVICE.search(camera_free(prompt)), scene
    assert not DEVICE.search(us.lingerie_prompt(location='kitchen'))
    assert not DEVICE.search(us.closeup_prompt('chest', location='kitchen'))

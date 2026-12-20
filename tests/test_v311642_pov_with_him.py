"""V3.116.42 (owner, with a screenshot: «вот так я хотел фантазию от первого лица»): in «Без цензуры 18+» the POV frame
shows the act itself through HIS eyes — his chest, belly, thighs and hands at the edges, his face never. Rollout:
admins first (POV_WITH_HIM=admin), then everyone (all)."""
import contextvars
import random
from pathlib import Path

from services import fantasy_prompt as fp
from services import my_world as mw
from services import pov_photo as pp
from services import scene_photo as sp
from services.seedream_prompt import finalize

MAIN = Path('main.py').read_text(encoding='utf-8')


def test_acts_from_the_chat():
    for t, k in (('*беру его в рот и смотрю на тебя*', 'oral'), ('делаю тебе минет', 'oral'),
                 ('*скачу на тебе*', 'ride'), ('*сажусь на твой член*', 'ride'),
                 ('встаю раком', 'behind'), ('возьми меня сзади', 'behind'),
                 ('*раздвигаю ноги* войди в меня', 'missionary'), ('трахни меня', 'missionary'),
                 ('просто болтаем о погоде', ''), ('обнимаю тебя', '')):
        assert sp.extract_act(t) == k, t
    assert sp.extract_pose('делаю тебе минет') == 'kneel'          # the solo pose key stays as it was
    for k, poses in sp.ACT_POSES.items():
        assert len(poses) >= 3, k
        for p in poses:
            assert p.startswith('first-person POV of a man') and 'viewer' in p, p
            assert 'his face' not in p and 'camera' not in p, p   # face rule lives in HIS_BODY; no device word


def test_act_only_in_uncensored_and_when_allowed():
    s = sp.build_dynamic_scene_image_prompt(['*беру его в рот*'], uncensored=True, with_him=True)
    assert s['act_key'] == 'oral' and s['act'] in sp.ACT_POSES['oral'] and s['pose'] == sp.POSE_KNEEL
    assert not sp.build_dynamic_scene_image_prompt(['*беру его в рот*'], uncensored=True)['act']
    assert not sp.build_dynamic_scene_image_prompt(['*беру его в рот*'], with_him=True)['act']
    late = sp.build_dynamic_scene_image_prompt(['*скачу на тебе*', 'ммм', '*теперь раком*'], uncensored=True,
                                               with_him=True)
    assert late['act_key'] == 'behind'                               # her latest action wins


def test_rollout_switch(monkeypatch):
    monkeypatch.delenv(sp.WITH_HIM_ENV, raising=False)
    assert sp.with_him_allowed(1, True) and not sp.with_him_allowed(1, False)       # default: admins first
    monkeypatch.setenv(sp.WITH_HIM_ENV, 'all')
    assert sp.with_him_allowed(1, False)
    monkeypatch.setenv(sp.WITH_HIM_ENV, 'off')
    assert not sp.with_him_allowed(1, True)
    assert "'him': _scp0.with_him_allowed(telegram_id, telegram_id in ADMIN_TELEGRAM_IDS)" in MAIN
    assert "with_him=bool(pov_ctx.get('him'))" in MAIN and '[POV_ACT]' in MAIN


def _act_ctx(msg='*беру его в рот*', nude=True):
    return {'nude': nude, 'mood': 'aroused',
            'scene': sp.build_dynamic_scene_image_prompt([msg], uncensored=True, with_him=True)}


def test_act_prompt_has_him_without_his_face():
    base = ('CAMERA/POSE: selfie at arm length\nIDENTITY: Milana.\nPLACE LOCK: her bedroom. She is completely alone: '
            'nobody else anywhere in the frame.\nANATOMY: two arms only, two hands total, natural anatomy.\nMAKEUP: soft.')
    p = pp.apply(base, _act_ctx())
    assert p.startswith('POV CAMERA (his eyes') and sp.HIS_BODY in p and pp.HER_ARMS in p
    assert 'NO MAN IN FRAME' not in p and 'solo female' not in p and 'two hands total' not in p
    assert 'completely alone' not in p and 'nobody else anywhere' not in p and 'CAMERA/POSE' not in p
    assert 'IDENTITY: Milana.' in p and 'MAKEUP: soft.' in p and 'completely nude' in p
    assert pp.negative(_act_ctx()) == sp.ACT_NEGATIVE and 'his face' in sp.ACT_NEGATIVE
    assert 'man in frame' not in sp.ACT_NEGATIVE and 'male body' not in sp.ACT_NEGATIVE
    # dressed (not a private 18+ frame) -> the old solo frame, solo negative
    solo = pp.apply(base, _act_ctx(nude=False))
    assert 'NO MAN IN FRAME' in solo and sp.HIS_BODY not in solo and pp.negative(_act_ctx(nude=False)) == pp.POV_NEGATIVE


def test_finalize_act_frame():
    def run():
        pp.POV.set(_act_ctx('*скачу на тебе*'))
        mw.PRIVATE_SCENE.set(True)
        return finalize('CAMERA/POSE: selfie at arm length\nOUTFIT: lace lingerie')
    out = contextvars.copy_context().run(run)
    assert out.startswith('POV CAMERA (his eyes') and 'astride' in out and 'his face, his head' in out
    assert 'man in frame' not in out and 'two hands total' not in out
    assert out.count('ANATOMY:') == 1 and "her two arms and his two hands" in out


def test_variety_across_frames():
    random.seed(7)
    seen = {sp.build_dynamic_scene_image_prompt(['делаю минет'], uncensored=True, with_him=True)['act']
            for _ in range(30)}
    assert len(seen) == 3


def test_fantasy_converter_is_pov():
    assert 'first-person POV through HIS eyes' in fp.SYSTEM and 'never his face' in fp.SYSTEM
    shots = {raw: p for raw, _w, p, _n, _e in fp.SHOTS}
    for raw in ('делает минет мужчине', 'скачет на нём сверху'):
        assert shots[raw].startswith('first-person POV of a man') and 'his face out of frame' in shots[raw]
        assert 20 <= len(shots[raw].split()) <= 55   # parse_reply drops > 70 words
    assert 'standing man' not in ' '.join(shots.values()) and 'side view' not in shots['делает минет мужчине']
    assert 'minor, animal, violence or force' in fp.SYSTEM

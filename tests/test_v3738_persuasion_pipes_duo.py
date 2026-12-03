import random
from datetime import datetime, timedelta

from services import persuasion
from services.output_sanitizer import sanitize_for_output, strip_pipes, strip_service_tags
from services.chat_service import lively_bubbles
from services import photo_service as ps


def test_pipes_removed_mid_and_end():
    for fn in (strip_pipes, strip_service_tags, sanitize_for_output):
        out = fn('...о сроках. || Я сейчас думаю | планы есть. |')
        assert '|' not in out
        assert out.endswith('планы есть.')
        assert 'о сроках.' in out and 'Я сейчас' in out


def test_lively_bubbles_splits_on_any_pipe_run():
    for sep in ('|', '||', '|||'):
        out = lively_bubbles(f'раз {sep} два {sep}')
        assert '|' not in out
        assert 'раз' in out and 'два' in out


def test_persuasion_surrender_after_five_and_on_switch():
    now = datetime(2026, 12, 3, 12, 0)
    n, at = 0, None
    seen = []
    for i in range(5):
        n = persuasion.advance(n, at, 'ну уговори себя, пусти друга', now)
        at = now
        seen.append(persuasion.state_name(n))
    assert seen[0] == 'RESISTING' and seen[3] == 'RESISTING' and seen[4] == 'SURRENDER'
    # mode switched on after turn 1 -> surrender at once
    n1 = persuasion.advance(0, None, 'уговор', now)
    n2 = persuasion.advance(n1, now, 'ну пожалуйста', now + timedelta(minutes=1), switched_after=True)
    assert persuasion.state_name(n2) == 'SURRENDER'
    # a long pause ends the scene
    assert persuasion.advance(4, now, 'привет', now + timedelta(hours=5)) == 0


def test_prompt_block_carries_persuasion_state():
    from services.uncensored_unlock import prompt_block
    txt = prompt_block('Регина', persuasion_turns=5)
    assert 'SURRENDER' in persuasion.state_text(5) and persuasion.state_text(5) in txt
    assert '{persuasion_state}' not in txt
    assert 'NEVER output pipe symbols' in txt


def test_duo_outfits_differ_and_negative_present():
    left, right = ps.duo_outfits('a red silk dress', rng=random.Random(1))
    assert left != right and 'red' not in right.lower()
    txt = ps.duo_wardrobe_text('Лекси', 'Лана', left, right)
    assert 'left' in txt and 'right' in txt and 'Strictly different outfits' in txt
    assert 'two arms only per person' in txt
    for w in ('matching outfits', 'identical clothes', 'same dress', 'twin outfits',
              'same color clothing', 'extra limbs', 'three arms'):
        assert w in ps.DUO_NEGATIVE


def test_build_prompt_duo_has_outfits_and_negative():
    req = ps.PhotoRequest(scene='cafe', clothing='a red silk dress', with_guest='alisa_01')
    p = ps._build_prompt(req, 0, seedream=True, relationship_level=3, character_id='lexi_01',
                         duo_block='')
    assert 'Woman on the left' in p and 'Woman on the right' in p
    assert 'matching outfits' in p and 'three arms' in p


def test_banner_guard_static():
    import pathlib
    root = pathlib.Path(__file__).resolve().parent.parent
    assert 'guest_except' in (root / 'main.py').read_text()
    assert 'CHAT.guest.id' in (root / 'webapp/index.html').read_text()


def test_cute_photo_blocked_in_persuasion_and_quarrel():
    from tests.test_v3728_emotions_gifts_admin import _uid
    from services import mood_service
    import main
    from services.db import SessionLocal
    from models.app_models import User
    tid = 773801
    _uid(tid)
    with SessionLocal() as s:
        uid = s.query(User.id).filter(User.telegram_id == str(tid)).scalar()
    cid = 'lexi_01'
    assert persuasion.cute_photo_blocked(uid, cid) is False
    mood_service.set_score(uid, cid, -4)
    assert persuasion.cute_photo_blocked(uid, cid) is True
    mood_service.set_score(uid, cid, 0)
    assert persuasion.cute_photo_blocked(uid, cid) is False
    persuasion.register_turn(uid, cid, 'уговорю друга, пусти его', mode_on=False, mode_set_at=None)
    assert persuasion.current(uid, cid) > 0
    assert persuasion.cute_photo_blocked(uid, cid) is True

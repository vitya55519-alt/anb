"""V3.73.1: one prompt layer for every strip round + mood-only photo expressions."""
import re
from pathlib import Path

from services import strip_game as sg
from services import mood_service as mood

ROOT = Path(__file__).resolve().parent.parent
BUNDLE = {'time_bucket': 'day', 'tier': 'base', 'room_idx': 0, 'lingerie_idx': 0, 'outfit': 'x', 'outfit_idx': 1}
BAD = re.compile(r'nude|naked|undress|topless', re.I)


def test_all_games_are_covered_by_one_builder():
    assert set(sg.ROUND_KINDS) == {'rps', 'dice', 'truth_dare'}
    src = (ROOT / 'main.py').read_text()
    assert src.count('sg.stage_prompt(') == 1  # every round kind renders through it


def test_start_frame_seated_opaque_no_sheer():
    for _kind in sg.ROUND_KINDS:
        p = sg.stage_prompt(0, BUNDLE)
        assert 'sitting on a bed or soft couch facing the camera' in p
        assert 'leaning slightly forward' in p and 'cozy bedroom lighting' in p
        assert 'opaque thick fabric, fully covered chest, modest opaque top' in p
        for w in ('sheer fabric', 'see-through', 'visible nipples', 'pokies', 'transparent clothing',
                  'completely naked', 'full nudity'):
            assert w in p.split('Do not show:')[1]
        assert 'wardrobe' not in p.lower() and 'standing' not in p.lower()


def test_partial_strip_one_garment_only():
    top = sg.stage_prompt(1, BUNDLE, 'top')
    bottom = sg.stage_prompt(1, BUNDLE, 'bottom')
    assert 'topless, bare upper body, STILL WEARING tight opaque mini shorts' in top
    assert 'STILL WEARING opaque fitted crop top covering chest completely, no visible nipples' in bottom
    for p in (top, bottom):
        assert 'NOT fully naked' in p
        assert 'completely naked, full nudity, fully undressed' in p.split('Do not show:')[1]
        assert 'sitting on a bed' in p


def test_full_nudity_only_in_final_and_no_mood_leak():
    for stage in (0, 1):
        assert 'bare breasts' not in sg.stage_prompt(stage, BUNDLE, 'top')
    assert 'bare breasts' in sg.stage_prompt(2, BUNDLE, 'chest')
    assert sg.GAME_MAX > 300
    main = (ROOT / 'main.py').read_text()
    assert 'PHOTO_MOOD.set(None)' in main.split('async def _render(stage, st, pick=')[1][:2500]


def test_mood_blocks_have_no_undress_words():
    assert set(mood.EXPRESSION) == {'aroused', 'happy', 'calm', 'offended', 'angry'}
    for st, txt in mood.MOOD_PHOTO_BLOCK.items():
        assert txt and not BAD.search(txt), st
    assert 'flushed cheeks' in mood.expression_for('aroused')
    assert 'pouting lips' in mood.expression_for('offended')
    assert 'furrowed brows' in mood.expression_for('angry')


def test_intimacy_blocked_when_offended_or_angry():
    assert mood.blocks_intimacy('offended') and mood.blocks_intimacy('angry')
    for st in ('calm', 'happy', 'aroused', None):
        assert not mood.blocks_intimacy(st)
    assert 'Помириться · 50' in mood.INTIMACY_REFUSAL
    main = (ROOT / 'main.py').read_text()
    assert main.count('intimacy_blocked') >= 2
    assert "'mood_blocked'" in main

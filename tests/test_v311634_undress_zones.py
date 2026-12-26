"""V3.116.34 (owner): «Грудь» then «Раздеть» takes the TOP off (lace bra, then topless); «Попа» then «Раздеть»
takes the BOTTOMS off (lace panties, then bare from behind); plain «Раздеть» is a NEW pose in lingerie, then nude in
that same pose. The zone lives in Message.undress_ctx and travels with the history so the button says what comes off."""
import json
import pathlib
import random
import re

from services import undress_stages as us
from services import webapp_service

ROOT = pathlib.Path(__file__).resolve().parent.parent
CYR = re.compile('[а-яА-ЯёЁ]')
LOC = 'modern gym with mirrors and dumbbells'
OUT = 'grey tank top and black leggings'
MAIN = (ROOT / 'main.py').read_text(encoding='utf-8')
INDEX = (ROOT / 'webapp' / 'index.html').read_text(encoding='utf-8')


def _p(zone, stage, mood=None):
    return us.zone_prompt(zone, stage, location=LOC, outfit=OUT, mood=mood, rng=random.Random(2))


def test_chest_ladder_top_then_bra_same_pose():
    one = _p('chest', 1)
    assert 'taken her top off' in one and 'lace bra' in one
    assert 'everything below her waist stays exactly as in the reference' in one
    # V3.116.93: on the chest steps the body stays put and her arms stay behind her back (no third hand)
    assert 'the same body position' in one and f'same {LOC} background' in one and 'ARMS BACK: ' in one
    assert 'NOT naked yet' in one and 'no bare breasts' in one
    two = _p('chest', 2)
    assert 'bra off too' in two and 'topless' in two and 'bare breasts' in two
    assert 'everything below her waist stays' in two and 'NOT naked yet' not in two


def test_butt_ladder_bottoms_then_panties_from_behind():
    one = _p('butt', 1)
    assert 'taken her bottoms off' in one and 'lace panties' in one and 'top stays on' in one
    assert 'seen from behind' in one and 'no bare buttocks' in one
    two = _p('butt', 2)
    assert 'panties off too' in two and 'bare buttocks' in two and 'nude from the waist down' in two
    assert 'top stays exactly as in the reference' in two


def test_zone_steps_keep_the_frame_and_stay_english():
    for z in us.ZONES:
        for st in (1, 2):
            for mood in (None, 'happy', 'angry'):
                p = _p(z, st, mood)
                assert not CYR.search(p), (z, st, mood)
                assert ('two arms only, two hands total' in p) == (z == 'butt')   # V3.116.93: chest names no hand
                assert ('different pose' in p if z == 'butt' else 'a different body position' in p)
                assert 'new outfit' not in p
                assert 'Adult woman, 25+' in p
    # a lace colour never smuggles the word «nude» into a dressed step
    assert not any('nude' in c for c in us.LACE_COLOURS)


def test_plain_undress_is_a_new_pose_in_lingerie_then_nude_in_it():
    for seed in range(12):
        random.seed(seed)
        one = us.stage_prompt(1, location=LOC, outfit=OUT, variant='lingerie', mood='happy')
        assert 'NEW POSE:' in one and 'lace bra and lace panties' in one
        assert any(pose in one for pose in us.UNDRESS_POSES)
        assert 'NOT naked yet' in one and 'completely nude' not in one
        assert f'same {LOC} background' in one and 'two metres away' in one and 'tripod' not in one
        assert not CYR.search(one)
    two = us.stage_prompt(2, location=LOC, variant='lingerie', mood='happy')
    assert 'completely nude' in two and 'the SAME POSE' in two and 'bra and panties' in two
    # the old flash variants keep working for frames made before this build
    assert 'lifting up her top' in us.stage_prompt(1, variant='top')
    assert 'natural relaxed pose' in us.stage_prompt(2, variant='top')


def test_ctx_carries_the_zone_only_when_set():
    assert us.parse_ctx(us.dump_ctx(LOC, OUT, 'top')) == {'location': LOC, 'outfit': OUT, 'variant': 'top'}
    raw = us.dump_ctx(LOC, OUT, '', 'chest')
    assert json.loads(raw)['zone'] == 'chest' and us.zone_of(raw) == 'chest'
    assert us.zone_of(us.dump_ctx(LOC, OUT, '', 'butt')) == 'butt'
    assert us.zone_of(us.dump_ctx(LOC, OUT, '', 'feet')) == ''
    assert us.zone_of('') == '' and us.zone_of('not json') == '' and us.zone_of(None) == ''
    assert webapp_service._undress_zone(raw) == 'chest' and webapp_service._undress_zone(None) == ''


def test_closeups_open_mode_leave_her_clothes_on_for_the_next_step():
    chest = us.closeup_prompt('chest', explicit=True)
    assert 'her own top from the reference still on' in chest and 'no bare breasts' in chest
    butt = us.closeup_prompt('butt', explicit=True)
    assert 'her own bottoms from the reference' in butt and 'no full nudity' in butt


def test_zone_lines_say_what_came_off():
    assert 'лифчик' in ' '.join(us.ZONE_LINES[('chest', 2)])
    assert 'трусики' in ' '.join(us.ZONE_LINES[('butt', 2)])
    assert us.zone_line('chest', 1) in us.ZONE_LINES[('chest', 1)]
    assert us.zone_line('lingerie', 1) in us.ZONE_LINES[('lingerie', 1)]
    assert us.zone_line('lingerie', 2) == '' and us.zone_line('top', 1) == ''


def test_endpoint_wires_the_zone():
    # the close-up remembers its zone; the other zone starts from step 0
    i = MAIN.index("if action in ('butt', 'chest'):\n                # V3.84.2")
    block = MAIN[i:i + 2600]
    assert '_zone = action' in block
    assert "_cross = undress_stages.zone_of(stage_box[1]) not in ('', action)" in block
    assert 'nude=bool(frame_box[0]) and not _cross' in block
    # «Раздеть» under a zone frame undresses that zone; otherwise the lingerie ladder
    assert '_zone = undress_stages.zone_of(stage_box[1])' in block
    assert 'undress_stages.zone_prompt(_zone, new_stage' in block
    assert "_variant = _ctx.get('variant') or ('lingerie' if new_stage == 1 else '')" in block
    assert 'undress_stages.dump_ctx(' in MAIN and "_variant, _zone)" in MAIN
    # the 24h «already naked» window does not block a zone step; only the full nude frame opens it
    assert "_zone_flow = action == 'undress' and bool(_ust.zone_of(stage_box[1]))" in MAIN
    assert '(not _zone_flow and undress_nudity.is_nude(telegram_id, character_id))' in MAIN
    assert "if new_stage == 2 and action == 'undress' and not _zone:" in MAIN
    assert "'zone': (_zone if action in ('undress', 'butt', 'chest') else '')," in MAIN


def test_app_button_names_what_comes_off():
    assert 'esc(undressLabel(m))' in INDEX
    assert "if (m.zone === 'chest') return st === 1 ? (L.pa_off_bra" in INDEX
    assert "if (m.zone === 'butt') return st === 1 ? (L.pa_off_panties" in INDEX
    for label in ("pa_off_top: '🔥 Снять верх'", "pa_off_bra: '🔥 Снять лифчик'",
                  "pa_off_bottom: '🔥 Снять низ'", "pa_off_panties: '🔥 Снять трусики'"):
        assert label in INDEX, label
    assert "stage: Number(j.stage) || 0, zone: j.zone || ''" in INDEX
    src = (ROOT / 'services' / 'webapp_service.py').read_text(encoding='utf-8')
    assert "'zone': _undress_zone(getattr(m, 'undress_ctx', None))" in src

"""V3.116.40 (owner: «При игре фото приходил сразу голой, что снимать то? Мы говорили: она сидит напротив,
одета сексуально, для всех игр»). Every round of the strip game (rps, dice, truth_dare) is drawn from the round's
own short lines: she sits opposite him, dressed in a sexy two-piece look; one won round takes one piece; only the
paid final bares her. The fetish lines (nipples, NSFW, «his own fantasy») never ride on a dressed round any more."""
import contextvars
import re
from pathlib import Path

from services import strip_game as sg
from services import strip_game_phrases as sgp

ROOT = Path(__file__).resolve().parent.parent
MAIN = (ROOT / 'main.py').read_text()
CH = 'zhanna_01'
CASES = [(0, '', ''), (1, 'top', ''), (1, 'bottom', ''), (2, 'chest', 'top'), (2, 'chest', 'bottom'),
         (2, 'butt', 'top'), (2, 'butt', 'bottom')]


def _fitted(stage, pick='', prev='', world_line=''):
    from services import private_photo_service as pps
    from services.photo_service import no_phone_frame

    def go():
        b = sg.make_bundle(14, True, character_id=CH, world_line=world_line)
        t = sg.stage_prompt(stage, b, pick, prev) + sg.SOLO_NOTE
        req = pps.PrivatePhotoRequest(category='fetish', type_id='strip_game', location_id='', mood_id='sensual',
                                      character_id=CH, theme=t, game_stage=stage)
        raw = pps.build_private_photo_prompt(req, '', use_reference=True)
        return raw, pps._fit_spicy_prompt(no_phone_frame(raw))
    return contextvars.copy_context().run(go)


def test_dressed_rounds_carry_no_fetish_lines_and_keep_their_clothes():
    for stage, pick, prev in CASES[:3]:
        raw, fit = _fitted(stage, pick, prev)
        low = fit.lower()
        for w in ('nipple', 'nsfw', 'uncensored', 'his own fantasy', 'naked', 'topless', 'aroused'):
            assert w not in low, (stage, pick, w)
        scene = next(l for l in fit.split('\n') if l.startswith('STRIP GAME SCENE'))
        clothes = next(l for l in fit.split('\n') if l.startswith('CLOTHES:'))
        assert scene in raw and clothes in raw          # the length cap never cuts the round's own lines
        assert 'she sits opposite him' in scene and 'the camera is his eyes' in scene
        assert 'PLACE: a closed, private room' not in fit and 'THEME (he chose it' not in fit


def test_start_is_a_sexy_two_piece_look_fixed_per_heroine():
    b = sg.make_bundle(14, False, character_id=CH)
    assert b['look'] == sg.look_index(CH) == sg.make_bundle(20, True, character_id=CH)['look']
    top, bottom, _bra, _pan = sg.LOOKS[b['look']]
    p = sg.stage_prompt(0, b)
    assert top in p and bottom in p and 'fully dressed, sexy and fitted' in p
    bad = re.compile(r'(?i)school|pleated|denim|jeans|teen|girlish')
    for look in sg.LOOKS:
        assert len(look) == 4 and not bad.search(' '.join(look))


def test_one_round_takes_one_piece_and_the_final_follows_what_came_off():
    b = sg.make_bundle(14, False, character_id=CH)
    top, bottom, bra, panties = sg.LOOKS[b['look']]
    one_top = sg.stage_prompt(1, b, 'top')
    assert bra.split(' ', 1)[1] in one_top and bottom.split(' ', 1)[1] in one_top and 'bare breasts' not in one_top
    one_bottom = sg.stage_prompt(1, b, 'bottom')
    assert panties in one_bottom and top.split(' ', 1)[1] in one_bottom
    chest_after_top = sg.stage_prompt(2, b, 'chest', 'top')
    assert 'bare breasts' in chest_after_top and bottom.split(' ', 1)[1] + ' still on' in chest_after_top
    chest_after_bottom = sg.stage_prompt(2, b, 'chest', 'bottom')
    assert 'and her bra' in chest_after_bottom and panties + ' still on' in chest_after_bottom
    butt = sg.stage_prompt(2, b, 'butt', 'top')
    assert butt.startswith('REAR VIEW FRAME') and 'pulled down' in butt and bra.split(' ', 1)[1] + ' still on' in butt


def test_only_the_paid_final_is_uncensored():
    _raw, chest = _fitted(2, 'chest', 'top')
    assert 'NSFW content allowed' in chest and 'natural nipples' in chest
    _raw, butt = _fitted(2, 'butt', 'bottom')
    assert 'NSFW content allowed' in butt and 'REAR VIEW FRAME' in butt
    assert 'behind her at hip height' in butt              # the rear no-phone lock, not «in front of her»


def test_world_game_takes_the_world_outfit_and_place():
    line = ('SETTING: x. OUTFIT (fits this world): fitted pirate captain waistcoat over a white shirt, tight breeches. '
            'HAIRSTYLE (hair colour unchanged): loose waves. LOCATION: captain cabin of a pirate ship, brass lanterns.')
    look = sg.world_look(line)
    assert look == {'outfit': 'fitted pirate captain waistcoat over a white shirt, tight breeches',
                    'place': 'captain cabin of a pirate ship, brass lanterns'}
    b = sg.make_bundle(14, False, character_id=CH, world_line=line)
    p0 = sg.stage_prompt(0, b)
    assert 'captain cabin of a pirate ship' in p0 and 'pirate captain waistcoat' in p0 and 'living room' not in p0
    assert sg.make_bundle(14, False, character_id=CH)['world'] == {}


def test_old_pool_frames_are_never_served():
    keys = {sg._pick_idx(p, t, m) for p in ('top', 'bottom') for t in ('tier_1_2', 'tier_3_5', 'tier_6_10')
            for m in ('base', 'unc')}
    assert min(keys) >= 2000 and len(keys) == 12


def test_render_wiring_and_duo_note():
    assert MAIN.count('sg.stage_prompt(') == 1
    assert "sg.stage_prompt(stage, bundle, pick, st.get('pick') or '')" in MAIN
    assert '(sg.DUO_NOTE if duo_guest else sg.SOLO_NOTE)' in MAIN and 'game_stage=stage)' in MAIN
    assert "{'key': 'strip_game', 'visual': theme_text} if game_stage >= 0" in MAIN
    assert "game_stage=game_stage if cat_id == 'fetish' else -1" in MAIN
    assert 'world_line=_wline' in MAIN and 'character_id=character_id' in MAIN
    assert sg.DUO_NOTE.startswith('\nTWO PLAYERS:') and 'both adults' in sg.DUO_NOTE
    from services import private_photo_service as pps
    assert 'STRIP GAME SCENE' in pps._SPICY_NEVER_TRIM and 'TWO PLAYERS:' in pps._SPICY_NEVER_TRIM


def test_phrases_have_no_school_words():
    for lines in sgp.PHRASES.values():
        for line in lines:
            assert not re.search(r'(?i)школ', line)


def test_game_round_never_takes_the_prompt_hash_cache():
    assert 'cached = None if (series or _live_scene or game_stage >= 0) else cache_get(prompt, character_id)' in MAIN


# V3.116.40 (owner: «может она свою грудь сжать? … что делает руками — давай рандомно»)
def test_chest_frames_give_her_hands_a_random_job():
    import random
    from services import undress_stages as u
    for state, pool in u.CHEST_HANDS.items():
        assert len(pool) >= 5 and len(set(pool)) == len(pool)
        seen = {u.chest_hands(state, random.Random(i)) for i in range(60)}
        assert len(seen) == len(pool)                                   # random, every pose reachable
        for line in seen:
            assert line.startswith('HANDS: ') and 'two hands in total' in line
            assert not re.search(r'(?i)\b(?:no|not|never|without)\b', line)   # positive wording only
    for pose in u.CHEST_HANDS['dressed'] + u.CHEST_HANDS['bra']:
        assert 'bare' not in pose and 'nipple' not in pose
    # «Грудь» close-up: over the fabric while dressed, bare only on an already-bare frame; «Попа» has no hands line
    dressed = u.closeup_prompt('chest', location='kitchen', rng=random.Random(1))
    assert 'HANDS: ' in dressed and any(p in dressed for p in u.CHEST_HANDS['dressed'])
    nude = u.closeup_prompt('chest', nude=True, rng=random.Random(1))
    assert any(p in nude for p in u.CHEST_HANDS['bare'])
    assert not any(p in u.closeup_prompt('butt', rng=random.Random(1)) for p in sum(u.CHEST_HANDS.values(), ()))
    # «Раздеть» after «Грудь»: bra step -> hands in the bra, topless step -> hands on bare breasts; body stays put
    bra = u.zone_prompt('chest', 1, rng=random.Random(2), mood='happy')
    assert any(p in bra for p in u.CHEST_HANDS['bra']) and 'the same body position' in bra and 'the SAME POSE' not in bra
    top = u.zone_prompt('chest', 2, rng=random.Random(2))
    assert any(p in top for p in u.CHEST_HANDS['bare'])
    butt = u.zone_prompt('butt', 1, rng=random.Random(2))
    assert 'the SAME POSE' in butt and 'HANDS: both hands do exactly' not in butt


def test_game_chest_final_hands_on_her_breasts_and_kept_by_the_cap():
    import random
    from services import undress_stages as u
    b = sg.make_bundle(14, True, character_id=CH)
    p = sg.stage_prompt(2, b, 'chest', 'top', rng=random.Random(3))
    assert sg.SEAT_HANDS not in p and 'her hands on her own bare breasts' in p
    assert any(x in p for x in u.CHEST_HANDS['bare'])
    for stage, pick in ((0, ''), (1, 'top'), (1, 'bottom')):
        assert sg.SEAT_HANDS in sg.stage_prompt(stage, b, pick) and 'HANDS:' not in sg.stage_prompt(stage, b, pick)
    assert 'HANDS:' not in sg.stage_prompt(2, b, 'butt', 'top')
    _raw, fit = _fitted(2, 'chest', 'top')
    assert len([l for l in fit.split('\n') if l.startswith('HANDS:')]) == 1

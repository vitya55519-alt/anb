"""V3.72.7: «Игра на раздевание» — server-driven mini game in the chat.

The code decides every round (rock-paper-scissors, dice, truth-or-dare) so no
LLM tokens are spent. One game locks one bundle (room + start outfit +
lingerie color + time bucket). Stage frames come from a shared 1:5 cache pool;
the final frame is always fresh and is the only paid photo (250), next to the
50 rematch and the 400 animate. Adult fictional heroines only; the endpoint
keeps the consent and adult_confirmed gates.
"""
from __future__ import annotations

import logging
import random
import re
import uuid
import zlib

from services import scene_variety as sv
from services import strip_game_phrases as phrases
from services.dialog_store import DialogStore

logger = logging.getLogger(__name__)

REVENGE_PEACHES = 50
FINAL_PEACHES = 250
ANIMATE_PEACHES = 400
POOL_SIZE = 5
CACHE_USE_PROB = 0.8          # pool still filling: 4 of 5 games reuse a frame
OFFER_FIRST = (10, 12)
OFFER_NEXT = (15, 20)
ROUND_KINDS = ('rps', 'dice', 'truth_dare')
RPS = ('rock', 'scissors', 'paper')
RPS_LABEL = {'rock': '✊', 'scissors': '✌️', 'paper': '✋'}
_BEATS = {'rock': 'scissors', 'scissors': 'paper', 'paper': 'rock'}

_state = DialogStore('strip_game')
_offer = DialogStore('strip_offer')


# ── offer cadence ─────────────────────────────────────────────────────────
def offer_due(telegram_id: int, user_msgs: int, rng=None) -> bool:
    """True once at his 10-12th message, then every 15-20 messages."""
    rng = rng or random
    if _state.get(telegram_id):
        return False
    rec = _plain(_offer.get(telegram_id) or {})
    nxt = rec.get('next_at')
    if nxt is None:
        _offer[telegram_id] = {'next_at': rng.randint(*OFFER_FIRST)}
        nxt = _offer[telegram_id]['next_at']
    if user_msgs < nxt:
        return False
    _offer[telegram_id] = {'next_at': user_msgs + rng.randint(*OFFER_NEXT)}
    return True


# ── rounds ────────────────────────────────────────────────────────────────
def round_kind(game_no: int, stage: int) -> str:
    return ROUND_KINDS[(game_no + stage) % len(ROUND_KINDS)]


def play_round(kind: str, choice: str, rng=None) -> dict:
    """{'result': win|lose|draw, 'detail': text}."""
    rng = rng or random
    if kind == 'rps':
        mine = rng.choice(RPS)
        if choice not in RPS:
            choice = rng.choice(RPS)
        if choice == mine:
            res = 'draw'
        else:
            res = 'win' if _BEATS[choice] == mine else 'lose'
        return {'result': res, 'detail': f'{RPS_LABEL[choice]} vs {RPS_LABEL[mine]}'}
    if kind == 'dice':
        you, her = rng.randint(1, 6), rng.randint(1, 6)
        res = 'draw' if you == her else ('win' if you > her else 'lose')
        return {'result': res, 'detail': f'🎲 {you} : {her}'}
    # truth_dare: his pick is a flavour, the coin decides
    res = 'win' if rng.random() < 0.55 else 'lose'
    word = 'Правда' if choice == 'truth' else 'Действие'
    return {'result': res, 'detail': word}


def round_buttons(kind: str) -> list[dict]:
    if kind == 'rps':
        return [{'act': 'move', 'arg': k, 'label': RPS_LABEL[k]} for k in RPS]
    if kind == 'dice':
        return [{'act': 'move', 'arg': 'roll', 'label': '🎲 Бросить кости'}]
    return [{'act': 'move', 'arg': 'truth', 'label': 'Правда'},
            {'act': 'move', 'arg': 'dare', 'label': 'Действие 18+'}]


def round_intro(kind: str) -> str:
    return {'rps': 'Камень, ножницы, бумага. Выбирай:',
            'dice': 'Кости на желание. Кто выбросит больше, тот и выиграл:',
            'truth_dare': 'Правда или действие 18+. Выбирай:'}[kind]


# ── bundle and prompts ────────────────────────────────────────────────────
def make_bundle(hour, passion: bool, rng=None, character_id: str = '', world_line: str = '') -> dict:
    """V3.116.40: ``look`` — her two-piece game look (fixed per heroine); ``world`` — the world's own outfit and
    place when the game runs inside «🌍 Мой мир»."""
    rng = rng or random
    slot = sv.time_slot(hour if hour is not None else 14)
    rooms = sv.SLOT_ROOMS[slot]
    room = rng.choice(rooms)
    return {
        'time_bucket': slot,
        'tier': 'passion' if passion else 'base',
        'room_idx': sv.ROOMS.index(room),
        'lingerie_idx': rng.randrange(len(sv.LINGERIE_COLORS)),
        'outfit': sv.build_outfit('home', sv.TAG_HOME, 0, f'sg{uuid.uuid4().hex[:4]}', passion=passion, rng=rng),
        'outfit_idx': rng.randrange(1000),
        'look': look_index(character_id),
        'world': world_look(world_line) if world_line else {},
    }


# V3.116.40 (owner: «фото пришло сразу голой — что снимать то? Мы говорили: она сидит напротив, одета сексуально,
# для всех игр»). The old round text rode the fetish path: the length cap cut its clothes sentence, and the fetish
# lines left behind («visible natural nipples», «NSFW … uncensored») undressed her on the very first frame. Now every
# round (rps, dice, truth_dare) is drawn from these short lines — ``STRIP GAME SCENE:`` and ``CLOTHES:`` are never
# trimmed — with positive wording only: she sits OPPOSITE him (the camera is his eyes), dressed in a sexy two-piece
# look; one won round takes exactly one piece (her bra or panties show), and only the paid final bares her.
LOOKS = (   # (top, bottom, bra, panties) — two pieces, so one round takes exactly one of them
    ('a tight low-cut black satin camisole top on thin straps', 'a short fitted black leather mini skirt',
     'a black lace bra', 'black lace panties'),
    ('a fitted wine-red wrap top with a deep V neckline', 'a tight black mini skirt',
     'a wine-red lace bra', 'wine-red lace panties'),
    ('an emerald silk blouse unbuttoned low to her cleavage', 'a tight high-waisted black pencil mini skirt',
     'a black satin bra', 'black satin panties'),
    ('a fitted black off-shoulder knit top hugging her bust', 'tight black high-waisted mini shorts',
     'a red lace bra', 'red lace panties'),
    ('a fitted red satin halter top with a deep neckline', 'a short black satin mini skirt',
     'a black lace balconette bra', 'black lace panties'),
    ('a white fitted silk shirt unbuttoned to her cleavage, sleeves rolled up', 'a tight beige suede mini skirt',
     'a white lace bra', 'white lace panties'),
)
SEAT_HANDS = 'one hand on her knee and the other holding a playing card'
SEAT = ('she sits opposite him on a soft sofa across a low coffee table, facing the camera, leaning slightly forward, '
        f'{SEAT_HANDS}; a pair of dice, a deck of cards and two glasses '
        'of wine lie on the table between them; warm evening lamp light in a cozy living room')
SEAT_WORLD = ('she sits opposite him across a small low table in this place — {place} — facing the camera, leaning '
              'slightly forward, ' + SEAT_HANDS + '; a pair of dice and a deck '
              'of cards lie on the table between them')
CAMERA = ('seen through his eyes from his seat across the table: seated eye level about two metres away, her whole '
          'seated figure from head to knees in the frame, her face large, sharp and lit')
REAR_CAMERA = ('seen through his eyes from his seat: her back and bare butt toward the camera at hip height, her face '
               'turned back over her shoulder, sharp and lit')
FACE = {0: 'a playful confident smile, eyes on the camera, daring him to win the next round',
        1: 'a playful, slightly shy smile and a light blush, eyes on the camera',
        2: 'a bold sultry smile, lips softly parted, eyes on the camera'}
# V3.75.5: appended to the round prompt when the chat is a duo — both girls play, same stage of the game.
DUO_NOTE = ('\nTWO PLAYERS: both women sit opposite him side by side and play together, both adults, both willing '
            'and playful; each of them wears exactly the same stage of the game as the CLOTHES line says.')
SOLO_NOTE = ' She is the only person in the picture.'
GAME_MAX = 1200  # the wish filter cuts at 300 chars; a game prompt is longer
GAME_GAMES = ROUND_KINDS


def look_index(character_id: str) -> int:
    """Her look for the game: fixed per heroine, so a pooled stage frame always matches this game's final."""
    return zlib.crc32((character_id or '').encode()) % len(LOOKS)


def world_look(world_line: str) -> dict:
    """Inside a world the game takes the world's own outfit and place (my_world.photo_tags positive line)."""
    out = {}
    for key, rx in (('outfit', r'OUTFIT \(fits this world\): (.+?)\.(?:\s+[A-Z][A-Z ]{3,}[:(]|$)'),
                    ('place', r'LOCATION: (.+?)\.(?:\s+[A-Z][A-Z ]{3,}[:(]|$)')):
        m = re.search(rx, world_line or '')
        if m:
            out[key] = m.group(1).strip()[:260]
    return out


def _parts(bundle: dict) -> tuple[str, str, str, str]:
    w = bundle.get('world') or {}
    if w.get('outfit'):
        return ('the upper part of her outfit', 'the lower part of her outfit', 'a simple lace bra',
                'simple lace panties')
    i = bundle.get('look')
    return LOOKS[i if isinstance(i, int) and 0 <= i < len(LOOKS) else 0]


def _her(item: str) -> str:
    """«a black lace bra» → «her black lace bra» (a piece she already wears)."""
    return re.sub(r'^(?:an?|the)\s+', 'her ', item or '', flags=re.I) if not item.startswith('her ') else item


def stage_prompt(stage: int, bundle: dict, pick: str = '', prev: str = '', rng=None) -> str:
    """English lines for the renderer, shared by every round kind (rps, dice, truth_dare).
    stage 0 dressed, 1 one piece off (pick bottom = lower garment, else top) — her bra or panties show,
    2 the paid final (pick chest | butt; ``prev`` = what came off at stage 1): the only bare stage."""
    w = bundle.get('world') or {}
    top, bottom, bra, panties = _parts(bundle)
    if stage >= 1:   # from the first lost round on, every piece is one she already wears
        top, bottom, bra, panties = _her(top), _her(bottom), _her(bra), _her(panties)
    seat = SEAT_WORLD.format(place=w['place']) if w.get('place') else SEAT
    head = 'STRIP GAME SCENE (two adults, their own game): the woman is a fictional adult. '
    if stage >= 2 and pick == 'butt':
        upper = bra if prev == 'top' else top
        lower = bottom + ' and ' + panties if prev != 'bottom' else panties
        # V3.116.41 (owner: «Все фото сзади сделай разные позиции»): the butt final takes one of four positions
        from services import rear_poses
        _tag, act = rear_poses.pick(rear_poses.GAME, rng=rng)
        return (f'REAR VIEW FRAME — {head}The final of the game: {act}, looking back over her shoulder; '
                f'{REAR_CAMERA}. Her face: {FACE[2]}.\n'
                f'CLOTHES: {lower} pulled down to her thighs, her bare round butt to the camera, {upper} still on.')
    if stage >= 2:
        lower = bottom if prev == 'top' else panties
        took = bra if prev == 'top' else f'{top} and her bra'
        # V3.116.40 (owner: «может она свою грудь сжать? … давай рандомно»): her hands do a random job on her breasts
        from services import undress_stages
        seat = seat.replace(SEAT_HANDS, 'her hands on her own bare breasts')
        return (f'{head}The final of the game: {seat}; {CAMERA}. Her face: {FACE[2]}.\n'
                f'CLOTHES: she has taken off {took}: bare breasts with natural nipples, {lower} still on.\n'
                f'{undress_stages.chest_hands("bare", rng)}')
    if stage == 1 and pick == 'bottom':
        clothes = (f'she lost a round and took off {bottom}: now she sits in {top} and {panties}, '
                   'bare legs, the top fully on.')
    elif stage == 1:
        clothes = (f'she lost a round and took off {top}: now she sits in {bra} and {bottom}, bare shoulders '
                   'and belly, the bra fully on.')
    elif w.get('outfit'):
        clothes = f'fully dressed, sexy and fitted: {w["outfit"]}; thick opaque fabric.'
    else:
        clothes = (f'fully dressed, sexy and fitted: {top} and {bottom}; thick opaque fabric, the neckline shows her '
                   'cleavage.')
    return (f'{head}{"Before the first round" if stage == 0 else "One round lost"}: {seat}; {CAMERA}. '
            f'Her face: {FACE[min(stage, 1)]}.\nCLOTHES: {clothes}')


# ── cache pool 1:5 ────────────────────────────────────────────────────────
def pool_decision(pool_ids: list[int], seen_ids: set[int], rng=None) -> int | None:
    """Cached scene id to serve now, or None for a fresh render."""
    rng = rng or random
    unseen = [i for i in pool_ids if i not in seen_ids]
    if not unseen:
        return None
    if len(pool_ids) >= POOL_SIZE or rng.random() < CACHE_USE_PROB:
        return rng.choice(unseen)
    return None


def cache_get(user_db_id: int, character_id: str, stage: int, bucket: str, tier: str, pick: str = '',
              rel_tier: str = 'tier_1_2', mode: str = 'base'):
    """Row of a cached frame this user has not seen, or None.

    V3.80.0: the pool key is (character, stage, pick) only. The round prompt never reads the time
    slot or the passion tier (stage_prompt is constant per stage and pick), so keying on them split
    one pool into 8 and with a handful of players no cell ever held a frame another player could
    be served: 13 fresh renders, 0 hits in a week. ``bucket`` and ``tier`` stay for the row columns."""
    from sqlalchemy import select
    from models.app_models import GameSceneCache, UserSeenGameScene
    from services.db import SessionLocal
    if stage >= 2:
        return None
    with SessionLocal() as s:
        rows = s.scalars(select(GameSceneCache).where(
            GameSceneCache.character_id == character_id, GameSceneCache.stage == stage,
            GameSceneCache.room_idx == _pick_idx(pick, rel_tier, mode))).all()
        seen = set(s.scalars(select(UserSeenGameScene.scene_cache_id).where(
            UserSeenGameScene.user_id == user_db_id)).all())
        chosen = pool_decision([r.id for r in rows], seen)
        if chosen is None:
            return None
        row = next(r for r in rows if r.id == chosen)
        s.add(UserSeenGameScene(user_id=user_db_id, scene_cache_id=row.id))
        s.commit()
        return {'id': row.id, 'image_url': row.image_url}


def _pick_idx(pick: str, rel_tier: str = 'tier_1_2', mode: str = 'base') -> int:
    """The pool discriminator kept in the room_idx column: choice (top 0 / bottom 1), the relationship
    tier (tier_1_2 / tier_3_5 / tier_6_10) and the mode (base / unc). V3.81.0: offset 1000 so the
    frames cached before the tiers existed (room_idx 0/1) are never served to anybody. V3.116.40: offset 2000 —
    the frames drawn with the old fetish-path text (the first round sometimes came out bare) are never served again."""
    from services.photo_tiers import TIERS
    t = TIERS.index(rel_tier) if rel_tier in TIERS else 0
    return 2000 + (1 if pick == 'bottom' else 0) + 10 * t + (100 if mode == 'unc' else 0)


def cache_save(user_db_id: int, character_id: str, stage: int, bundle: dict, image_url: str, pick: str = '',
               rel_tier: str = 'tier_1_2', mode: str = 'base'):
    from sqlalchemy import select, func
    from models.app_models import GameSceneCache, UserSeenGameScene
    from services.db import SessionLocal
    if stage >= 2:
        return None
    with SessionLocal() as s:
        count = s.scalar(select(func.count()).select_from(GameSceneCache).where(
            GameSceneCache.character_id == character_id, GameSceneCache.stage == stage,
            GameSceneCache.room_idx == _pick_idx(pick, rel_tier, mode))) or 0
        if count >= POOL_SIZE:
            return None
        row = GameSceneCache(character_id=character_id, stage=stage, time_bucket=bundle['time_bucket'],
                             outfit_tier=bundle['tier'], room_idx=_pick_idx(pick, rel_tier, mode),
                             outfit_idx=bundle['outfit_idx'], lingerie_idx=bundle['lingerie_idx'],
                             image_url=image_url)
        s.add(row)
        s.flush()
        s.add(UserSeenGameScene(user_id=user_db_id, scene_cache_id=row.id))
        s.commit()
        return row.id


# ── state ─────────────────────────────────────────────────────────────────
def _plain(v):
    from collections.abc import Mapping
    if isinstance(v, Mapping):
        return {k: _plain(v[k]) for k in v}
    if isinstance(v, (list, tuple)):
        return [_plain(x) for x in v]
    return v


def get_state(telegram_id: int) -> dict | None:
    st = _state.get(telegram_id)
    return _plain(st) if st else None


def save_state(telegram_id: int, st: dict) -> None:
    _state[telegram_id] = st


def clear_state(telegram_id: int) -> None:
    try:
        del _state[telegram_id]
    except KeyError:
        pass


def new_game(telegram_id: int, character_id: str, bundle: dict, status_key: str, game_no: int = 0) -> dict:
    st = {'char': character_id, 'game_id': uuid.uuid4().hex[:8], 'stage': 0, 'phase': 'round',
          'round_kind': round_kind(game_no, 0), 'bundle': bundle, 'status_key': status_key,
          'game_no': game_no, 'last_media': '', 'pick': '', 'wins': 0}
    save_state(telegram_id, st)
    return st


def summary_line(st: dict, outcome: str) -> str:
    return f'[игра на раздевание: {outcome}]'

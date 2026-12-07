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
import uuid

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
def make_bundle(hour, passion: bool, rng=None) -> dict:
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
    }


_SAFE = ('The woman is a fictional adult aged 25. Candid third-person photograph, medium full-body shot, '
         'eye-level, not a selfie, no phone in hand, natural skin texture, her face clearly visible.')


# V3.73.1: ONE prompt layer for every strip round (rps, dice, truth_dare all end in
# stage_prompt). Pose and scene are fixed, the strip is strictly one garment at a
# time, and the negatives ride inside the text (the theme has no negative channel).
# V3.75.5: appended to the round prompt when the chat is a duo — both girls play, same level of undress.
DUO_NOTE = (' Both women play the strip game together in the same frame, both adults, both willing and playful; '
            'each shows the same stage as described, never one fully covered and the other nude.')
GAME_MAX = 1200  # the wish filter cuts at 300 chars; a game prompt is longer
POSE = ('sitting on a bed or soft couch facing the camera, leaning slightly forward, playful gaze, '
        'cozy bedroom lighting')
START_OUTFIT = 'a fitted opaque crop top or short shirt with mini shorts or a mini skirt'
POS_START = 'opaque thick fabric, fully covered chest, modest opaque top'
NEG_START = ('sheer fabric, see-through, visible nipples, pokies, transparent clothing, '
             'completely naked, full nudity, fully undressed')
POS_TOP_OFF = ('topless, bare upper body, STILL WEARING tight opaque mini shorts covering hips and groin '
               'completely, NOT fully naked')
POS_BOTTOM_OFF = ('STILL WEARING opaque fitted crop top covering chest completely, no visible nipples, '
                  'bare lower body, NOT fully naked')
NEG_PARTIAL = 'completely naked, full nudity, fully undressed'
GAME_GAMES = ROUND_KINDS


def _base() -> str:
    return (f'{_SAFE} She is {POSE}. ')


def stage_prompt(stage: int, bundle: dict, pick: str = '') -> str:
    """English theme text for the renderer, shared by every round kind.
    stage 0 clothed, 1 one piece off (pick bottom = lower garment, else top),
    2 final (pick = chest | butt): the only stage where full nudity is allowed."""
    if stage == 0:
        return (_base() + f'She wears {START_OUTFIT}; {POS_START}. Do not show: {NEG_START}.')
    if stage == 1:
        if pick == 'bottom':
            return (_base() + f'Game of strip, one garment off: {POS_BOTTOM_OFF}. Do not show: {NEG_PARTIAL}.')
        return (_base() + f'Game of strip, one garment off: {POS_TOP_OFF}. Do not show: {NEG_PARTIAL}.')
    if pick == 'butt':
        return (_base() + 'Final of the strip game: shot from behind, she looks back over her shoulder at the camera, '
                          'panties pulled down, her top still on, confident gaze.')
    return (_base() + 'Final of the strip game: her bra removed, bare breasts, panties still on, '
                      'confident gaze at the camera.')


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
    frames cached before the tiers existed (room_idx 0/1) are never served to anybody."""
    from services.photo_tiers import TIERS
    t = TIERS.index(rel_tier) if rel_tier in TIERS else 0
    return 1000 + (1 if pick == 'bottom' else 0) + 10 * t + (100 if mode == 'unc' else 0)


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

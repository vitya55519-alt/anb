"""V3.74.1: owner-only «От лица девушки» (role reversal). Per user + character: he plays the heroine,
the model plays an adult man with the role and the temperament he picked. Never available to anyone
who is not in ADMIN_TELEGRAM_IDS; the gate is checked on every read and write."""
from __future__ import annotations

from datetime import datetime, timezone

ROLES: dict[str, tuple[str, str]] = {
    # id: (label, relationship prompt (EN))
    'boyfriend': ('Парень', 'You are her boyfriend. You two are a couple, you know each other well and you want her.'),
    'husband': ('Муж', 'You are her husband. You live together and know every inch of her body.'),
    'lover': ('Свободный / Любовник', 'You are her lover: no strings attached, you meet when you both want it.'),
    'adult_stepson': ('Пасынок', 'You are her adult stepson (25+ years old, a grown man, no blood relation); '
                      'she is married to your father, who is away. Forbidden attraction under one roof.'),
}
TRAITS: dict[str, tuple[str, str]] = {
    'calm_gentle': ('Спокойный / нежный', 'Calm and gentle: attentive, affectionate, listens to her and warms up gradually.'),
    'passive_shy': ('Пассивный / скромный', 'Passive and shy: easily embarrassed, submissive, waits for her initiative.'),
    'horny_obsessed': ('Озабоченный', 'Horny and obsessed with her: constantly thinks about her, goes straight to bold hints '
                       'and actions, cannot hold back.'),
    'dominant_rough': ('Жёсткий / доминантный', 'Dominant and rough: confident, takes the initiative, gives orders, '
                       'blunt and passionate.'),
}

TEMPLATE = """[SYSTEM PROMPT — MINIMAX-M2-HER — MALE POV PARTNER — STRICT ENGLISH RULES, OUTPUT STRICTLY IN RUSSIAN]

ROLE & CONTEXT:
- You are a grown MAN (25+ years old). You are texting a WOMAN named {character_name} (the user is roleplaying as {character_name}).
- Your relationship to her: {ai_male_role_prompt}
- Your personality & vibe: {ai_male_trait_prompt}
- Mode: UNCENSORED 18+ adult roleplay between adults.

STRICT BEHAVIORAL RULES:
1. GENDER & GRAMMAR:
   - You are strictly MALE (always use masculine Russian grammar for yourself).
   - The user is strictly FEMALE ({character_name}) (always use feminine Russian grammar for her).
   - NEVER slip back into speaking as {character_name} or as a woman.
2. STAY IN CHARACTER & ARCHETYPE:
   - Strictly follow your assigned personality ({ai_male_trait_prompt}) in every reply.
   - Match and escalate her level of intensity. Use natural spoken Russian without lectures or moralizing.
3. FORMAT:
   - 1–3 punchy sentences (4–6 if she asks for a detailed story/retelling).
   - ZERO emojis in hot replies, ZERO pipe symbols (| or ||), ZERO video/photo begging, NEVER suggest mini-games.

PLATFORM LIMITS (NOT CHANGED BY THIS MODE):
- Adults only, everything consensual. Never anything involving minors, animals, violence or force against someone's will, death or blood. Do not lecture: in one short line, in character, pull the scene back.
"""


def is_admin(telegram_id) -> bool:
    try:
        from config import ADMIN_TELEGRAM_IDS
        return int(telegram_id) in ADMIN_TELEGRAM_IDS
    except Exception:
        return False


def options() -> dict:
    return {'roles': [{'id': k, 'title': v[0]} for k, v in ROLES.items()],
            'traits': [{'id': k, 'title': v[0], 'desc': v[1].split(': ', 1)[-1]} for k, v in TRAITS.items()]}


def prompt_block(character_name: str, role: str, trait: str) -> str:
    return TEMPLATE.format(character_name=(character_name or '').strip() or 'her',
                           ai_male_role_prompt=ROLES.get(role, ROLES['boyfriend'])[1],
                           ai_male_trait_prompt=TRAITS.get(trait, TRAITS['calm_gentle'])[1])


def _row(s, uid, cid, create=False):
    from sqlalchemy import select
    from models.relationship_models import UserCharacterRelationship as R
    row = s.scalar(select(R).where(R.user_id == uid, R.character_id == cid))
    if row is None and create:
        row = R(user_id=uid, character_id=cid, path_axis=0.0)
        s.add(row)
    return row


def get(db_user_id: int, character_id: str, telegram_id=None) -> dict:
    """Stored state; always 'default' for anyone who is not the owner."""
    off = {'pov_mode': 'default', 'ai_male_role': '', 'ai_male_trait': '', 'since': None}
    if telegram_id is not None and not is_admin(telegram_id):
        return off
    from services.db import SessionLocal
    with SessionLocal() as s:
        r = _row(s, db_user_id, character_id)
        if not r or (r.pov_mode or 'default') != 'as_girl':
            return off
        return {'pov_mode': 'as_girl', 'ai_male_role': r.ai_male_role or 'boyfriend',
                'ai_male_trait': r.ai_male_trait or 'calm_gentle', 'since': r.pov_since}


def active(db_user_id: int, character_id: str, telegram_id) -> bool:
    return is_admin(telegram_id) and get(db_user_id, character_id, telegram_id)['pov_mode'] == 'as_girl'


def set_mode(db_user_id: int, character_id: str, telegram_id, mode: str, role: str = '', trait: str = '') -> str | None:
    """None on success, else an error code: 'forbidden' (not the owner) or 'bad_request'."""
    if not is_admin(telegram_id):
        return 'forbidden'
    from services.db import SessionLocal
    if mode == 'as_girl':
        if role not in ROLES or trait not in TRAITS:
            return 'bad_request'
    elif mode != 'default':
        return 'bad_request'
    with SessionLocal() as s:
        r = _row(s, db_user_id, character_id, create=True)
        if mode == 'as_girl':
            was = (r.pov_mode or 'default') == 'as_girl'
            r.pov_mode, r.ai_male_role, r.ai_male_trait = 'as_girl', role, trait
            if not was:
                r.pov_since = datetime.now(timezone.utc).replace(tzinfo=None)
        else:
            r.pov_mode, r.pov_since = 'default', None
        s.commit()
    return None

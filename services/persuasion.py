"""V3.73.8: «Уговоры -> Сдача». While he talks her into a daring adult fantasy (a third man, sharing,
money, a friend), she may tease and hesitate for four turns, never with a lecture and never with a
flat «never»; from turn 5, or right after he switches to «После полуночи», she gives in willingly and
plays the scene. The counter lives on the relationship row (user + character), so it works for every
heroine and in the duo."""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone

RESIST_TURNS = 4          # turns 1..4: playful resistance
SURRENDER_AT = 5          # turn 5+: she agrees
WINDOW = timedelta(hours=3)   # a pause this long ends the persuasion scene
CAP = 9

PUSH = re.compile(
    r'(уговор|соглас(?:и|ись|на|ен)\b|пожалуйста|прошу\b|ну\s+давай|давай\s+(?:же|попробуем|сделаем)'
    r'|другому\s+мужчин|другим\s+мужчин|с\s+другим\b|друг\w*\s+мужик|чужим|втроём|втроем|свинг|поделись|поделить'
    r'|делиться|отдам\s+тебя|продам|продаю|продавать|за\s+деньги|долг|сосед\w*|друг\w*\s+придёт|хозяин\w*'
    r'|арендодател\w*|пусти\w*\s+(?:его|друга)|third|share)', re.I)


def looks_like_push(text: str) -> bool:
    return bool(PUSH.search(text or ''))


def advance(turns: int | None, at: datetime | None, text: str, now: datetime,
            switched_after: bool = False) -> int:
    """New counter value for his message. `switched_after`: the mode was switched on after the last turn."""
    n = int(turns or 0)
    if n and at and now - at > WINDOW:
        n = 0
    if looks_like_push(text):
        n = n + 1 if n else 1
    elif n:
        n += 1            # he keeps playing the same scene
    if n and switched_after:
        n = max(n, SURRENDER_AT)
    return min(n, CAP)


def state_name(turns: int | None) -> str:
    n = int(turns or 0)
    return 'NONE' if n <= 0 else ('RESISTING' if n < SURRENDER_AT else 'SURRENDER')


def state_text(turns: int | None) -> str:
    """The English line that fills {persuasion_state} of the prompt."""
    n = int(turns or 0)
    name = state_name(n)
    if name == 'NONE':
        return 'NONE (nobody is persuading her; ignore the persuasion rules and just follow the scene).'
    if name == 'RESISTING':
        return (f'RESISTING (persuasion turn {n} of {RESIST_TURNS}): a flash of shame or a teasing word '
                'inside this same reply, then she gives in with desire and plays it. No moralizing, no flat "never", '
                'no stalling over several turns.')
    return ('SURRENDER (persuasion turn %d): the resistance is over. She has just agreed willingly and with '
            'desire ("ну ладно... уговорил..."). From this reply on she plays the scene he asked for, '
            'explicitly and actively, and never backs out again.' % n)


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def register_turn(db_user_id: int, character_id: str, text: str, *, mode_on: bool = False,
                  mode_set_at: datetime | None = None, now: datetime | None = None) -> int:
    """Count his message in the scene and return the new counter (also stored)."""
    from sqlalchemy import select
    from models.relationship_models import UserCharacterRelationship as R
    from services.db import SessionLocal
    now = now or _now()
    with SessionLocal() as s:
        row = s.scalar(select(R).where(R.user_id == db_user_id, R.character_id == character_id))
        old_n = int(getattr(row, 'persuasion_turns', 0) or 0) if row else 0
        old_at = getattr(row, 'persuasion_at', None) if row else None
        # the mode went ON after the last persuasion turn: the refusal inertia is dropped
        switched = bool(mode_on and mode_set_at and old_n and old_at and mode_set_at >= old_at)
        n = advance(old_n, old_at, text, now, switched)
        if row is None and n == 0:
            return 0
        if row is None:
            row = R(user_id=db_user_id, character_id=character_id, path_axis=0.0)
            s.add(row)
        if n != old_n or n:
            row.persuasion_turns = n
            row.persuasion_at = now
            s.commit()
        return n


def current(db_user_id: int, character_id: str) -> int:
    """Stored counter, 0 when the scene went cold."""
    from sqlalchemy import select
    from models.relationship_models import UserCharacterRelationship as R
    from services.db import SessionLocal
    with SessionLocal() as s:
        row = s.scalar(select(R).where(R.user_id == db_user_id, R.character_id == character_id))
    if not row or not row.persuasion_turns:
        return 0
    if row.persuasion_at and _now() - row.persuasion_at > WINDOW:
        return 0
    return int(row.persuasion_turns)


def cute_photo_blocked(db_user_id: int | None, character_id: str | None) -> bool:
    """V3.73.8: no everyday «заскочила за кофе» photo while she is offended or angry, while he is
    persuading her, or in a hot 18+ scene (mode on or aroused). Fails open to False."""
    if not db_user_id or not character_id:
        return False
    try:
        from sqlalchemy import select
        from models.app_models import User
        from services import mood_service
        from services.db import SessionLocal
        if mood_service.get(db_user_id, character_id)['state'] in ('offended', 'angry', 'aroused'):
            return True
        if current(db_user_id, character_id) > 0:
            return True
        from services import explicit_mode
        with SessionLocal() as s:
            u = s.get(User, db_user_id)
        return bool(u and explicit_mode.is_on(u))
    except Exception:
        return False

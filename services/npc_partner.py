"""V3.117.0: the partner / third person of her marital status speaks in the chat as [NPC: Роль] — a toggle
under «Семейное положение» (off by default) with two formats: «🫣 Тайно за спиной» (secret) and
«🔥 На его глазах» (watching). The NPC line is plain text: no voice, no photo, never in the frame."""
from __future__ import annotations

MODES = ('secret', 'watching')
SUBTITLE = 'Будет отвечать текстом в чате (без голоса и фото)'
PILLS = {'secret': '🫣 Тайно за спиной', 'watching': '🔥 На его глазах'}
TRIP_PILLS = {'secret': '📞 Звонки / внезапный приезд', 'watching': '📹 Смотрит по видеосвязи'}

# (label, npc tag, secret scenario, watching scenario)
_BOYFRIEND = ('🎭 Парень участвует в диалоге', 'Парень',
              'Her boyfriend is in the next room or about to come home; they whisper and risk getting caught.',
              'Her boyfriend knows, watches from the side, eggs her on or joins the scene.')
_HUSBAND_BORING = ('🎭 Муж участвует в диалоге', 'Муж',
                   'Her husband is in the same flat in headphones or in front of the TV and does not notice what '
                   'happens right under his nose.',
                   'Her husband is tired and indifferent, but watches from the side or lets his wife have her fun.')
_DIVORCED = ('🎭 Бывший муж участвует в диалоге', 'Бывший',
             'Her ex-husband bangs on the door, calls, or came by for his things while they are together.',
             'Her ex-husband walks in on the scene by chance or watches it as a provocation or revenge.')
_OPEN = ('🎭 Партнёр участвует в диалоге', 'Партнёр',
         'She breaks the agreement: a meeting in secret from her partner, who is close by.',
         'Open format / threesome: her partner is right there, watches, encourages or takes part.')

BY_SUB: dict[str, tuple[str, str, str, str]] = {
    'friends_wife': ('🎭 Друг (муж) участвует в диалоге', 'Муж',
                     "Her husband (the user's best friend) is right behind the wall, in the kitchen or on duty; "
                     'the betrayal risk is at its maximum.',
                     'Her husband watches, approves, or pushes his wife towards his best friend himself.'),
    'bosses_wife': ('🎭 Начальник (муж) участвует в диалоге', 'Начальник',
                    'The boss (her husband) is in the next office or on site; the risk of being fired and exposed.',
                    'The boss watches, controls the process from a position of power, or joins in.'),
    'stepmom': ('🎭 Отец участвует в диалоге', 'Отец',
                'His father (her husband) sleeps in the next bedroom or stepped out into the yard; the fear that he '
                'walks into the room.',
                'His father knows what is going on, watches or approves the forbidden closeness.'),
    'boring_marriage': _HUSBAND_BORING,
    'husband_away': ('🎭 Муж (звонки / приезд)', 'Муж',
                     'Her husband calls by video or phone at the peak moment, or suddenly comes back early.',
                     'Her husband watches over a video call from his business trip and comments on what happens.'),
}
BY_STATUS: dict[str, tuple[str, str, str, str]] = {
    'mar_boyfriend': _BOYFRIEND, 'mar_married': _HUSBAND_BORING, 'mar_divorced': _DIVORCED, 'mar_open': _OPEN,
}
TAGS = ('Муж', 'Парень', 'Отец', 'Начальник', 'Бывший', 'Партнёр')


def role_for(status: str, sub_id: str = '') -> dict | None:
    """The toggle config of this status / завязка; None for «Свободна» (the block is hidden)."""
    if not status or status == 'mar_single' or status not in BY_STATUS:
        return None
    row = BY_SUB.get(sub_id or '') if status == 'mar_married' else None
    label, tag, secret, watching = row or BY_STATUS[status]
    return {'label': label, 'tag': tag, 'secret': secret, 'watching': watching, 'subtitle': SUBTITLE,
            'pills': dict(TRIP_PILLS if sub_id == 'husband_away' and status == 'mar_married' else PILLS)}


def prompt_block(status: str, sub_id: str, enabled: bool, mode: str = 'secret', world_on: bool = False) -> str:
    """The [ACTIVE NPC PARTNER] rule (on) or the one-on-one ban (off); '' for «Свободна»."""
    role = role_for(status, sub_id)
    if not role:
        return ''
    tag = role['tag']
    if not enabled:
        scope = (f'never write a [NPC: {tag}] block — he stays off-screen' if world_on else
                 'never write any [NPC: …] block — the dialogue is strictly one-on-one, only [GIRL]')
        return (f'[NPC PARTNER OFF] {scope}. The status still holds: the {tag.lower()} exists and keeps his distance '
                f'({role["secret"]}) but he does not speak in the chat.')
    mode = mode if mode in MODES else 'secret'
    return (f'[ACTIVE NPC PARTNER] Role: {tag}. Scenario: {role[mode]} '
            f'Every 2–4 messages, or at a sharp moment, add one short live line of his in a separate block '
            f'[NPC: {tag}] … [/NPC] (1st person, 1–2 phrases). '
            + ('Adapt him to the active world: his place, clothes and words belong to that world. ' if world_on else '')
            + 'He never appears in her photos.')


def get(db_user_id: int, character_id: str) -> tuple[bool, str]:
    from sqlalchemy import select
    from models.relationship_models import UserCharacterRelationship as R
    from services.db import SessionLocal
    with SessionLocal() as s:
        row = s.execute(select(R.npc_partner_enabled, R.npc_partner_mode).where(
            R.user_id == db_user_id, R.character_id == character_id)).first()
    if not row:
        return False, 'secret'
    return bool(row[0]), (row[1] if row[1] in MODES else 'secret')


def set_for(db_user_id: int, character_id: str, enabled: bool, mode: str = 'secret') -> None:
    from sqlalchemy import select
    from models.relationship_models import UserCharacterRelationship as R
    from services.db import SessionLocal
    with SessionLocal() as s:
        row = s.scalar(select(R).where(R.user_id == db_user_id, R.character_id == character_id))
        if row is None:
            row = R(user_id=db_user_id, character_id=character_id, path_axis=0.0)
            s.add(row)
        row.npc_partner_enabled = bool(enabled)
        row.npc_partner_mode = mode if mode in MODES else 'secret'
        s.commit()


def drop_when_off(npcs: list[dict], status: str, sub_id: str, enabled: bool, world_on: bool) -> list[dict]:
    """Guard behind the prompt: with the toggle off the partner never gets a bubble (and outside a world
    nobody does)."""
    role = role_for(status, sub_id)
    if not role or enabled or not npcs:
        return npcs
    if not world_on:
        return []
    return [n for n in npcs if (n.get('name') or '').strip().lower() != role['tag'].lower()]


def context(db_user_id: int, character_id: str) -> tuple[str, str, bool, str]:
    """(status, sub_id, enabled, mode) of this pair; the status falls back to her card default like the page."""
    from sqlalchemy import select
    from models.relationship_models import UserCharacterRelationship as R
    from services.db import SessionLocal
    with SessionLocal() as s:
        row = s.execute(select(R.marital_status, R.sub_scenario, R.npc_partner_enabled, R.npc_partner_mode).where(
            R.user_id == db_user_id, R.character_id == character_id)).first()
    status = (row[0] if row else '') or ''
    if not status:
        try:
            from services import webapp_service
            from services.custom_character_service import is_custom_character
            status = webapp_service._default_marital(character_id, is_custom_character(character_id)) or ''
        except Exception:
            status = ''
    status = status or 'mar_single'
    sub = (row[1] if row else '') or ''
    from services.sub_scenarios import status_of
    if sub and status_of(sub) != status:
        sub = ''
    return status, sub, bool(row and row[2]), ((row[3] if row else '') if (row and row[3] in MODES) else 'secret')
